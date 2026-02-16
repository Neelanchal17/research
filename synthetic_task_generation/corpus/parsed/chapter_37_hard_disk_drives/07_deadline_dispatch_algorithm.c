/*
 * Code: Deadline Scheduler Dispatch Algorithm
 * Source: linux/block/mq-deadline.c
 * Functions: __dd_dispatch_request(), dd_dispatch_prio_aged_requests(), dd_dispatch_request()
 * Lines: 326-470
 *
 * Description:
 * This code implements the complete deadline I/O scheduler dispatch algorithm.
 * It demonstrates critical trade-offs between read latency, write starvation,
 * and sequential access optimization through batching.
 *
 * Chapter 37 (Hard Disk Drives) Concepts:
 * - Batching: Group sequential I/Os to minimize disk seeks
 * - Starvation prevention: Ensure writes eventually complete despite read priority
 * - Deadline expiration: Switch from sector-order to FIFO when deadline expires
 * - Priority aging: Prevent low-priority requests from starving indefinitely
 * - Read vs write priority: Reads typically get preference for latency
 */

/*
 * =============================================================================
 * REFERENCED DATA STRUCTURES AND ENUMS
 * =============================================================================
 */

/* Data direction for I/O requests */
enum dd_data_dir {
	DD_READ  = 0,	/* Read operations */
	DD_WRITE = 1,	/* Write operations */
	DD_DIR_COUNT = 2
};

/* I/O priority levels - mapped from Linux I/O priority classes */
enum dd_prio {
	DD_RT_PRIO   = 0,	/* Real-time priority (highest) */
	DD_BE_PRIO   = 1,	/* Best-effort priority (normal) */
	DD_IDLE_PRIO = 2,	/* Idle priority (lowest) */
	DD_PRIO_MAX  = 2,
	DD_PRIO_COUNT = 3
};

/*
 * Per-priority queue structure.
 * Each priority level maintains separate queues for reads and writes.
 */
struct dd_per_prio {
	/* Red-black tree sorted by sector - for SCAN algorithm */
	struct rb_root sort_list[DD_DIR_COUNT];
	/* FIFO list sorted by arrival time - for deadline enforcement */
	struct list_head fifo_list[DD_DIR_COUNT];
	/* Current disk head position per direction */
	sector_t latest_pos[DD_DIR_COUNT];
};

/*
 * Main deadline scheduler state.
 */
struct deadline_data {
	struct list_head dispatch;		/* Pre-dispatched requests */
	struct dd_per_prio per_prio[DD_PRIO_COUNT];  /* Per-priority queues */
	enum dd_data_dir last_dir;		/* Direction of last dispatch */
	unsigned int batching;			/* Current batch count */
	unsigned int starved;			/* Write starvation counter */
	int fifo_expire[DD_DIR_COUNT];		/* Deadline per direction (jiffies) */
	int fifo_batch;				/* Max requests per batch */
	int writes_starved;			/* Threshold before forcing writes */
	int prio_aging_expire;			/* Priority aging timeout */
	spinlock_t lock;			/* Scheduler lock */
};

/*
 * =============================================================================
 * REFERENCED HELPER FUNCTIONS (implementations in mq-deadline.c)
 * =============================================================================
 */

/*
 * deadline_next_request - Get next request in sector order (SCAN direction)
 * @dd: deadline scheduler data
 * @per_prio: per-priority queue
 * @dir: data direction (read/write)
 *
 * Returns the next request after current head position in the given direction.
 * Uses the red-black tree (sort_list) to find sector-ordered next request.
 * This implements the SCAN/elevator algorithm's sequential access pattern.
 */
static struct request *deadline_next_request(struct deadline_data *dd,
					     struct dd_per_prio *per_prio,
					     enum dd_data_dir dir);

/*
 * deadline_fifo_request - Get oldest request (by arrival time)
 * @dd: deadline scheduler data
 * @per_prio: per-priority queue
 * @dir: data direction (read/write)
 *
 * Returns the request with earliest expiry time from fifo_list.
 * Used when deadline has expired or when switching scan direction.
 */
static struct request *deadline_fifo_request(struct deadline_data *dd,
					     struct dd_per_prio *per_prio,
					     enum dd_data_dir dir);

/*
 * deadline_check_fifo - Check if oldest request has expired
 * @per_prio: per-priority queue
 * @dir: data direction (read/write)
 *
 * Returns true if the oldest request in fifo_list has exceeded its deadline.
 * Compares request jiffies against fifo_expire threshold.
 * This is how the scheduler enforces latency guarantees.
 */
static bool deadline_check_fifo(struct dd_per_prio *per_prio,
				enum dd_data_dir dir);

/*
 * deadline_move_request - Remove request from scheduler queues
 * @dd: deadline scheduler data
 * @per_prio: per-priority queue
 * @rq: request to remove
 *
 * Removes request from both sort_list (rb-tree) and fifo_list.
 * Updates latest_pos to track new head position.
 */
static void deadline_move_request(struct deadline_data *dd,
				  struct dd_per_prio *per_prio,
				  struct request *rq);

/*
 * dd_start_request - Mark request as dispatched and update stats
 * @dd: deadline scheduler data
 * @dir: data direction
 * @rq: request being dispatched
 *
 * Updates dispatch statistics and returns the request.
 */
static struct request *dd_start_request(struct deadline_data *dd,
					enum dd_data_dir dir,
					struct request *rq);

/*
 * started_after - Check if request arrived after given time
 * @dd: deadline scheduler data
 * @rq: request to check
 * @latest_start: time threshold
 *
 * Returns true if request was inserted after latest_start.
 * Used to ensure fairness - don't dispatch very recent requests
 * ahead of older ones from lower priority queues.
 */
static bool started_after(struct deadline_data *dd, struct request *rq,
			  unsigned long latest_start);

/*
 * dd_queued - Check if priority level has pending requests
 * @dd: deadline scheduler data
 * @prio: priority level to check
 *
 * Returns true if there are any requests queued at this priority.
 */
static bool dd_queued(struct deadline_data *dd, enum dd_prio prio);

/*
 * rq_data_dir - Get data direction from request
 * @rq: request
 *
 * Returns DD_READ or DD_WRITE based on request operation.
 */
static inline enum dd_data_dir rq_data_dir(struct request *rq);

/*
 * =============================================================================
 * MAIN DISPATCH ALGORITHM
 * =============================================================================
 */

/*
 * Core dispatch function: selects best request considering multiple factors.
 *
 * Key insight: The algorithm must balance three competing goals:
 * 1. Minimize seek time (prefer sector-ordered dispatch)
 * 2. Prevent starvation (honor deadlines)
 * 3. Batch similar operations (reduce direction switches)
 */
static struct request *__dd_dispatch_request(struct deadline_data *dd,
					     struct dd_per_prio *per_prio,
					     unsigned long latest_start)
{
	struct request *rq, *next_rq;
	enum dd_data_dir data_dir;

	lockdep_assert_held(&dd->lock);

	/*
	 * BATCHING OPTIMIZATION:
	 * If we're in the middle of a batch, continue in the same direction.
	 * This minimizes direction switches which are expensive on HDDs.
	 *
	 * Trade-off: Batching improves throughput but may delay requests
	 * in the other direction. fifo_batch controls batch size.
	 */
	rq = deadline_next_request(dd, per_prio, dd->last_dir);
	if (rq && dd->batching < dd->fifo_batch) {
		/* we have a next request and are still entitled to batch */
		data_dir = rq_data_dir(rq);
		goto dispatch_request;
	}

	/*
	 * DIRECTION SELECTION:
	 * Not currently batching - need to choose between reads and writes.
	 * Default preference is reads (lower latency expectations).
	 */

	if (!list_empty(&per_prio->fifo_list[DD_READ])) {
		BUG_ON(RB_EMPTY_ROOT(&per_prio->sort_list[DD_READ]));

		/*
		 * WRITE STARVATION PREVENTION:
		 * Even though reads have priority, we must ensure writes
		 * eventually complete. writes_starved threshold controls
		 * how many read batches can occur before forcing writes.
		 *
		 * Key insight: Without this, a read-heavy workload could
		 * starve writes indefinitely, leading to data loss on crash.
		 */
		if (deadline_fifo_request(dd, per_prio, DD_WRITE) &&
		    (dd->starved++ >= dd->writes_starved))
			goto dispatch_writes;

		data_dir = DD_READ;
		goto dispatch_find_request;
	}

	/*
	 * No reads available, or writes have been starved too long.
	 */
	if (!list_empty(&per_prio->fifo_list[DD_WRITE])) {
dispatch_writes:
		BUG_ON(RB_EMPTY_ROOT(&per_prio->sort_list[DD_WRITE]));

		/* Reset starvation counter when serving writes */
		dd->starved = 0;
		data_dir = DD_WRITE;
		goto dispatch_find_request;
	}

	return NULL;

dispatch_find_request:
	/*
	 * REQUEST SELECTION - THE CORE SCHEDULING DECISION:
	 *
	 * We maintain two data structures per direction:
	 * 1. sort_list (red-black tree): Ordered by sector for sequential access
	 * 2. fifo_list: Ordered by arrival time for deadline enforcement
	 *
	 * Decision logic:
	 * - If deadline expired OR no next sequential request: use FIFO (deadline)
	 * - Otherwise: use sort order (sector-based for minimal seeks)
	 */
	next_rq = deadline_next_request(dd, per_prio, data_dir);
	if (deadline_check_fifo(per_prio, data_dir) || !next_rq) {
		/*
		 * A deadline has expired, the last request was in the other
		 * direction, or we have run out of higher-sectored requests.
		 * Start again from the request with the earliest expiry time.
		 *
		 * Key insight: This is where the "deadline" in deadline scheduler
		 * actually takes effect - requests that have waited too long
		 * get priority over sector-optimal ordering.
		 */
		rq = deadline_fifo_request(dd, per_prio, data_dir);
	} else {
		/*
		 * Continue sector-ordered dispatch for optimal seek behavior.
		 * This is the SCAN/C-SCAN optimization in action.
		 */
		rq = next_rq;
	}

	if (!rq)
		return NULL;

	/* Track direction for next batching decision */
	dd->last_dir = data_dir;
	dd->batching = 0;

dispatch_request:
	/* Check if request arrived too recently (for fairness) */
	if (started_after(dd, rq, latest_start))
		return NULL;

	/* Commit to dispatching this request */
	dd->batching++;
	deadline_move_request(dd, per_prio, rq);
	return dd_start_request(dd, data_dir, rq);
}

/*
 * PRIORITY AGING PREVENTION:
 * Handles starvation at the priority level (not just read/write).
 * Ensures that best-effort and idle priority requests don't starve
 * when real-time priority requests are present.
 *
 * Key insight: Without priority aging, a continuous stream of RT requests
 * could completely starve normal I/O indefinitely.
 */
static struct request *dd_dispatch_prio_aged_requests(struct deadline_data *dd,
						      unsigned long now)
{
	struct request *rq;
	enum dd_prio prio;
	int prio_cnt;

	lockdep_assert_held(&dd->lock);

	/* Count how many priority levels have pending requests */
	prio_cnt = !!dd_queued(dd, DD_RT_PRIO) + !!dd_queued(dd, DD_BE_PRIO) +
		   !!dd_queued(dd, DD_IDLE_PRIO);

	/* If only one priority level active, no aging needed */
	if (prio_cnt < 2)
		return NULL;

	/*
	 * Check lower priorities for aged requests.
	 * prio_aging_expire controls how long before promotion.
	 */
	for (prio = DD_BE_PRIO; prio <= DD_PRIO_MAX; prio++) {
		rq = __dd_dispatch_request(dd, &dd->per_prio[prio],
					   now - dd->prio_aging_expire);
		if (rq)
			return rq;
	}

	return NULL;
}

/*
 * Main entry point called by block layer.
 *
 * DISPATCH ORDER:
 * 1. Previously prepared requests (dispatch list)
 * 2. Priority-aged requests (prevent starvation)
 * 3. Real-time priority requests
 * 4. Best-effort priority requests
 * 5. Idle priority requests
 */
static struct request *dd_dispatch_request(struct blk_mq_hw_ctx *hctx)
{
	struct deadline_data *dd = hctx->queue->elevator->elevator_data;
	const unsigned long now = jiffies;
	struct request *rq;
	enum dd_prio prio;

	spin_lock(&dd->lock);

	/* First check for pre-prepared requests */
	if (!list_empty(&dd->dispatch)) {
		rq = list_first_entry(&dd->dispatch, struct request, queuelist);
		list_del_init(&rq->queuelist);
		dd_start_request(dd, rq_data_dir(rq), rq);
		goto unlock;
	}

	/* Handle priority aging */
	rq = dd_dispatch_prio_aged_requests(dd, now);
	if (rq)
		goto unlock;

	/* Dispatch from each priority level, highest first */
	for (prio = 0; prio <= DD_PRIO_MAX; prio++) {
		rq = __dd_dispatch_request(dd, &dd->per_prio[prio], now);
		if (rq)
			break;
	}

unlock:
	spin_unlock(&dd->lock);
	return rq;
}

