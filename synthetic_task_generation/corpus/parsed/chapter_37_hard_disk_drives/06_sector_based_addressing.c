/*
 * Code: Sector-Based Block I/O Addressing
 * Source: linux/block/blk-mq.c (conceptual) + include/linux/blk_types.h
 *
 * Description:
 * The Linux block layer uses sector-based addressing, where each sector
 * is typically 512 bytes. The bio structure contains bi_iter.bi_sector
 * which is the starting sector number for the I/O operation.
 *
 * Chapter 37 Concepts:
 * - Disk Interface (Section 37.1): Drive consists of sectors (512-byte blocks)
 *   numbered from 0 to n-1
 * - Address space: Sectors form the address space of the drive
 * - Multi-sector operations: File systems often read/write 4KB at a time
 */

/*
 * =============================================================================
 * REFERENCED DATA STRUCTURES AND CONSTANTS
 * =============================================================================
 */

/* Sector size - the fundamental unit of disk addressing */
#define SECTOR_SIZE   512   /* Bytes per sector */
#define SECTOR_SHIFT  9     /* log2(512) - for fast division/multiplication */

/* sector_t - Type for sector addresses */
typedef unsigned long long sector_t;

/*
 * bio_vec - Single physical memory segment
 *
 * Represents a contiguous region of memory for I/O.
 * A bio can have multiple bio_vecs for scatter-gather I/O.
 */
struct bio_vec {
	struct page *bv_page;    /* Page containing the data */
	unsigned int bv_len;     /* Length of data in bytes */
	unsigned int bv_offset;  /* Offset within page */
};

/*
 * bio - Block I/O descriptor
 *
 * The fundamental unit of I/O in the Linux block layer.
 */
struct bio {
	struct bvec_iter bi_iter;    /* Iterator (sector, size, etc.) */
	struct bio_vec *bi_io_vec;   /* Array of memory segments */
	unsigned short bi_vcnt;      /* Number of bio_vecs */
	unsigned short bi_max_vecs;  /* Maximum bio_vecs */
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
 *
 * Returns the sector address where this request begins.
 */
static inline sector_t blk_rq_pos(const struct request *rq);

/*
 * blk_rq_sectors - Get sector count of request
 * @rq: request
 *
 * Returns the number of 512-byte sectors in this request.
 * Calculated as: data_len >> SECTOR_SHIFT
 */
static inline unsigned int blk_rq_sectors(const struct request *rq);

/*
 * bio_sectors - Get sector count of bio
 * @bio: bio
 *
 * Returns: bi_iter.bi_size >> SECTOR_SHIFT
 */
static inline unsigned int bio_sectors(struct bio *bio);

/*
 * =============================================================================
 * SECTOR ADDRESSING CONCEPTS
 * =============================================================================
 */

/*
 * From include/linux/blk_types.h - Bio iterator structure
 * bi_sector: First sector of this bio for bio_add_page() segments
 */
struct bvec_iter {
	sector_t		bi_sector;	/* device sector address in 512 byte sectors */
	unsigned int		bi_size;	/* residual I/O count */
	unsigned int		bi_idx;		/* current index into bvl_vec */
	unsigned int            bi_bvec_done;	/* number of bytes completed in current bvec */
} __packed;

/*
 * Helper functions to work with sector addresses:
 *
 * blk_rq_pos(rq)     - Returns starting sector of request
 * blk_rq_sectors(rq) - Returns number of sectors in request
 * bio->bi_iter.bi_sector - Starting sector of bio
 * bio_sectors(bio)   - Number of sectors in bio
 *
 * Example: A 4KB I/O at sector 1000 would be:
 *   bi_sector = 1000
 *   bi_size = 4096 (bytes)
 *   This covers sectors 1000-1007 (8 sectors * 512 bytes = 4KB)
 */

/*
 * The unwritten contract (Section 37.1):
 * - Accessing two blocks near one-another is faster than far apart
 * - Sequential access (contiguous sectors) is fastest mode
 * - Random access patterns suffer dramatically
 *
 * This is why the scheduler sorts requests by sector address.
 */
