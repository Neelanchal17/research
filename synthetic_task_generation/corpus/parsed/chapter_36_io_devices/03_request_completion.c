/*
 * Code: Request Completion - Finishing I/O Operations
 * Source: linux/block/blk-mq.c
 * Function: blk_mq_end_request()
 * Lines: 1167-1173
 *
 * Description:
 * This function is called to complete a block I/O request, typically from
 * an interrupt handler or polling completion path. It updates the request
 * status and notifies upper layers that the I/O is complete.
 *
 * Chapter 36 Concepts:
 * - Interrupt handling (Section 36.4): Called from interrupt context when
 *   device completes operation and raises hardware interrupt
 * - Completion notification: Wakes waiting processes after I/O completion
 * - Polling vs Interrupts: Can be called from either path
 */

/*
 * =============================================================================
 * REFERENCED DATA STRUCTURES
 * =============================================================================
 */

typedef unsigned int blk_status_t;
#define BLK_STS_OK  0  /* Success */

struct request {
	struct request_queue *q;
	/* ... other fields ... */
};

/*
 * =============================================================================
 * REFERENCED HELPER FUNCTIONS
 * =============================================================================
 */

/*
 * blk_update_request - Update request after partial completion
 * @rq: request being updated
 * @error: completion status
 * @nr_bytes: bytes completed
 *
 * Updates request state after some bytes have been transferred.
 * Returns true if more bytes remain, false if request is fully complete.
 */
static bool blk_update_request(struct request *rq, blk_status_t error,
			       unsigned int nr_bytes);

/*
 * blk_rq_bytes - Get total bytes in request
 * @rq: request
 */
static unsigned int blk_rq_bytes(struct request *rq);

/*
 * __blk_mq_end_request - Final cleanup and notification
 * @rq: request to complete
 * @error: completion status
 *
 * Performs final cleanup:
 * - Updates statistics
 * - Frees request resources
 * - Wakes up waiting processes
 * - Notifies upper layers (filesystem, etc.)
 */
static void __blk_mq_end_request(struct request *rq, blk_status_t error);

/*
 * =============================================================================
 * MAIN FUNCTION
 * =============================================================================
 */

void blk_mq_end_request(struct request *rq, blk_status_t error)
{
	if (blk_update_request(rq, error, blk_rq_bytes(rq)))
		BUG();
	__blk_mq_end_request(rq, error);  /* Clean up and notify upper layers */
}
EXPORT_SYMBOL(blk_mq_end_request);
