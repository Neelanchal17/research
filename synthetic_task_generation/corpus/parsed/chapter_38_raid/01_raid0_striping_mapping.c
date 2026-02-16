/*
 * Code: RAID-0 Striping - Logical to Physical Block Mapping
 * Source: linux/drivers/md/raid0.c
 * Function: map_sector()
 * Lines: 320-355
 *
 * Description:
 * This function implements the RAID-0 striping formula from Chapter 38.
 * It maps a logical sector address to a specific physical disk and offset.
 * The formula used is essentially:
 *   Disk = (sector / chunk_size) % number_of_disks
 *   Offset = ((sector / chunk_size) / number_of_disks) * chunk_size + (sector % chunk_size)
 *
 * Chapter 38 Concepts:
 * - RAID-0 Striping (Section 38.4): Data is striped across disks in round-robin
 * - RAID Mapping Problem: Given logical block A, compute disk and offset
 * - Chunk size: Determines how many sectors form one stripe unit
 */

/*
 * =============================================================================
 * REFERENCED DATA STRUCTURES
 * =============================================================================
 */

typedef unsigned long long sector_t;

/*
 * strip_zone - Zone of contiguous stripe space
 *
 * RAID-0 may have multiple zones if disks have different sizes.
 * Each zone uses a subset of disks for striping.
 */
struct strip_zone {
	sector_t zone_end;       /* Last sector in this zone + 1 */
	sector_t dev_start;      /* Starting sector on disks */
	int nb_dev;              /* Number of disks in this zone */
};

/*
 * r0conf - RAID-0 configuration
 */
struct r0conf {
	struct strip_zone *strip_zone;  /* Array of zones */
	struct md_rdev **devlist;       /* Array of all disks */
	int nr_strip_zones;             /* Number of zones */
};

/*
 * md_rdev - MD RAID device
 *
 * Represents a single physical disk in the array.
 */
struct md_rdev {
	struct block_device *bdev;  /* Block device */
	sector_t sectors;           /* Size in sectors */
	sector_t data_offset;       /* Offset where data starts */
	/* ... other fields ... */
};

/*
 * mddev - MD RAID device (array)
 */
struct mddev {
	void *private;              /* Pointer to r0conf/r1conf/r5conf */
	int raid_disks;             /* Number of configured disks */
	unsigned int chunk_sectors; /* Chunk size in sectors */
	/* ... other fields ... */
};

/*
 * =============================================================================
 * REFERENCED HELPER FUNCTIONS
 * =============================================================================
 */

/*
 * is_power_of_2 - Check if value is power of 2
 * @n: value to check
 *
 * Power-of-2 chunk sizes allow fast modulo via bit masking.
 */
static inline bool is_power_of_2(unsigned long n);

/*
 * ffz - Find first zero bit
 * @word: value to search
 *
 * Used to compute log2 of power-of-2 chunk size.
 */
static inline unsigned long ffz(unsigned long word);

/*
 * sector_div - 64-bit division with remainder
 * @sector: dividend (modified to quotient)
 * @divisor: divisor
 *
 * Returns: remainder
 * Modifies: sector becomes quotient
 *
 * Used for the mapping calculation to get both disk number and offset.
 */
static inline u32 sector_div(sector_t *n, u32 divisor);

/*
 * =============================================================================
 * MAIN FUNCTION
 * =============================================================================
 */

/*
 * remaps the bio to the target device. we separate two flows.
 * power 2 flow and a general flow for the sake of performance
 */
static struct md_rdev *map_sector(struct mddev *mddev, struct strip_zone *zone,
				sector_t sector, sector_t *sector_offset)
{
	unsigned int sect_in_chunk;
	sector_t chunk;
	struct r0conf *conf = mddev->private;
	int raid_disks = conf->strip_zone[0].nb_dev;
	unsigned int chunk_sects = mddev->chunk_sectors;

	/* Optimized path for power-of-2 chunk sizes */
	if (is_power_of_2(chunk_sects)) {
		int chunksect_bits = ffz(~chunk_sects);
		/* find the sector offset inside the chunk */
		sect_in_chunk  = sector & (chunk_sects - 1);  /* sector % chunk_size */
		sector >>= chunksect_bits;                     /* sector / chunk_size */
		/* chunk in zone */
		chunk = *sector_offset;
		/* quotient is the chunk in real device */
		sector_div(chunk, zone->nb_dev << chunksect_bits);
	} else {
		/* General case for non-power-of-2 chunk sizes */
		sect_in_chunk = sector_div(sector, chunk_sects);
		chunk = *sector_offset;
		sector_div(chunk, chunk_sects * zone->nb_dev);
	}
	/*
	 * position the bio over the real device
	 * real sector = chunk in device + starting of zone + position in chunk
	 */
	*sector_offset = (chunk * chunk_sects) + sect_in_chunk;
	/* Select disk: Disk = sector % number_of_disks */
	return conf->devlist[(zone - conf->strip_zone)*raid_disks
			     + sector_div(sector, zone->nb_dev)];
}
