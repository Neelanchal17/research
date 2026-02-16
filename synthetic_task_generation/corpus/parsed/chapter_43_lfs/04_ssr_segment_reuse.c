/*
 * Code: F2FS SSR (Slack Space Recycling) Segment Allocation
 * Source: linux/fs/f2fs/segment.c
 * Function: get_ssr_segment()
 * Lines: 3216-3272
 *
 * Description:
 * SSR allows F2FS to fill holes in partially-used segments instead
 * of always allocating new segments. This is a hybrid approach that
 * balances LFS benefits with space efficiency.
 *
 * Chapter 43 (LFS) Concepts:
 * - Threaded logging: Reuse holes in existing segments
 * - Victim selection: Choose segment to fill from dirty list
 * - Cost-benefit analysis: Balance cleaning overhead vs space gain
 * - Hot/cold separation: Maintain data temperature during SSR
 */

/*
 * =============================================================================
 * REFERENCED DATA STRUCTURES
 * =============================================================================
 */

#define NULL_SEGNO  ((unsigned int)(~0))

/* Segment type counts */
#define NR_CURSEG_DATA_TYPE  3  /* HOT/WARM/COLD data */
#define NR_CURSEG_NODE_TYPE  3  /* HOT/WARM/COLD node */

/* Current segment types */
enum {
	CURSEG_HOT_DATA = 0,
	CURSEG_WARM_DATA,
	CURSEG_COLD_DATA,
	CURSEG_HOT_NODE,
	CURSEG_WARM_NODE,
	CURSEG_COLD_NODE,
};

/* GC types for victim selection */
enum {
	FG_GC = 0,  /* Foreground: Immediate need */
	BG_GC = 1,  /* Background: Proactive cleaning */
};

/*
 * curseg_info - Current segment info
 */
struct curseg_info {
	struct mutex curseg_mutex;
	struct f2fs_summary_block *sum_blk;
	unsigned int segno;            /* Current segment number */
	unsigned int zone;             /* Current zone */
	unsigned int next_segno;       /* Next segment to allocate */
	unsigned int next_blkoff;      /* Next block offset */
	unsigned int alloc_type;       /* LFS or SSR */
	unsigned short seg_type;       /* Segment type */
	unsigned short inited:1;       /* Initialized */
};

/* SBI flags */
#define SBI_CP_DISABLED  0x20  /* Checkpoint disabled (e.g., for fsync) */

/*
 * =============================================================================
 * REFERENCED HELPER FUNCTIONS
 * =============================================================================
 */

/*
 * CURSEG_I - Get curseg for type
 */
#define CURSEG_I(sbi, type)  (&(sbi)->curseg_array[type])

/*
 * IS_NODESEG - Check if segment type is for nodes
 * @type: segment type
 *
 * Returns true if this is a node segment type.
 */
static inline bool IS_NODESEG(unsigned short type)
{
	return type >= CURSEG_HOT_NODE && type <= CURSEG_COLD_NODE;
}

/*
 * sanity_check_seg_type - Validate segment type
 * @sbi: superblock info
 * @type: segment type
 */
static void sanity_check_seg_type(struct f2fs_sb_info *sbi,
				  unsigned short type);

/*
 * f2fs_get_victim - Select victim segment for GC/SSR
 * @sbi: superblock info
 * @segno: output segment number
 * @gc_type: FG_GC or BG_GC
 * @type: segment type
 * @alloc_mode: allocation mode
 * @age: segment age threshold
 * @one_time: one-time selection
 *
 * Selects a segment with invalid (dead) blocks to reuse.
 * This is the core of cost-benefit victim selection.
 * Returns 0 on success (victim found), non-zero on failure.
 */
static int f2fs_get_victim(struct f2fs_sb_info *sbi, unsigned int *segno,
			   int gc_type, int type, int alloc_mode,
			   unsigned long long age, bool one_time);

/*
 * is_sbi_flag_set - Check if SBI flag is set
 */
static inline bool is_sbi_flag_set(struct f2fs_sb_info *sbi, unsigned int flag);

/*
 * get_free_segment - Get completely free segment from dirty list
 * @sbi: superblock info
 *
 * Last resort when SSR cannot find a suitable victim.
 */
static unsigned int get_free_segment(struct f2fs_sb_info *sbi);

/*
 * =============================================================================
 * MAIN FUNCTION
 * =============================================================================
 */

static int get_ssr_segment(struct f2fs_sb_info *sbi, int type,
				int alloc_mode, unsigned long long age)
{
	struct curseg_info *curseg = CURSEG_I(sbi, type);
	unsigned segno = NULL_SEGNO;
	unsigned short seg_type = curseg->seg_type;
	int i, cnt;
	bool reversed = false;

	sanity_check_seg_type(sbi, seg_type);

	/*
	 * First, try to find a victim segment of the same type.
	 * f2fs_get_victim() selects based on valid block count
	 * (prefer segments with more invalid blocks).
	 */
	if (!f2fs_get_victim(sbi, &segno, BG_GC, seg_type,
				alloc_mode, age, false)) {
		curseg->next_segno = segno;
		return 1;
	}

	/*
	 * For node segments, try other node segment types.
	 * This maintains the node/data separation in the log.
	 */
	if (IS_NODESEG(seg_type)) {
		if (seg_type >= CURSEG_WARM_NODE) {
			reversed = true;
			i = CURSEG_COLD_NODE;
		} else {
			i = CURSEG_HOT_NODE;
		}
		cnt = NR_CURSEG_NODE_TYPE;
	} else {
		/*
		 * For data segments, try other data segment types.
		 * Try cold first if current is warm, maintaining temperature.
		 */
		if (seg_type >= CURSEG_WARM_DATA) {
			reversed = true;
			i = CURSEG_COLD_DATA;
		} else {
			i = CURSEG_HOT_DATA;
		}
		cnt = NR_CURSEG_DATA_TYPE;
	}

	/*
	 * Iterate through other segment types looking for a victim.
	 * This allows SSR to use any compatible segment type.
	 */
	for (; cnt-- > 0; reversed ? i-- : i++) {
		if (i == seg_type)
			continue;
		if (!f2fs_get_victim(sbi, &segno, BG_GC, i,
					alloc_mode, age, false)) {
			curseg->next_segno = segno;
			return 1;
		}
	}

	/*
	 * Last resort for checkpoint-disabled mode:
	 * Look for completely free segments in the dirty list.
	 */
	if (unlikely(is_sbi_flag_set(sbi, SBI_CP_DISABLED))) {
		segno = get_free_segment(sbi);
		if (segno != NULL_SEGNO) {
			curseg->next_segno = segno;
			return 1;
		}
	}

	/* No suitable segment found for SSR */
	return 0;
}
