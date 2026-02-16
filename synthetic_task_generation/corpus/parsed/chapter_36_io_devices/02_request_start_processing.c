/*
 * Code: Start Processing a Block Request
 * Source: linux/block/blk-mq.c
 * Function: blk_mq_start_request()
 * Lines: 1351-1385
 *
 * Description:
 * This function is called by device drivers to notify the block layer that
 * a request is about to be processed. It starts the timeout timer and
 * transitions the request state from IDLE to IN_FLIGHT. This demonstrates
 * the canonical device protocol where the device transitions from ready
 * to busy state.
 *
 * Chapter 36 Concepts:
 * - Canonical Protocol (Section 36.3): Device state transitions
 * - Device status management (IDLE -> IN_FLIGHT similar to READY -> BUSY)
 * - Timeout handling for device operations
 */

/*
 * =============================================================================
 * REFERENCED DATA STRUCTURES AND CONSTANTS
 * =============================================================================
 */

/* Request state machine - similar to device READY/BUSY states */
enum mq_rq_state {
	MQ_RQ_IDLE,         /* Request is idle, not yet submitted */
	MQ_RQ_IN_FLIGHT,    /* Request is being processed by device */
	MQ_RQ_COMPLETE,     /* Request completed */
};

/* Request flags */
#define RQF_STATS  (1 << 0)  /* Track statistics for this request */

/* Queue flags */
#define QUEUE_FLAG_STATS  0  /* Queue has statistics enabled */

/*
 * request - Block I/O request (extended fields for this function)
 */
struct request {
	struct request_queue *q;        /* Parent queue */
	enum mq_rq_state state;         /* Current state */
	unsigned int rq_flags;          /* Request flags */
	u64 io_start_time_ns;           /* Start time for latency tracking */
	unsigned int stats_sectors;     /* Sectors for stats */
	unsigned int tag;               /* Request tag */
	struct bio *bio;                /* Associated bio */
	struct blk_mq_hw_ctx *mq_hctx;  /* Hardware context */
};

/*
 * =============================================================================
 * REFERENCED HELPER FUNCTIONS
 * =============================================================================
 */

/*
 * trace_block_rq_issue - Tracepoint for request issue
 * @rq: request being issued
 *
 * Logs request issue for performance analysis and debugging.
 */
static void trace_block_rq_issue(struct request *rq);

/*
 * blk_rq_is_passthrough - Check if request bypasses filesystem
 * @rq: request to check
 *
 * Returns true for passthrough (direct to device) requests.
 */
static bool blk_rq_is_passthrough(struct request *rq);

/*
 * blk_time_get_ns - Get current time in nanoseconds
 *
 * Returns high-resolution timestamp for latency tracking.
 */
static u64 blk_time_get_ns(void);

/*
 * blk_rq_sectors - Get number of sectors in request
 * @rq: request
 */
static unsigned int blk_rq_sectors(struct request *rq);

/*
 * rq_qos_issue - Notify QoS layer of request issue
 * @q: request queue
 * @rq: request being issued
 */
static void rq_qos_issue(struct request_queue *q, struct request *rq);

/*
 * blk_mq_rq_state - Get current request state
 * @rq: request
 */
static enum mq_rq_state blk_mq_rq_state(struct request *rq);

/*
 * blk_add_timer - Start timeout timer for request
 * @rq: request
 *
 * Starts a timer that will fire if device doesn't complete in time.
 */
static void blk_add_timer(struct request *rq);

/*
 * blk_integrity_rq / blk_integrity_prepare - Data integrity handling
 * @rq: request
 */
static bool blk_integrity_rq(struct request *rq);
static void blk_integrity_prepare(struct request *rq);

/*
 * =============================================================================
 * MAIN FUNCTION
 * =============================================================================
 */

/**
 * blk_mq_start_request - Start processing a request
 * @rq: Pointer to request to be started
 *
 * Function used by device drivers to notify the block layer that a request
 * is going to be processed now, so blk layer can do proper initializations
 * such as starting the timeout timer.
 */
void blk_mq_start_request(struct request *rq)
{
	struct request_queue *q = rq->q;

	trace_block_rq_issue(rq);

	if (test_bit(QUEUE_FLAG_STATS, &q->queue_flags) &&
	    !blk_rq_is_passthrough(rq)) {
		rq->io_start_time_ns = blk_time_get_ns();
		rq->stats_sectors = blk_rq_sectors(rq);
		rq->rq_flags |= RQF_STATS;
		rq_qos_issue(q, rq);
	}

	WARN_ON_ONCE(blk_mq_rq_state(rq) != MQ_RQ_IDLE);

	blk_add_timer(rq);  /* Start timeout timer */
	WRITE_ONCE(rq->state, MQ_RQ_IN_FLIGHT);  /* Transition to IN_FLIGHT state */
	rq->mq_hctx->tags->rqs[rq->tag] = rq;

	if (blk_integrity_rq(rq) && req_op(rq) == REQ_OP_WRITE)
		blk_integrity_prepare(rq);

	if (rq->bio && rq->bio->bi_opf & REQ_POLLED)
	        WRITE_ONCE(rq->bio->bi_cookie, rq->mq_hctx->queue_num);
}
EXPORT_SYMBOL(blk_mq_start_request);
