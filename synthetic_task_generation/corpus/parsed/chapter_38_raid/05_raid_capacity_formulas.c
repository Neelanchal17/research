/*
 * Code: RAID Capacity and Evaluation Metrics
 * Source: Conceptual - based on linux/drivers/md/ implementations
 *
 * Description:
 * This file summarizes the key formulas for RAID capacity, reliability,
 * and performance as discussed in Chapter 38.
 *
 * Chapter 38 Concepts:
 * - RAID Evaluation (Section 38.3): Capacity, Reliability, Performance
 * - Trade-offs between different RAID levels
 */

/*
 * =============================================================================
 * REFERENCED DATA STRUCTURES
 * =============================================================================
 */

typedef unsigned long long sector_t;

/*
 * md_rdev - MD RAID device (physical disk)
 */
struct md_rdev {
	sector_t sectors;         /* Size of disk in sectors */
	struct list_head same_set; /* Link in array's device list */
	/* ... other fields ... */
};

/*
 * mddev - MD RAID array
 */
struct mddev {
	int raid_disks;           /* Number of configured disks */
	int max_degraded;         /* Max number of missing disks (1 for RAID-5) */
	sector_t dev_sectors;     /* Sectors per device (limited by smallest) */
	int level;                /* RAID level (0, 1, 5, 6, 10) */
	struct list_head disks;   /* List of md_rdev */
	/* ... other fields ... */
};

/*
 * =============================================================================
 * REFERENCED HELPER MACROS
 * =============================================================================
 */

/*
 * rdev_for_each - Iterate over all devices in array
 * @rdev: pointer to use as cursor
 * @mddev: the array
 */
#define rdev_for_each(rdev, mddev)  \
	list_for_each_entry(rdev, &(mddev)->disks, same_set)

/*
 * =============================================================================
 * RAID CAPACITY FORMULAS
 * =============================================================================
 *
 * These formulas determine usable capacity based on RAID level:
 *
 * RAID-0: N × B     (100% utilization, no redundancy)
 * RAID-1: B         (50% utilization, full mirroring)
 * RAID-5: (N-1) × B (one disk for parity, ~80% for 5 disks)
 * RAID-6: (N-2) × B (two disks for parity)
 *
 * Where:
 *   N = number of disks
 *   B = blocks per disk (smallest disk limits capacity)
 */

/*
 * RAID-0: Striping
 * -----------------
 * Capacity:    N * B (full capacity, no redundancy)
 * Reliability: 0 disk failures tolerated (any failure = data loss)
 * Performance:
 *   - Sequential: N * S (full bandwidth)
 *   - Random:     N * R (full IOPS)
 *
 * Where N = number of disks, B = blocks per disk,
 *       S = sequential bandwidth, R = random IOPS
 */
static sector_t raid0_size(struct mddev *mddev)
{
	sector_t array_sectors = 0;
	struct md_rdev *rdev;

	/* Sum all disk capacities - no redundancy overhead */
	rdev_for_each(rdev, mddev)
		array_sectors += rdev->sectors;

	return array_sectors;  /* N * B */
}

/*
 * RAID-1: Mirroring
 * -----------------
 * Capacity:    (N * B) / 2 (50% overhead for mirrors)
 * Reliability: 1 disk failure guaranteed, up to N/2 with luck
 * Performance:
 *   - Sequential Read:  (N/2) * S
 *   - Sequential Write: (N/2) * S (must write both copies)
 *   - Random Read:      N * R (can read from any mirror)
 *   - Random Write:     (N/2) * R (must write both copies)
 */
static sector_t raid1_size(struct mddev *mddev)
{
	/* Capacity is limited by smallest disk, divided by mirror count */
	return mddev->dev_sectors;  /* (N * B) / 2 */
}

/*
 * RAID-5: Parity
 * --------------
 * Capacity:    (N - 1) * B (one disk worth for parity)
 * Reliability: 1 disk failure tolerated
 * Performance:
 *   - Sequential Read:  (N-1) * S
 *   - Sequential Write: (N-1) * S (full stripe writes)
 *   - Random Read:      (N-1) * R
 *   - Random Write:     Complex - parity bottleneck
 */
static sector_t raid5_size(struct mddev *mddev)
{
	int data_disks = mddev->raid_disks - mddev->max_degraded;
	return data_disks * mddev->dev_sectors;  /* (N-1) * B */
}
