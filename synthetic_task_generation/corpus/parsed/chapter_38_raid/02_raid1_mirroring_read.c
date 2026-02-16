/*
 * Code: RAID-1 Mirroring - Read Request with Load Balancing
 * Source: linux/drivers/md/raid1.c
 * Function: raid1_read_request()
 * Lines: 1313-1410
 *
 * Description:
 * This function handles read requests in a RAID-1 (mirrored) array.
 * Unlike writes which must update all copies, reads can be serviced
 * from any healthy mirror copy. The read_balance() function selects
 * the optimal disk based on load balancing considerations.
 *
 * Chapter 38 Concepts:
 * - RAID-1 Mirroring (Section 38.5): Keeps two copies of each block
 * - Read choice: RAID can read from either copy (load balance)
 * - Reliability: Can tolerate failure of one disk
 */

/*
 * =============================================================================
 * REFERENCED DATA STRUCTURES
 * =============================================================================
 */

typedef unsigned long long sector_t;
typedef unsigned int gfp_t;

#define GFP_NOIO     0x01  /* No I/O allowed during allocation */
#define __GFP_HIGH   0x02  /* High priority allocation */
#define REQ_NOWAIT   (1 << 20)  /* Don't wait if would block */

/*
 * bvec_iter - Bio iterator
 */
struct bvec_iter {
	sector_t bi_sector;
	unsigned int bi_size;
	unsigned int bi_idx;
	unsigned int bi_bvec_done;
};

/*
 * bio - Block I/O descriptor
 */
struct bio {
	struct bvec_iter bi_iter;
	unsigned int bi_opf;        /* Operation and flags */
	void (*bi_end_io)(struct bio *);  /* Completion callback */
	void *bi_private;           /* Private data */
	/* ... other fields ... */
};

/*
 * md_rdev - Physical disk in array
 */
struct md_rdev {
	struct block_device *bdev;
	sector_t data_offset;       /* Data starting offset */
	/* ... other fields ... */
};

/*
 * raid1_info - Per-disk info for RAID-1
 */
struct raid1_info {
	struct md_rdev *rdev;       /* Physical device */
	sector_t head_position;     /* Last head position (for seek optimization) */
	/* ... other fields ... */
};

/*
 * r1conf - RAID-1 configuration
 */
struct r1conf {
	struct raid1_info *mirrors; /* Array of mirror disks */
	int raid_disks;             /* Number of mirrors */
	/* ... other fields ... */
};

/*
 * r1bio - RAID-1 bio context
 */
struct r1bio {
	sector_t sector;            /* Logical sector */
	int sectors;                /* Number of sectors */
	struct bio *bios[];         /* Per-disk bios */
};

/*
 * =============================================================================
 * REFERENCED HELPER FUNCTIONS
 * =============================================================================
 */

/*
 * read_balance - Select mirror for read request
 * @conf: RAID-1 configuration
 * @r1_bio: RAID-1 bio context
 * @max_sectors: output - max sectors to read
 *
 * Selects which mirror to read from based on:
 * - Disk health (skip failed disks)
 * - Head position (minimize seek time)
 * - Load balancing (spread I/O across disks)
 *
 * Returns: disk number to read from, or -1 if all failed
 */
static int read_balance(struct r1conf *conf, struct r1bio *r1_bio,
			int *max_sectors);

/*
 * wait_read_barrier - Wait for read barrier if array is frozen
 * @conf: configuration
 * @sector: sector being read
 * @nowait: return immediately if would block
 */
static bool wait_read_barrier(struct r1conf *conf, sector_t sector, bool nowait);

/*
 * alloc_r1bio - Allocate RAID-1 bio context
 */
static struct r1bio *alloc_r1bio(struct mddev *mddev, struct bio *bio);

/*
 * bio_alloc_clone - Clone a bio for submission to mirror
 */
static struct bio *bio_alloc_clone(struct block_device *bdev, struct bio *bio,
				   gfp_t gfp, struct bio_set *bs);

/*
 * submit_bio_noacct - Submit bio without accounting
 */
static void submit_bio_noacct(struct bio *bio);

/*
 * =============================================================================
 * MAIN FUNCTION
 * =============================================================================
 */

static void raid1_read_request(struct mddev *mddev, struct bio *bio,
			       int max_read_sectors, struct r1bio *r1_bio)
{
	struct r1conf *conf = mddev->private;
	struct raid1_info *mirror;
	struct bio *read_bio;
	int max_sectors;
	int rdisk;
	bool r1bio_existed = !!r1_bio;
	gfp_t gfp = r1_bio ? (GFP_NOIO | __GFP_HIGH) : GFP_NOIO;

	/*
	 * Still need barrier for READ in case that whole
	 * array is frozen.
	 */
	if (!wait_read_barrier(conf, bio->bi_iter.bi_sector,
				bio->bi_opf & REQ_NOWAIT)) {
		bio_wouldblock_error(bio);
		return;
	}

	if (!r1_bio)
		r1_bio = alloc_r1bio(mddev, bio);
	else
		init_r1bio(r1_bio, mddev, bio);
	r1_bio->sectors = max_read_sectors;

	/*
	 * Load balance across mirrors using read_balance().
	 * This selects one of the mirror copies to read from,
	 * considering factors like disk load and seek optimization.
	 */
	rdisk = read_balance(conf, r1_bio, &max_sectors);
	if (rdisk < 0) {
		/* couldn't find anywhere to read from - all mirrors failed */
		raid_end_bio_io(r1_bio);
		return;
	}

	/* Select the chosen mirror */
	mirror = conf->mirrors + rdisk;

	/* Clone bio and redirect to selected mirror disk */
	read_bio = bio_alloc_clone(mirror->rdev->bdev, bio, gfp,
				   &mddev->bio_set);
	read_bio->bi_iter.bi_sector = r1_bio->sector +
		mirror->rdev->data_offset;
	read_bio->bi_end_io = raid1_end_read_request;
	read_bio->bi_private = r1_bio;

	/* Submit read to the selected mirror */
	submit_bio_noacct(read_bio);
}
