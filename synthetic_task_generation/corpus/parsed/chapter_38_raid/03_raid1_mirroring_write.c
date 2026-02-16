/*
 * Code: RAID-1 Mirroring - Write to All Copies
 * Source: linux/drivers/md/raid1.c
 * Function: raid1_write_request()
 * Lines: 1475-1570
 *
 * Description:
 * This function handles write requests in a RAID-1 (mirrored) array.
 * Unlike reads, writes must be sent to ALL healthy mirror copies to
 * maintain data consistency. The RAID must update both copies before
 * acknowledging the write as complete.
 *
 * Chapter 38 Concepts:
 * - RAID-1 Write semantics (Section 38.5): Must update both copies
 * - Writes can be done in parallel to all mirrors
 * - Reliability: Maintains identical copies for fault tolerance
 */

/*
 * =============================================================================
 * REFERENCED DATA STRUCTURES
 * =============================================================================
 */

typedef unsigned long long sector_t;

/* Device state flags */
enum rdev_flags {
	Faulty,           /* Device is faulty */
	WriteErrorSeen,   /* Write error observed on this device */
};

#define REQ_NOWAIT  (1 << 20)

/*
 * bvec_iter - Bio iterator
 */
struct bvec_iter {
	sector_t bi_sector;
	unsigned int bi_size;
};

/*
 * bio - Block I/O descriptor
 */
struct bio {
	struct bvec_iter bi_iter;
	unsigned int bi_opf;
	/* ... other fields ... */
};

/*
 * md_rdev - Physical disk
 */
struct md_rdev {
	unsigned long flags;        /* State flags (Faulty, etc.) */
	atomic_t nr_pending;        /* Pending I/O count */
	/* ... other fields ... */
};

/*
 * raid1_info - Per-disk info
 */
struct raid1_info {
	struct md_rdev *rdev;       /* Physical device */
	struct md_rdev *replacement;/* Replacement device */
};

/*
 * r1conf - RAID-1 configuration
 */
struct r1conf {
	struct raid1_info *mirrors; /* Array of mirrors */
	int raid_disks;             /* Number of mirrors */
	/* ... other fields ... */
};

/*
 * r1bio - RAID-1 bio context
 */
struct r1bio {
	sector_t sector;            /* Logical sector */
	int sectors;                /* Sector count */
	struct bio *bios[];         /* Per-disk bios - MUST write to all */
};

/*
 * =============================================================================
 * REFERENCED HELPER FUNCTIONS
 * =============================================================================
 */

/*
 * wait_barrier - Wait for write barrier if resync active
 * @conf: configuration
 * @sector: sector being written
 * @nowait: return immediately if would block
 *
 * Ensures writes are ordered correctly with array resync.
 */
static bool wait_barrier(struct r1conf *conf, sector_t sector, bool nowait);

/*
 * alloc_r1bio - Allocate RAID-1 bio context
 */
static struct r1bio *alloc_r1bio(struct mddev *mddev, struct bio *bio);

/*
 * test_bit - Test a bit in flags
 * @bit: bit position
 * @flags: flags word
 */
static inline bool test_bit(int bit, const unsigned long *flags);

/*
 * atomic_inc - Atomically increment counter
 * @v: counter
 *
 * Tracks pending I/O count for each disk.
 */
static inline void atomic_inc(atomic_t *v);

/*
 * is_badblock - Check for known bad blocks
 * @rdev: device
 * @sector: starting sector
 * @sectors: number of sectors
 * @first_bad: output - first bad sector
 * @bad_sectors: output - number of bad sectors
 *
 * Returns: true if range contains bad blocks
 */
static int is_badblock(struct md_rdev *rdev, sector_t sector, int sectors,
		       sector_t *first_bad, sector_t *bad_sectors);

/*
 * =============================================================================
 * MAIN FUNCTION
 * =============================================================================
 */

static void raid1_write_request(struct mddev *mddev, struct bio *bio,
				int max_write_sectors)
{
	struct r1conf *conf = mddev->private;
	struct r1bio *r1_bio;
	int i, disks;
	int max_sectors;

	/*
	 * Register the new request and wait if the reconstruction
	 * thread has put up a bar for new requests.
	 * Continue immediately if no resync is active currently.
	 */
	if (!wait_barrier(conf, bio->bi_iter.bi_sector,
				bio->bi_opf & REQ_NOWAIT)) {
		bio_wouldblock_error(bio);
		return;
	}

	r1_bio = alloc_r1bio(mddev, bio);
	r1_bio->sectors = max_write_sectors;

	/*
	 * First select target devices under rcu_lock and
	 * inc refcount on their rdev. Record them by setting
	 * bios[x] to bio.
	 *
	 * IMPORTANT: We iterate through ALL disks and write to
	 * each healthy mirror copy.
	 */
	disks = conf->raid_disks * 2;  /* Account for replacement disks */
	max_sectors = r1_bio->sectors;

	for (i = 0; i < disks; i++) {
		struct md_rdev *rdev = conf->mirrors[i].rdev;

		r1_bio->bios[i] = NULL;

		/* Skip faulty or missing disks */
		if (!rdev || test_bit(Faulty, &rdev->flags))
			continue;

		/* Mark this disk for writing */
		atomic_inc(&rdev->nr_pending);

		/* Handle bad block avoidance */
		if (test_bit(WriteErrorSeen, &rdev->flags)) {
			sector_t first_bad;
			sector_t bad_sectors;
			int is_bad;

			is_bad = is_badblock(rdev, r1_bio->sector, max_sectors,
					     &first_bad, &bad_sectors);
			/* Handle bad sectors by adjusting write range */
		}

		/* Assign bio to this mirror for writing */
		r1_bio->bios[i] = bio;
	}

	/* All healthy mirrors now have the write queued */
	/* Writes proceed in parallel to all mirrors */
}
