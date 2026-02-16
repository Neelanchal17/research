/*
 * Code: ext4 Goal-Based Block Allocation
 * Source: linux/fs/ext4/mballoc.c
 * Function: ext4_mb_find_by_goal()
 * Lines: 2418-2460
 *
 * Description:
 * This function tries to allocate blocks at a specific goal location.
 * The goal is typically near the file's inode or previous blocks,
 * implementing FFS-style locality optimization.
 *
 * Chapter 41 (FFS) Concepts:
 * - Goal-based allocation: Try to allocate at preferred location
 * - Locality optimization: Keep file data contiguous
 * - Fallback: If goal fails, use broader search
 * - Preallocation: May allocate extra for future growth
 */

/*
 * =============================================================================
 * REFERENCED DATA STRUCTURES
 * =============================================================================
 */

typedef __u32 ext4_group_t;
typedef __u32 ext4_grpblk_t;
typedef __u64 ext4_fsblk_t;

/* Allocation hint flags */
#define EXT4_MB_HINT_TRY_GOAL   (1 << 1)
#define EXT4_MB_HINT_GOAL_ONLY  (1 << 2)

/*
 * ext4_free_extent - Free extent description
 */
struct ext4_free_extent {
	ext4_grpblk_t fe_start;   /* Start in group */
	ext4_grpblk_t fe_len;     /* Length */
	ext4_group_t fe_group;    /* Group number */
	ext4_lblk_t fe_logical;   /* Logical block (debug) */
};

/*
 * ext4_buddy - Buddy allocator state
 */
struct ext4_buddy {
	struct super_block *bd_sb;
	ext4_group_t bd_group;
	struct ext4_group_info *bd_info;
	/* ... other fields ... */
};

/*
 * ext4_allocation_context - Allocation context
 */
struct ext4_allocation_context {
	struct super_block *ac_sb;
	unsigned int ac_flags;
	struct ext4_free_extent ac_g_ex;  /* Goal extent */
	/* ... other fields ... */
};

/*
 * =============================================================================
 * REFERENCED HELPER FUNCTIONS
 * =============================================================================
 */

/*
 * ext4_get_group_info - Get group info
 */
static struct ext4_group_info *ext4_get_group_info(struct super_block *sb,
						   ext4_group_t group);

/*
 * ext4_mb_load_buddy - Load buddy bitmap for group
 */
static int ext4_mb_load_buddy(struct super_block *sb, ext4_group_t group,
			      struct ext4_buddy *e4b);

/*
 * ext4_mb_unload_buddy - Unload buddy bitmap
 */
static void ext4_mb_unload_buddy(struct ext4_buddy *e4b);

/*
 * ext4_lock_group / ext4_unlock_group - Lock group for allocation
 */
static void ext4_lock_group(struct super_block *sb, ext4_group_t group);
static void ext4_unlock_group(struct super_block *sb, ext4_group_t group);

/*
 * mb_find_extent - Find free extent at position
 * @e4b: buddy info
 * @start: starting block
 * @max: maximum length needed
 * @ex: output extent
 *
 * Searches for free blocks starting at 'start'.
 * Returns length of found extent (may be less than max).
 */
static int mb_find_extent(struct ext4_buddy *e4b, int start, int max,
			  struct ext4_free_extent *ex);

/*
 * ext4_group_first_block_no - Get first block of group
 */
static ext4_fsblk_t ext4_group_first_block_no(struct super_block *sb,
					      ext4_group_t group);

/*
 * =============================================================================
 * MAIN FUNCTION
 * =============================================================================
 */

static noinline_for_stack
int ext4_mb_find_by_goal(struct ext4_allocation_context *ac,
				struct ext4_buddy *e4b)
{
	ext4_group_t group = ac->ac_g_ex.fe_group;  /* Goal group */
	int max;
	int err;
	struct ext4_sb_info *sbi = EXT4_SB(ac->ac_sb);
	struct ext4_group_info *grp = ext4_get_group_info(ac->ac_sb, group);
	struct ext4_free_extent ex;

	if (!grp)
		return -EFSCORRUPTED;

	/* Only try goal if hint flags are set */
	if (!(ac->ac_flags & (EXT4_MB_HINT_TRY_GOAL | EXT4_MB_HINT_GOAL_ONLY)))
		return 0;

	/* Skip if group has no free blocks */
	if (grp->bb_free == 0)
		return 0;

	/* Load buddy information for this group */
	err = ext4_mb_load_buddy(ac->ac_sb, group, e4b);
	if (err)
		return err;

	ext4_lock_group(ac->ac_sb, group);

	/* Check for bitmap corruption */
	if (unlikely(EXT4_MB_GRP_BBITMAP_CORRUPT(e4b->bd_info)))
		goto out;

	/*
	 * Try to find extent at the goal location.
	 * mb_find_extent searches for free blocks starting at ac_g_ex.fe_start.
	 * This is the core FFS optimization - try to allocate exactly where
	 * we want the data to be for locality.
	 */
	max = mb_find_extent(e4b, ac->ac_g_ex.fe_start,
			     ac->ac_g_ex.fe_len, &ex);
	ex.fe_logical = 0xDEADFA11; /* debug value */

	/*
	 * If we found enough space at goal and it's stripe-aligned,
	 * use this allocation. Stripe alignment helps RAID performance.
	 */
	if (max >= ac->ac_g_ex.fe_len &&
	    ac->ac_g_ex.fe_len == EXT4_NUM_B2C(sbi, sbi->s_stripe)) {
		ext4_fsblk_t start;
		/* Check stripe alignment and use if aligned */
		start = ext4_group_first_block_no(ac->ac_sb, e4b->bd_group) +
			ex.fe_start;
		/* ... stripe alignment check ... */
	}

out:
	ext4_unlock_group(ac->ac_sb, group);
	ext4_mb_unload_buddy(e4b);
	return err;
}
