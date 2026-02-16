/*
 * Code: Write-back Cache Flush Protocol
 * Source: linux/block/blk-flush.c
 * Lines: 1-92
 *
 * Description:
 * This code handles write-back cache management with PREFLUSH and FUA
 * (Force Unit Access) semantics. It implements a three-phase protocol:
 * PREFLUSH -> DATA -> POSTFLUSH to ensure data durability.
 *
 * Chapter 37 Concepts:
 * - Write-back vs Write-through caching (Section 37.3):
 *   - Write-back: Acknowledges write when data is in cache (faster but risky)
 *   - Write-through: Acknowledges only after data is on disk (safer)
 * - FUA ensures data reaches non-volatile storage (write-through guarantee)
 * - Cache flush operations for data integrity
 */

/*
 * =============================================================================
 * REFERENCED DATA STRUCTURES AND CONSTANTS
 * =============================================================================
 */

/* Request operation flags from include/linux/blk_types.h */
#define REQ_PREFLUSH  (1ULL << 13)  /* Request pre-flush before data */
#define REQ_FUA       (1ULL << 14)  /* Force Unit Access - bypass cache */
#define REQ_OP_FLUSH  34            /* Flush device cache */

/* HZ - System timer frequency (ticks per second) */
#define HZ  1000  /* Example value, varies by system */

/*
 * blk_flush_queue - Per-queue flush handling state
 *
 * Manages the double-buffered flush protocol.
 */
struct blk_flush_queue {
	unsigned int flush_pending_idx;  /* Current pending buffer index */
	struct list_head flush_queue[2]; /* Double-buffered pending flushes */
	unsigned long flush_pending_since;  /* Timestamp of oldest pending */
	struct request *flush_rq;        /* The actual flush request */
	/* ... other fields ... */
};

/*
 * request - Block I/O request
 */
struct request {
	unsigned long cmd_flags;     /* Operation flags (PREFLUSH, FUA, etc.) */
	unsigned int flush_seq;      /* Current position in flush sequence */
	struct list_head flush;      /* Node in flush_queue */
	/* ... other fields ... */
};

/*
 * =============================================================================
 * FLUSH PROTOCOL OVERVIEW
 * =============================================================================
 *
 * The flush protocol ensures data durability on devices with write-back cache:
 *
 * 1. PREFLUSH: Flush any pending cached writes to stable storage
 *    - Ensures previous writes are durable before this write
 *    - Required when REQ_PREFLUSH is set
 *
 * 2. DATA: Write the actual data
 *    - May go to cache (write-back) or disk (write-through/FUA)
 *
 * 3. POSTFLUSH: Flush cache after write to ensure durability
 *    - Required for FUA on devices that don't support native FUA
 *    - Ensures this write is durable before completion
 *
 * Double Buffering:
 * - Flush requests are queued in one of two buffers
 * - When a flush is issued, buffer index is toggled
 * - Allows new requests to queue while flush is in progress
 * - Provides efficient batching of flush operations
 */

/*
 * Functions to sequence PREFLUSH and FUA writes.
 *
 * REQ_{PREFLUSH|FUA} requests are decomposed to sequences consisted of three
 * optional steps - PREFLUSH, DATA and POSTFLUSH - according to the request
 * properties and hardware capability.
 *
 * If a request doesn't have data, only REQ_PREFLUSH makes sense, which
 * indicates a simple flush request.  If there is data, REQ_PREFLUSH indicates
 * that the device cache should be flushed before the data is executed, and
 * REQ_FUA means that the data must be on non-volatile media on request
 * completion.
 *
 * If the device doesn't have writeback cache, PREFLUSH and FUA don't make any
 * difference.  The requests are either completed immediately if there's no data
 * or executed as normal requests otherwise.
 *
 * If the device has writeback cache and supports FUA, REQ_PREFLUSH is
 * translated to PREFLUSH but REQ_FUA is passed down directly with DATA.
 *
 * If the device has writeback cache and doesn't support FUA, REQ_PREFLUSH
 * is translated to PREFLUSH and REQ_FUA to POSTFLUSH.
 */

/* PREFLUSH/FUA sequences */
enum {
	REQ_FSEQ_PREFLUSH	= (1 << 0), /* pre-flushing in progress */
	REQ_FSEQ_DATA		= (1 << 1), /* data write in progress */
	REQ_FSEQ_POSTFLUSH	= (1 << 2), /* post-flushing in progress */
	REQ_FSEQ_DONE		= (1 << 3),

	REQ_FSEQ_ACTIONS	= REQ_FSEQ_PREFLUSH | REQ_FSEQ_DATA |
				  REQ_FSEQ_POSTFLUSH,

	/*
	 * If flush has been pending longer than the following timeout,
	 * it's issued even if flush_data requests are still in flight.
	 * This prevents starvation of flush operations.
	 */
	FLUSH_PENDING_TIMEOUT	= 5 * HZ,
};

/*
 * The actual execution of flush is double buffered.  Whenever a request
 * needs to execute PRE or POSTFLUSH, it queues at
 * fq->flush_queue[fq->flush_pending_idx].  Once certain criteria are met, a
 * REQ_OP_FLUSH is issued and the pending_idx is toggled.  When the flush
 * completes, all the requests which were pending are proceeded to the next
 * step.  This allows arbitrary merging of different types of PREFLUSH/FUA
 * requests.
 */
