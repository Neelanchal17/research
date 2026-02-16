/*
 * Code: Multi-Criteria Block Allocation with Fallback
 * Source: linux/fs/ext4/mballoc.c
 * Function: ext4_mb_regular_allocator()
 * Lines: 2984-3102
 *
 * Description:
 * This code implements ext4's sophisticated multi-block allocator.
 * It uses a multi-criteria approach with progressive fallback to
 * balance locality, fragmentation prevention, and allocation success.
 *
 * Chapter 41 (Fast File System / FFS) Concepts:
 * - Block groups: Divide disk into regions for locality
 * - Allocation goals: Prefer blocks near related data
 * - Buddy allocator: Power-of-2 allocation for less fragmentation
 * - Fallback strategies: Progressively relax constraints
 * - Stream allocation: Locality for sequential writes
 */

/*
 * =============================================================================
 * REFERENCED DATA STRUCTURES
 * =============================================================================
 */

/*
 * ext4_allocation_context - State for one allocation request
 *
 * Tracks goal, constraints, and results for a block allocation.
 */
struct ext4_allocation_context {
	struct super_block *ac_sb;     /* Superblock */
	struct inode *ac_inode;        /* Inode requesting blocks */

	/* Goal extent - where we'd ideally like to allocate */
	struct ext4_free_extent ac_g_ex;

	/* Best extent found so far */
	struct ext4_free_extent ac_b_ex;

	/* Original request extent */
	struct ext4_free_extent ac_o_ex;

	unsigned int ac_status;        /* AC_STATUS_* */
	unsigned int ac_flags;         /* EXT4_MB_HINT_* */
	unsigned int ac_criteria;      /* Current criteria level */
	unsigned int ac_2order;        /* Power-of-2 order (0 if not) */

	struct ext4_buddy *ac_e4b;     /* Buddy bitmap state */
	unsigned int ac_prefetch_ios;  /* Prefetch count */
	unsigned int ac_prefetch_nr;
	ext4_group_t ac_prefetch_grp;
	int ac_first_err;              /* First error encountered */
};

/*
 * ext4_free_extent - Describes a free extent
 */
struct ext4_free_extent {
	ext4_group_t fe_group;   /* Block group */
	ext4_grpblk_t fe_start;  /* Start block within group */
	ext4_grpblk_t fe_len;    /* Length in blocks */
};

/*
 * ext4_buddy - Buddy bitmap state for a block group
 */
struct ext4_buddy {
	struct buffer_head *bd_bh;      /* Block bitmap buffer */
	struct buffer_head *bd_buddy;   /* Buddy bitmap buffer */
	struct ext4_group_info *bd_info;
	struct super_block *bd_sb;
	ext4_group_t bd_group;
};

/* Allocation status values */
#define AC_STATUS_CONTINUE  0   /* Keep searching */
#define AC_STATUS_FOUND     1   /* Found suitable extent */
#define AC_STATUS_BREAK     2   /* Stop searching */

/* Allocation hint flags */
#define EXT4_MB_HINT_GOAL_ONLY  0x0100  /* Only try goal, don't search */
#define EXT4_MB_HINT_TRY_GOAL   0x0200  /* Try goal first */
#define EXT4_MB_HINT_FIRST      0x0400  /* Accept first free */
#define EXT4_MB_STREAM_ALLOC    0x0800  /* Streaming allocation */

/*
 * =============================================================================
 * REFERENCED HELPER FUNCTIONS
 * =============================================================================
 */

/*
 * ext4_mb_find_by_goal - Try to allocate at the goal location
 * @ac: allocation context with goal set
 * @e4b: buddy bitmap state
 *
 * First-choice allocation: try to get blocks exactly where we want them.
 * Returns 0 on success, error otherwise.
 */
static int ext4_mb_find_by_goal(struct ext4_allocation_context *ac,
				struct ext4_buddy *e4b);

/*
 * ext4_mb_scan_groups - Scan block groups for free space
 * @ac: allocation context
 *
 * Scans block groups looking for free extent matching current criteria.
 * May increment ac_criteria if nothing found at current level.
 */
static int ext4_mb_scan_groups(struct ext4_allocation_context *ac);

/*
 * ext4_mb_try_best_found - Try to use best extent found so far
 * @ac: allocation context
 * @e4b: buddy bitmap state
 *
 * When search times out, try to use the best match we found.
 * May fail if another thread grabbed it first.
 */
static void ext4_mb_try_best_found(struct ext4_allocation_context *ac,
				   struct ext4_buddy *e4b);

/*
 * ext4_mb_prefetch_fini - Finish prefetch operation
 * @sb: superblock
 * @grp: starting group
 * @nr: number of groups
 *
 * Clean up after prefetching block group bitmaps.
 */
static void ext4_mb_prefetch_fini(struct super_block *sb,
				  ext4_group_t grp, unsigned int nr);

/*
 * EXT4_SB - Get ext4 superblock info
 * @sb: VFS superblock
 */
#define EXT4_SB(sb)  ((struct ext4_sb_info *)(sb)->s_fs_info)

/*
 * MB_NUM_ORDERS - Number of buddy orders supported
 * @sb: superblock
 *
 * Buddy allocator supports orders 0 to MB_NUM_ORDERS-1.
 * Order N means 2^N contiguous blocks.
 */
#define MB_NUM_ORDERS(sb)  ((sb)->s_blocksize_bits + 2)

/*
 * fls - Find last (most significant) set bit
 * @x: value to search
 *
 * Returns bit position of highest set bit, or 0 if x is 0.
 * Used to find the log2 of a value.
 */
static inline int fls(unsigned int x);

/*
 * is_power_of_2 - Check if value is exact power of 2
 * @n: value to check
 */
static inline bool is_power_of_2(unsigned long n);

/*
 * array_index_nospec - Bounds-check array index
 * @index: index to check
 * @size: array size
 *
 * Prevents speculative execution attacks on array access.
 */
#define array_index_nospec(index, size)  (index)

/*
 * mb_debug - Debug message macro
 */
#define mb_debug(sb, fmt, ...)  /* debug printing */

/*
 * =============================================================================
 * MAIN ALLOCATION FUNCTION
 * =============================================================================
 */

/*
 * Allocation criteria levels (from strictest to most relaxed):
 */
enum criteria {
	CR_POWER2_ALIGNED,   /* Power-of-2 aligned allocation */
	CR_GOAL_LEN_FAST,    /* Near goal, exact length, fast scan */
	CR_BEST_AVAIL_LEN,   /* Best available length */
	CR_GOAL_LEN_SLOW,    /* Near goal, slower thorough scan */
	CR_ANY_FREE,         /* Any free blocks */
	EXT4_MB_NUM_CRS      /* Number of criteria */
};

/**
 * ext4_mb_regular_allocator - main block allocation function
 * @ac: allocation context with request parameters
 *
 * ALGORITHM OVERVIEW:
 * 1. Try goal-based allocation (preferred location)
 * 2. If power-of-2 request, try buddy allocator first
 * 3. Progressively relax criteria until allocation succeeds
 * 4. Handle race conditions (lost chunks)
 *
 * KEY INSIGHT: The multi-criteria approach balances:
 * - Speed: Quick success for common cases
 * - Quality: Good locality and low fragmentation
 * - Reliability: Eventually find any free blocks
 */
static noinline_for_stack int
ext4_mb_regular_allocator(struct ext4_allocation_context *ac)
{
	ext4_group_t i;
	int err = 0;
	struct super_block *sb = ac->ac_sb;
	struct ext4_sb_info *sbi = EXT4_SB(sb);
	struct ext4_buddy e4b;

	BUG_ON(ac->ac_status == AC_STATUS_FOUND);

	/*
	 * STEP 1: TRY GOAL-BASED ALLOCATION
	 *
	 * The "goal" is a hint about where to allocate:
	 * - Near the file's other blocks (locality)
	 * - In the file's inode's block group (related data)
	 * - Near recently allocated blocks (temporal locality)
	 *
	 * This is the FFS principle: related data should be nearby.
	 */
	err = ext4_mb_find_by_goal(ac, &e4b);
	if (err || ac->ac_status == AC_STATUS_FOUND)
		goto out;

	/* GOAL_ONLY hint: Don't search if goal failed */
	if (unlikely(ac->ac_flags & EXT4_MB_HINT_GOAL_ONLY))
		goto out;

	/*
	 * STEP 2: SET UP POWER-OF-2 OPTIMIZATION
	 *
	 * If requested length is power of 2, use buddy allocator
	 * which can satisfy such requests very efficiently.
	 *
	 * KEY INSIGHT: Buddy allocation prevents external fragmentation
	 * by ensuring blocks can be coalesced back into larger chunks.
	 */
	i = fls(ac->ac_g_ex.fe_len);  /* Find last set bit = log2 ceiling */
	ac->ac_2order = 0;

	/*
	 * Only use buddy search for:
	 * 1. Requests >= s_mb_order2_reqs threshold
	 * 2. Requests <= maximum buddy order we support
	 * 3. Exact power-of-2 length
	 */
	if (i >= sbi->s_mb_order2_reqs && i <= MB_NUM_ORDERS(sb)) {
		if (is_power_of_2(ac->ac_g_ex.fe_len))
			ac->ac_2order = array_index_nospec(i - 1,
							   MB_NUM_ORDERS(sb));
	}

	/*
	 * STEP 3: STREAM ALLOCATION OPTIMIZATION
	 *
	 * For streaming writes (sequential file creation), use a global
	 * goal per hash bucket to pack related allocations together.
	 *
	 * KEY INSIGHT: This implements "soft" block group affinity
	 * without the strict constraints of traditional FFS.
	 */
	if (ac->ac_flags & EXT4_MB_STREAM_ALLOC) {
		int hash = ac->ac_inode->i_ino % sbi->s_mb_nr_global_goals;
		ac->ac_g_ex.fe_group = READ_ONCE(sbi->s_mb_last_groups[hash]);
		ac->ac_g_ex.fe_start = -1;
		ac->ac_flags &= ~EXT4_MB_HINT_TRY_GOAL;
	}

	/*
	 * STEP 4: PROGRESSIVE CRITERIA SEARCH
	 *
	 * Start with the fastest/strictest criteria and progressively
	 * relax until we find suitable blocks.
	 *
	 * CRITERIA ORDER:
	 * - CR_POWER2_ALIGNED: Fast buddy search for power-of-2
	 * - CR_GOAL_LEN_FAST: Quick scan for goal length
	 * - CR_BEST_AVAIL_LEN: Accept different length
	 * - CR_GOAL_LEN_SLOW: Thorough scan
	 * - CR_ANY_FREE: Accept any free blocks (last resort)
	 */
	ac->ac_criteria = CR_GOAL_LEN_FAST;
	if (ac->ac_2order)
		ac->ac_criteria = CR_POWER2_ALIGNED;  /* Start with buddy */

	ac->ac_e4b = &e4b;
	ac->ac_prefetch_ios = 0;
	ac->ac_first_err = 0;

repeat:
	/*
	 * MAIN SEARCH LOOP:
	 * Scan block groups with current criteria.
	 * If not found, ext4_mb_scan_groups increments ac_criteria
	 * and we try again with relaxed constraints.
	 */
	while (ac->ac_criteria < EXT4_MB_NUM_CRS) {
		err = ext4_mb_scan_groups(ac);
		if (err)
			goto out;

		if (ac->ac_status != AC_STATUS_CONTINUE)
			break;
	}

	/*
	 * STEP 5: HANDLE PARTIAL SUCCESS / RACE CONDITIONS
	 *
	 * If we found some blocks but didn't complete allocation,
	 * try to use what we found (best effort).
	 */
	if (ac->ac_b_ex.fe_len > 0 && ac->ac_status != AC_STATUS_FOUND &&
	    !(ac->ac_flags & EXT4_MB_HINT_FIRST)) {
		/*
		 * We've been searching too long. Let's try to allocate
		 * the best chunk we've found so far.
		 */
		ext4_mb_try_best_found(ac, &e4b);

		if (ac->ac_status != AC_STATUS_FOUND) {
			/*
			 * RACE CONDITION HANDLING:
			 * Another thread allocated "our" blocks.
			 * This is normal under concurrent allocation.
			 *
			 * Recovery: Reset and try again with any-free.
			 */
			int lost = atomic_inc_return(&sbi->s_mb_lost_chunks);
			mb_debug(sb, "lost chunk, group: %u, start: %d, "
				 "len: %d, lost: %d\n",
				 ac->ac_b_ex.fe_group, ac->ac_b_ex.fe_start,
				 ac->ac_b_ex.fe_len, lost);

			/* Reset and try anything free */
			ac->ac_b_ex.fe_group = 0;
			ac->ac_b_ex.fe_start = 0;
			ac->ac_b_ex.fe_len = 0;
			ac->ac_status = AC_STATUS_CONTINUE;
			ac->ac_flags |= EXT4_MB_HINT_FIRST;
			ac->ac_criteria = CR_ANY_FREE;  /* Most relaxed */
			goto repeat;
		}
	}

	/*
	 * STATISTICS:
	 * Track which criteria level succeeded for tuning.
	 */
	if (sbi->s_mb_stats && ac->ac_status == AC_STATUS_FOUND) {
		atomic64_inc(&sbi->s_bal_cX_hits[ac->ac_criteria]);
		if (ac->ac_flags & EXT4_MB_STREAM_ALLOC &&
		    ac->ac_b_ex.fe_group == ac->ac_g_ex.fe_group)
			atomic_inc(&sbi->s_bal_stream_goals);
	}

out:
	if (!err && ac->ac_status != AC_STATUS_FOUND && ac->ac_first_err)
		err = ac->ac_first_err;

	mb_debug(sb, "Best len %d, origin len %d, ac_status %u, "
		 "ac_flags 0x%x, cr %d ret %d\n",
		 ac->ac_b_ex.fe_len, ac->ac_o_ex.fe_len, ac->ac_status,
		 ac->ac_flags, ac->ac_criteria, err);

	/* Clean up any prefetched block group data */
	if (ac->ac_prefetch_nr)
		ext4_mb_prefetch_fini(sb, ac->ac_prefetch_grp,
				      ac->ac_prefetch_nr);

	return err;
}

/*
 * ALLOCATION QUALITY TRADE-OFFS:
 *
 * CR_POWER2_ALIGNED:
 * + Fast O(1) buddy lookup
 * + Perfect alignment for large allocations
 * - May waste space if request not exact power of 2
 *
 * CR_GOAL_LEN_FAST:
 * + Good locality (near goal)
 * + Exact requested length
 * - May miss better options with quick scan
 *
 * CR_BEST_AVAIL_LEN:
 * + Flexible on length (reduces fragmentation)
 * - May allocate more than needed
 *
 * CR_ANY_FREE:
 * + Guaranteed to succeed if space available
 * - Poor locality, may increase fragmentation
 *
 * The progressive fallback ensures we get good allocations when
 * possible, but always succeed when space is available.
 */

