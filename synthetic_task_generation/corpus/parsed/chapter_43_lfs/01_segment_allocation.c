/*
 * Code: F2FS Segment Allocation (LFS-style)
 * Source: linux/fs/f2fs/segment.c
 * Function: new_curseg()
 * Lines: 2995-3023
 *
 * Description:
 * This function allocates a new current working segment in LFS manner.
 * F2FS always writes to new segments sequentially, never overwriting
 * existing data - a core principle of log-structured file systems.
 *
 * Chapter 43 (LFS) Concepts:
 * - Sequential writes: Always write to end of log
 * - Segment: Unit of allocation in F2FS (typically 2MB)
 * - Current segment (curseg): Where new writes go
 * - Write buffering: Collect writes before segment switch
 */

/*
 * =============================================================================
 * REFERENCED DATA STRUCTURES
 * =============================================================================
 */

/* Allocation modes */
#define LFS  0  /* Log-structured: Sequential writes only */
#define SSR  1  /* Slack Space Recycling: Fill holes */

/* Current segment types */
enum {
	CURSEG_HOT_DATA = 0,     /* Hot data (frequently updated) */
	CURSEG_WARM_DATA,        /* Warm data */
	CURSEG_COLD_DATA,        /* Cold data (rarely updated) */
	CURSEG_HOT_NODE,         /* Hot node pages */
	CURSEG_WARM_NODE,        /* Warm node pages */
	CURSEG_COLD_NODE,        /* Cold node pages */
	CURSEG_COLD_DATA_PINNED, /* Pinned cold data */
	CURSEG_ALL_DATA_ATGC,    /* Age-threshold GC segment */
	NR_CURSEG_TYPE,
};

/* Filesystem modes for testing */
enum {
	FS_MODE_ADAPTIVE,     /* Normal adaptive mode */
	FS_MODE_LFS,          /* Force LFS mode */
	FS_MODE_FRAGMENT_SEG, /* Fragment at segment level */
	FS_MODE_FRAGMENT_BLK, /* Fragment at block level */
};

/*
 * curseg_info - Current segment information
 * Tracks the active writing position for each segment type
 */
struct curseg_info {
	struct mutex curseg_mutex;      /* Segment lock */
	struct f2fs_summary_block *sum_blk; /* Summary block */
	struct rw_semaphore journal_rwsem;
	struct f2fs_journal *journal;   /* Journal for this segment */
	unsigned int segno;             /* Current segment number */
	unsigned int zone;              /* Current zone */
	unsigned int next_segno;        /* Next segment to use */
	unsigned int next_blkoff;       /* Next block offset */
	unsigned int alloc_type;        /* LFS or SSR */
	unsigned short seg_type;        /* Segment type */
	unsigned short inited:1;        /* Initialized flag */
	unsigned int fragment_remained_chunk; /* For fragment testing */
};

/*
 * f2fs_sb_info - F2FS superblock info
 */
struct f2fs_sb_info {
	struct super_block *sb;         /* VFS superblock */
	struct f2fs_super_block *raw_super; /* On-disk superblock */
	struct curseg_info *curseg_array;   /* Current segments */
	unsigned int segs_per_sec;      /* Segments per section */
	unsigned int secs_per_zone;     /* Sections per zone */
	unsigned int blocks_per_seg;    /* Blocks per segment */
	unsigned int max_fragment_chunk;/* Max fragment chunk size */
	/* ... other fields ... */
};

/*
 * f2fs_mount_info - Mount options
 */
#define F2FS_OPTION(sbi)  ((sbi)->mount_opt)

/*
 * =============================================================================
 * REFERENCED HELPER FUNCTIONS
 * =============================================================================
 */

/*
 * CURSEG_I - Get curseg_info for segment type
 * @sbi: superblock info
 * @type: segment type
 */
#define CURSEG_I(sbi, type)  (&(sbi)->curseg_array[type])

/*
 * write_sum_page - Write summary page for segment
 * @sbi: superblock info
 * @sum_blk: summary block
 * @segno: segment number
 *
 * Writes the segment summary to disk before switching segments.
 */
static void write_sum_page(struct f2fs_sb_info *sbi,
			   struct f2fs_summary_block *sum_blk,
			   unsigned int segno);

/*
 * __get_next_segno - Get next segment number
 * @sbi: superblock info
 * @type: segment type
 *
 * Determines the next segment based on allocation policy.
 */
static unsigned int __get_next_segno(struct f2fs_sb_info *sbi, int type);

/*
 * get_new_segment - Get a completely free segment
 * @sbi: superblock info
 * @segno: output segment number
 * @new_sec: require new section
 * @pinning: pinned allocation
 *
 * Core LFS operation: finds an unused segment for sequential writes.
 */
static int get_new_segment(struct f2fs_sb_info *sbi, unsigned int *segno,
			   bool new_sec, bool pinning);

/*
 * reset_curseg - Reset curseg to beginning of segment
 * @sbi: superblock info
 * @type: segment type
 * @modified: modification flag
 */
static void reset_curseg(struct f2fs_sb_info *sbi, int type, int modified);

/*
 * reset_curseg_fields - Reset curseg fields on error
 */
static void reset_curseg_fields(struct curseg_info *curseg);

/*
 * get_random_u32_inclusive - Get random value in range
 */
static u32 get_random_u32_inclusive(u32 floor, u32 ceil);

/*
 * =============================================================================
 * MAIN FUNCTION
 * =============================================================================
 */

/*
 * Allocate a current working segment.
 * This function always allocates a free segment in LFS manner.
 */
static int new_curseg(struct f2fs_sb_info *sbi, int type, bool new_sec)
{
	struct curseg_info *curseg = CURSEG_I(sbi, type);
	unsigned int segno = curseg->segno;
	bool pinning = type == CURSEG_COLD_DATA_PINNED;
	int ret;

	/*
	 * If we already have an initialized segment, write out its
	 * summary page before switching to a new segment.
	 * The summary page contains metadata about blocks in the segment.
	 */
	if (curseg->inited)
		write_sum_page(sbi, curseg->sum_blk, segno);

	/* Get next segment number based on allocation policy */
	segno = __get_next_segno(sbi, type);

	/*
	 * Get a new free segment.
	 * In LFS, we always need a completely free segment to write to.
	 * This is the core difference from update-in-place filesystems.
	 */
	ret = get_new_segment(sbi, &segno, new_sec, pinning);
	if (ret) {
		if (ret == -ENOSPC)
			reset_curseg_fields(curseg);
		return ret;
	}

	/* Set up the new current segment */
	curseg->next_segno = segno;
	reset_curseg(sbi, type, 1);

	/*
	 * Mark this segment as using LFS allocation mode.
	 * This means sequential writes only, no random updates.
	 */
	curseg->alloc_type = LFS;

	/* For fragment mode testing, set random chunk size */
	if (F2FS_OPTION(sbi).fs_mode == FS_MODE_FRAGMENT_BLK)
		curseg->fragment_remained_chunk =
				get_random_u32_inclusive(1, sbi->max_fragment_chunk);
	return 0;
}
