/*
 * Code: I/O Request Merging
 * Source: linux/block/blk-merge.c
 * Function: blk_try_merge()
 * Lines: 904-913
 *
 * Description:
 * This function determines if a new I/O request (bio) can be merged with
 * an existing request. Merging is possible when requests access adjacent
 * sectors: back merge (new request follows existing) or front merge
 * (new request precedes existing).
 *
 * Chapter 37 Concepts:
 * - I/O Merging (Section 37.5): Combining adjacent requests reduces the
 *   number of separate I/O operations
 * - Sector addressing: blk_rq_pos() + blk_rq_sectors() gives ending sector
 * - Sequential access optimization: Merged requests become one larger transfer
 */

/*
 * =============================================================================
 * REFERENCED DATA STRUCTURES
 * =============================================================================
 */

typedef unsigned long long sector_t;

/* Merge result codes */
enum elv_merge {
	ELEVATOR_NO_MERGE      = 0,  /* Cannot merge */
	ELEVATOR_FRONT_MERGE   = 1,  /* New bio goes before existing request */
	ELEVATOR_BACK_MERGE    = 2,  /* New bio goes after existing request */
	ELEVATOR_DISCARD_MERGE = 3,  /* Merge discards */
};

/*
 * bvec_iter - Bio vector iterator
 *
 * Tracks the current position in a bio's data.
 */
struct bvec_iter {
	sector_t bi_sector;      /* Starting sector address */
	unsigned int bi_size;    /* Remaining bytes */
	unsigned int bi_idx;     /* Current index */
	unsigned int bi_bvec_done;
};

/*
 * bio - Block I/O descriptor
 *
 * Represents a single I/O request from upper layers (filesystem, etc.)
 */
struct bio {
	struct bvec_iter bi_iter;  /* Iterator with sector and size */
	/* ... other fields ... */
};

/*
 * request - Block layer request
 *
 * May contain multiple merged bios.
 */
struct request {
	sector_t __sector;           /* Starting sector */
	unsigned int __data_len;     /* Total data length in bytes */
	/* ... other fields ... */
};

/*
 * =============================================================================
 * REFERENCED HELPER FUNCTIONS
 * =============================================================================
 */

/*
 * blk_rq_pos - Get starting sector of request
 * @rq: request
 */
static inline sector_t blk_rq_pos(const struct request *rq);

/*
 * blk_rq_sectors - Get number of sectors in request
 * @rq: request
 *
 * Returns the total number of 512-byte sectors covered by this request.
 * Calculated as: __data_len >> 9 (divide by 512)
 */
static inline unsigned int blk_rq_sectors(const struct request *rq);

/*
 * bio_sectors - Get number of sectors in bio
 * @bio: bio
 *
 * Returns the number of sectors in this bio.
 */
static inline unsigned int bio_sectors(const struct bio *bio);

/*
 * blk_discard_mergable - Check if request is a mergeable discard
 * @rq: request
 *
 * Discard requests (TRIM) can also be merged for efficiency.
 */
static inline bool blk_discard_mergable(struct request *rq);

/*
 * =============================================================================
 * MAIN FUNCTION
 * =============================================================================
 */

enum elv_merge blk_try_merge(struct request *rq, struct bio *bio)
{
	if (blk_discard_mergable(rq))
		return ELEVATOR_DISCARD_MERGE;
	/*
	 * Back merge: new bio's starting sector == existing request's ending sector
	 * This means the new I/O immediately follows the current request.
	 */
	else if (blk_rq_pos(rq) + blk_rq_sectors(rq) == bio->bi_iter.bi_sector)
		return ELEVATOR_BACK_MERGE;
	/*
	 * Front merge: new bio ends where existing request starts
	 * This means the new I/O immediately precedes the current request.
	 */
	else if (blk_rq_pos(rq) - bio_sectors(bio) == bio->bi_iter.bi_sector)
		return ELEVATOR_FRONT_MERGE;
	return ELEVATOR_NO_MERGE;
}
