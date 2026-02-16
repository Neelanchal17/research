/*
 * Code: F2FS Cost-Benefit Garbage Collection Algorithm
 * Source: linux/fs/f2fs/gc.c
 * Functions: get_cb_cost(), get_gc_cost(), __lookup_victim_entry()
 * Lines: 363-468
 *
 * Description:
 * This code implements F2FS's cost-benefit garbage collection algorithm.
 * It selects victim segments for cleaning based on both utilization
 * (how much valid data) and age (how recently modified), implementing
 * the key LFS insight that age matters for GC efficiency.
 *
 * Chapter 43 (Log-structured File Systems) Concepts:
 * - Garbage collection: Reclaim space from partially-valid segments
 * - Cost-benefit analysis: Balance cleaning cost vs. space reclaimed
 * - Hot/cold separation: Recently modified data likely to change again
 * - Greedy vs CB: Simple utilization vs. age-aware selection
 * - Victim selection: Choose which segment to clean
 */

/*
 * =============================================================================
 * REFERENCED DATA STRUCTURES
 * =============================================================================
 */

/* Invalid modification time sentinel */
#define INVALID_MTIME  (~(unsigned long long)0)

/*
 * f2fs_sb_info - F2FS superblock information
 */
struct f2fs_sb_info {
	struct sit_info *sit_info;           /* Segment information table */
	struct atgc_management am;           /* Age-based GC management */
	/* ... other fields ... */
};

/*
 * sit_info - Segment Information Table
 *
 * Tracks valid blocks and modification times for each segment.
 */
struct sit_info {
	unsigned long long min_mtime;    /* Oldest segment mtime */
	unsigned long long max_mtime;    /* Newest segment mtime */
	/* ... other fields ... */
};

/*
 * seg_entry - Per-segment metadata
 */
struct seg_entry {
	unsigned int ckpt_valid_blocks;  /* Valid blocks at last checkpoint */
	/* ... other fields ... */
};

/*
 * victim_sel_policy - GC victim selection policy
 */
struct victim_sel_policy {
	int alloc_mode;      /* SSR or LFS mode */
	int gc_mode;         /* GC_GREEDY or GC_CB */
	bool one_time_gc;    /* Quick GC flag */
};

/*
 * victim_entry - Entry in victim RB tree
 *
 * Candidates for GC are organized by modification time for efficient
 * selection of old (cold) segments.
 */
struct victim_entry {
	struct rb_node rb_node;          /* RB tree linkage */
	unsigned long long mtime;        /* Modification time */
	unsigned int segno;              /* Segment number */
};

/*
 * atgc_management - Age-based GC management
 */
struct atgc_management {
	struct rb_root_cached root;      /* RB tree of victim candidates */
};

/*
 * =============================================================================
 * REFERENCED HELPER FUNCTIONS AND MACROS
 * =============================================================================
 */

/*
 * SIT_I - Get segment information table
 * @sbi: superblock info
 */
#define SIT_I(sbi)  ((sbi)->sit_info)

/*
 * f2fs_usable_segs_in_sec - Get usable segments per section
 * @sbi: superblock info
 *
 * A section is a group of segments. Returns how many segments
 * in a section are usable (may be less for zoned devices).
 */
static unsigned int f2fs_usable_segs_in_sec(struct f2fs_sb_info *sbi);

/*
 * f2fs_get_section_mtime - Get modification time for section
 * @sbi: superblock info
 * @segno: segment number
 *
 * Returns the modification time of the section containing this segment.
 */
static unsigned long long f2fs_get_section_mtime(struct f2fs_sb_info *sbi,
						 unsigned int segno);

/*
 * get_valid_blocks - Get count of valid blocks in segment
 * @sbi: superblock info
 * @segno: segment number
 * @use_section: if true, count for entire section
 *
 * Returns number of blocks that contain live data.
 */
static unsigned int get_valid_blocks(struct f2fs_sb_info *sbi,
				     unsigned int segno, bool use_section);

/*
 * get_seg_entry - Get segment entry from SIT
 * @sbi: superblock info
 * @segno: segment number
 */
static struct seg_entry *get_seg_entry(struct f2fs_sb_info *sbi,
				       unsigned int segno);

/*
 * BLKS_TO_SEGS - Convert block count to segment count
 * @sbi: superblock info
 * @blks: block count
 */
#define BLKS_TO_SEGS(sbi, blks)  /* convert blocks to segments */

/*
 * CAP_BLKS_PER_SEC - Capacity in blocks per section
 * @sbi: superblock info
 */
#define CAP_BLKS_PER_SEC(sbi)    /* blocks per section */

/*
 * f2fs_bug_on - Assert condition
 * @sbi: superblock info
 * @cond: condition that should be false
 */
#define f2fs_bug_on(sbi, cond)   /* BUG_ON equivalent */

/*
 * div64_u64 - 64-bit division
 * @dividend: value to divide
 * @divisor: value to divide by
 *
 * Returns dividend / divisor.
 */
static inline u64 div64_u64(u64 dividend, u64 divisor);

/*
 * rb_entry - Get structure containing rb_node
 * @ptr: pointer to rb_node
 * @type: structure type
 * @member: name of rb_node member
 */
#define rb_entry(ptr, type, member)  container_of(ptr, type, member)

/*
 * =============================================================================
 * MAIN GC ALGORITHM
 * =============================================================================
 */

/*
 * GARBAGE COLLECTION OVERVIEW:
 *
 * In a log-structured file system:
 * 1. All writes go to the log head (append-only)
 * 2. Updates create new versions, old versions become garbage
 * 3. Eventually must reclaim space by cleaning segments
 *
 * Cleaning a segment:
 * 1. Read all valid blocks
 * 2. Write them to new location
 * 3. Mark segment as free
 *
 * Cost = valid_blocks (data to copy)
 * Benefit = 1 - valid_ratio (space reclaimed)
 */

/*
 * GC mode selection:
 * - SSR (Slack Space Recycling): Use holes in segments
 * - LFS (Log-structured): Clean entire segments
 */
#define SSR		0
#define LFS		1

/* GC algorithm selection */
#define GC_GREEDY	0	/* Simple: lowest utilization first */
#define GC_CB		1	/* Cost-benefit: considers age too */

/**
 * get_cb_cost - calculate cost-benefit score for segment selection
 * @sbi: superblock info
 * @segno: segment number to evaluate
 *
 * COST-BENEFIT FORMULA:
 * The original LFS paper proposes:
 *   Benefit/Cost = (free_space × age) / (1 + valid_data)
 *
 * This implementation uses:
 *   score = UINT_MAX - ((100 × (100 - u) × age) / (100 + u))
 *
 * Where:
 *   u = utilization (0-100%)
 *   age = normalized age (0-100)
 *
 * KEY INSIGHT: We return COST, not benefit, so lower is better.
 * UINT_MAX minus benefit gives us cost ordering.
 */
static unsigned int get_cb_cost(struct f2fs_sb_info *sbi, unsigned int segno)
{
	struct sit_info *sit_i = SIT_I(sbi);
	unsigned long long mtime = 0;
	unsigned int vblocks;
	unsigned char age = 0;
	unsigned char u;
	unsigned int usable_segs_per_sec = f2fs_usable_segs_in_sec(sbi);

	/*
	 * GET MODIFICATION TIME:
	 * Segments track when they were last modified.
	 */
	mtime = f2fs_get_section_mtime(sbi, segno);
	f2fs_bug_on(sbi, mtime == INVALID_MTIME);

	/*
	 * CALCULATE UTILIZATION:
	 * vblocks = number of valid (non-garbage) blocks
	 * u = utilization percentage
	 */
	vblocks = get_valid_blocks(sbi, segno, true);
	vblocks = div_u64(vblocks, usable_segs_per_sec);
	u = BLKS_TO_SEGS(sbi, vblocks * 100);

	/*
	 * NORMALIZE AGE TO 0-100:
	 *
	 * Older segments get higher age scores (more likely to be cold).
	 * Newer segments get lower age scores (more likely to be hot).
	 *
	 * Formula: age = 100 - ((mtime - min) / (max - min)) × 100
	 *
	 * KEY INSIGHT: We track min/max mtime to normalize ages.
	 * This adapts to actual workload characteristics.
	 */
	if (mtime < sit_i->min_mtime)
		sit_i->min_mtime = mtime;
	if (mtime > sit_i->max_mtime)
		sit_i->max_mtime = mtime;

	if (sit_i->max_mtime != sit_i->min_mtime)
		age = 100 - div64_u64(100 * (mtime - sit_i->min_mtime),
				sit_i->max_mtime - sit_i->min_mtime);

	/*
	 * COST-BENEFIT CALCULATION:
	 *
	 * Numerator: (100 - u) × age
	 *   - High when utilization is LOW (more free space)
	 *   - High when age is HIGH (less likely to be modified again)
	 *
	 * Denominator: (100 + u)
	 *   - High when utilization is HIGH (more to copy)
	 *
	 * So: High benefit when low utilization AND old
	 *     Low cost when few valid blocks to copy
	 *
	 * We return UINT_MAX - benefit so lower return = better victim.
	 */
	return UINT_MAX - ((100 * (100 - u) * age) / (100 + u));
}

/**
 * get_gc_cost - get cost for victim selection based on current mode
 * @sbi: superblock info
 * @segno: segment to evaluate
 * @p: victim selection policy
 * @valid_thresh_ratio: threshold for one-time GC
 *
 * Routes to appropriate algorithm based on current GC mode.
 */
static inline unsigned int get_gc_cost(struct f2fs_sb_info *sbi,
			unsigned int segno, struct victim_sel_policy *p,
			unsigned int valid_thresh_ratio)
{
	/*
	 * SSR MODE: Slack Space Recycling
	 * Just use valid block count - we're filling holes, not cleaning.
	 */
	if (p->alloc_mode == SSR)
		return get_seg_entry(sbi, segno)->ckpt_valid_blocks;

	/*
	 * ONE-TIME GC THRESHOLD:
	 * Skip segments above validity threshold for quick GC.
	 */
	if (p->one_time_gc && (valid_thresh_ratio < 100) &&
			(get_valid_blocks(sbi, segno, true) >=
			CAP_BLKS_PER_SEC(sbi) * valid_thresh_ratio / 100))
		return UINT_MAX;  /* Don't select this segment */

	/*
	 * LFS MODE: Full segment cleaning
	 */
	if (p->gc_mode == GC_GREEDY)
		/*
		 * GREEDY: Simply pick lowest utilization.
		 * Simple but ignores data age/temperature.
		 */
		return get_valid_blocks(sbi, segno, true);
	else if (p->gc_mode == GC_CB)
		/*
		 * COST-BENEFIT: Consider both utilization and age.
		 * More sophisticated, better for mixed workloads.
		 */
		return get_cb_cost(sbi, segno);

	f2fs_bug_on(sbi, 1);
	return 0;
}

/**
 * __lookup_victim_entry - lookup victim in RB tree ordered by mtime
 * @sbi: superblock info
 * @mtime: modification time to search for
 *
 * For efficient victim selection, F2FS maintains an RB tree of
 * candidate victims sorted by modification time.
 *
 * KEY INSIGHT: RB tree allows O(log n) lookup of oldest segments,
 * which are prime candidates for cost-benefit cleaning.
 */
static struct victim_entry *__lookup_victim_entry(struct f2fs_sb_info *sbi,
					unsigned long long mtime)
{
	struct atgc_management *am = &sbi->am;
	struct rb_node *node = am->root.rb_root.rb_node;
	struct victim_entry *ve = NULL;

	while (node) {
		ve = rb_entry(node, struct victim_entry, rb_node);

		if (mtime < ve->mtime)
			node = node->rb_left;
		else
			node = node->rb_right;
	}
	return ve;
}

/*
 * GREEDY vs COST-BENEFIT TRADE-OFFS:
 *
 * GREEDY (gc_mode = GC_GREEDY):
 * + Simple to implement and understand
 * + Good when all data has similar temperature
 * - Doesn't consider that hot data will create garbage again
 * - May clean recently-written segments repeatedly
 *
 * COST-BENEFIT (gc_mode = GC_CB):
 * + Considers data temperature (age)
 * + Cleans cold data preferentially
 * + Better for mixed hot/cold workloads
 * - More complex calculation
 * - Requires tracking modification times
 *
 * WHY AGE MATTERS:
 * If we clean a segment of recently-modified data, that data
 * is likely to be modified again soon, creating more garbage.
 * Better to clean old data that has "stabilized."
 *
 * OPTIMAL CLEANING:
 * The LFS paper shows that cost-benefit approaches optimal
 * when the benefit of delaying cleaning is considered.
 */

