/*
 * Code: Back Merge Implementation
 * Source: linux/block/blk-merge.c
 * Function: bio_attempt_back_merge()
 * Lines: 924-953
 *
 * Description:
 * This function performs the actual back merge operation, combining two
 * adjacent I/O requests into one larger request. This reduces the number
 * of separate disk operations and improves sequential access performance.
 *
 * Chapter 37 Concepts:
 * - I/O Merging (Section 37.5): Merging requests for blocks 33 and 34
 *   into a single two-block request
 * - Transfer time optimization: Larger transfers are more efficient
 * - Sequential workload benefit: Sequential reads/writes get merged
 */

/*
 * =============================================================================
 * REFERENCED DATA STRUCTURES
 * =============================================================================
 */

/* Merge operation result */
enum bio_merge_status {
	BIO_MERGE_OK     = 0,  /* Merge succeeded */
	BIO_MERGE_NONE   = 1,  /* No merge opportunity */
	BIO_MERGE_FAILED = 2,  /* Merge attempted but failed */
};

/* Request flags */
#define REQ_FAILFAST_MASK  0x700  /* Failfast flags mask */
#define RQF_ZONE_WRITE_PLUGGING  (1 << 10)  /* Zone write plugging active */

typedef unsigned int blk_opf_t;

/*
 * bvec_iter - Bio vector iterator
 */
struct bvec_iter {
	sector_t bi_sector;
	unsigned int bi_size;     /* Total bytes in bio */
	unsigned int bi_idx;
	unsigned int bi_bvec_done;
};

/*
 * bio - Block I/O descriptor
 */
struct bio {
	struct bio *bi_next;       /* Next bio in chain */
	struct bvec_iter bi_iter;
	/* ... other fields ... */
};

/*
 * request - Block layer request
 */
struct request {
	struct request_queue *q;   /* Parent queue */
	unsigned long cmd_flags;   /* Command flags */
	unsigned long rq_flags;    /* Request flags */
	struct bio *bio;           /* First bio in chain */
	struct bio *biotail;       /* Last bio in chain */
	unsigned int __data_len;   /* Total data length */
	int phys_gap_bit;          /* Physical gap tracking */
	/* ... other fields ... */
};

/*
 * =============================================================================
 * REFERENCED HELPER FUNCTIONS
 * =============================================================================
 */

/*
 * ll_back_merge_fn - Low-level back merge check
 * @req: existing request
 * @bio: bio to merge
 * @nr_segs: number of segments
 *
 * Checks if the bio can be physically merged with the request.
 * Considers segment limits, DMA alignment, etc.
 */
static bool ll_back_merge_fn(struct request *req, struct bio *bio,
			     unsigned int nr_segs);

/*
 * bio_failfast - Get failfast flags from bio
 * @bio: bio
 *
 * Returns the failfast flags that affect error handling.
 */
static inline blk_opf_t bio_failfast(struct bio *bio);

/*
 * trace_block_bio_backmerge - Tracepoint for back merge
 * @bio: bio being merged
 *
 * Records merge event for debugging and performance analysis.
 */
static void trace_block_bio_backmerge(struct bio *bio);

/*
 * rq_qos_merge - Notify QoS layer of merge
 * @q: queue
 * @rq: request
 * @bio: bio being merged
 */
static void rq_qos_merge(struct request_queue *q, struct request *rq,
			 struct bio *bio);

/*
 * blk_rq_set_mixed_merge - Mark request as having mixed attributes
 * @rq: request
 *
 * Called when merging bios with different failfast settings.
 */
static void blk_rq_set_mixed_merge(struct request *rq);

/*
 * bio_seg_gap - Check for physical gap between segments
 * @q: queue
 * @bprv: previous bio
 * @bnxt: next bio
 * @existing_gap: existing gap bit
 */
static int bio_seg_gap(struct request_queue *q, struct bio *bprv,
		       struct bio *bnxt, int existing_gap);

/*
 * blk_account_io_merge_bio - Account for merged I/O
 * @req: request
 */
static void blk_account_io_merge_bio(struct request *req);

/*
 * =============================================================================
 * MAIN FUNCTION
 * =============================================================================
 */

enum bio_merge_status bio_attempt_back_merge(struct request *req,
		struct bio *bio, unsigned int nr_segs)
{
	const blk_opf_t ff = bio_failfast(bio);

	if (!ll_back_merge_fn(req, bio, nr_segs))
		return BIO_MERGE_FAILED;

	trace_block_bio_backmerge(bio);
	rq_qos_merge(req->q, req, bio);

	if ((req->cmd_flags & REQ_FAILFAST_MASK) != ff)
		blk_rq_set_mixed_merge(req);

	blk_update_mixed_merge(req, bio, false);

	if (req->rq_flags & RQF_ZONE_WRITE_PLUGGING)
		blk_zone_write_plug_bio_merged(bio);

	/* Link the bios together */
	req->phys_gap_bit = bio_seg_gap(req->q, req->biotail, bio,
					req->phys_gap_bit);
	req->biotail->bi_next = bio;
	req->biotail = bio;

	/* Increase total data length - the key merge operation */
	req->__data_len += bio->bi_iter.bi_size;

	bio_crypt_free_ctx(bio);

	blk_account_io_merge_bio(req);
	return BIO_MERGE_OK;
}
