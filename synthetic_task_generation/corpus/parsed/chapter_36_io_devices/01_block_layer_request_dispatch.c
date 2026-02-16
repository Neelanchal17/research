/*
 * Code: Block Layer Request Dispatch to Device Driver
 * Source: linux/block/blk-mq.c
 * Function: __blk_mq_issue_directly()
 * Lines: 2700-2731
 *
 * Description:
 * This function demonstrates the core block layer abstraction - dispatching
 * I/O requests from the generic block queue to the specific device driver.
 * The block layer provides a device-neutral interface (q->mq_ops->queue_rq)
 * that routes requests to the appropriate device driver.
 *
 * Chapter 36 Concepts:
 * - Device Driver abstraction (Section 36.7)
 * - Generic block layer routing requests to device drivers
 * - Device-neutral OS design pattern
 */

/*
 * =============================================================================
 * REFERENCED DATA STRUCTURES
 * =============================================================================
 */

/* Block layer status codes */
typedef unsigned int blk_status_t;
#define BLK_STS_OK           0   /* Success */
#define BLK_STS_RESOURCE     9   /* Temporary resource shortage */
#define BLK_STS_DEV_RESOURCE 13  /* Device-specific resource shortage */

/*
 * blk_mq_hw_ctx - Hardware queue context
 *
 * Represents a hardware dispatch queue. Modern devices have multiple
 * queues for parallel I/O submission.
 */
struct blk_mq_hw_ctx {
	struct request_queue *queue;    /* Parent request queue */
	unsigned int queue_num;         /* Hardware queue index */
	/* ... other fields ... */
};

/*
 * request - Block I/O request
 *
 * Represents a single I/O operation to be performed.
 */
struct request {
	struct request_queue *q;        /* Queue this request belongs to */
	unsigned int tag;               /* Request tag for tracking */
	/* ... other fields ... */
};

/*
 * blk_mq_queue_data - Data passed to driver's queue_rq
 */
struct blk_mq_queue_data {
	struct request *rq;             /* Request to process */
	bool last;                      /* Last request in batch */
};

/*
 * blk_mq_ops - Driver operations for multi-queue block devices
 *
 * Device drivers implement these callbacks. queue_rq is the main
 * entry point for submitting requests to hardware.
 */
struct blk_mq_ops {
	blk_status_t (*queue_rq)(struct blk_mq_hw_ctx *,
				 const struct blk_mq_queue_data *);
	/* ... other operations ... */
};

/*
 * =============================================================================
 * REFERENCED HELPER FUNCTIONS
 * =============================================================================
 */

/*
 * blk_mq_update_dispatch_busy - Update busy state tracking
 * @hctx: hardware context
 * @busy: whether queue is busy
 *
 * Tracks if the hardware queue is busy to optimize dispatch decisions.
 */
static void blk_mq_update_dispatch_busy(struct blk_mq_hw_ctx *hctx, bool busy);

/*
 * __blk_mq_requeue_request - Requeue a request for later retry
 * @rq: request to requeue
 *
 * Called when device returns RESOURCE to retry later.
 */
static void __blk_mq_requeue_request(struct request *rq);

/*
 * =============================================================================
 * MAIN FUNCTION
 * =============================================================================
 */

static blk_status_t __blk_mq_issue_directly(struct blk_mq_hw_ctx *hctx,
					    struct request *rq, bool last)
{
	struct request_queue *q = rq->q;
	struct blk_mq_queue_data bd = {
		.rq = rq,
		.last = last,
	};
	blk_status_t ret;

	/*
	 * For OK queue, we are done. For error, caller may kill it.
	 * Any other error (busy), just add it to our list as we
	 * previously would have done.
	 */
	ret = q->mq_ops->queue_rq(hctx, &bd);  /* Call device driver's queue_rq() */
	switch (ret) {
	case BLK_STS_OK:
		blk_mq_update_dispatch_busy(hctx, false);
		break;
	case BLK_STS_RESOURCE:
	case BLK_STS_DEV_RESOURCE:
		blk_mq_update_dispatch_busy(hctx, true);
		__blk_mq_requeue_request(rq);
		break;
	default:
		blk_mq_update_dispatch_busy(hctx, false);
		break;
	}

	return ret;
}
