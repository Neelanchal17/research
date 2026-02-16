/*
 * Code: ext4 Block Group Selection (FFS-style Locality)
 * Source: linux/fs/ext4/mballoc.c
 * Function: ext4_mb_good_group()
 * Lines: 2692-2748
 *
 * Description:
 * This function determines if a block group is suitable for allocation.
 * It implements FFS-style locality by considering free space, fragment
 * sizes, and flex group organization to keep related data together.
 *
 * Chapter 41 (FFS) Concepts:
 * - Cylinder groups (Block groups in ext4): Keep related data together
 * - Locality heuristics: Place file data near its inode
 * - Free space checking: Avoid fragmented groups
 * - Large file optimization: Use different groups for big files
 */

/*
 * =============================================================================
 * REFERENCED DATA STRUCTURES AND CONSTANTS
 * =============================================================================
 */

typedef __u32 ext4_group_t;
typedef __u32 ext4_grpblk_t;

/* Allocation hint flags */
#define EXT4_MB_HINT_DATA  (1 << 0)  /* This is data, not metadata */

/* Flex group size threshold for special allocation */
#define EXT4_FLEX_SIZE_DIR_ALLOC_SCHEME  4

/* Allocation criteria - progressively relaxed */
enum criteria {
	CR_POWER2_ALIGNED,   /* Power-of-2 aligned allocation */
	CR_GOAL_LEN_FAST,    /* Goal length, fast path */
	CR_BEST_AVAIL_LEN,   /* Best available length */
	CR_GOAL_LEN_SLOW,    /* Goal length, thorough search */
	CR_ANY_FREE,         /* Any free space */
	EXT4_MB_NUM_CRS      /* Number of criteria */
};

/*
 * ext4_group_info - Per-group allocation info
 */
struct ext4_group_info {
	ext4_grpblk_t bb_free;           /* Free blocks in group */
	ext4_grpblk_t bb_fragments;      /* Number of free fragments */
	ext4_grpblk_t bb_first_free;     /* First free block */
	unsigned short bb_largest_free_order;  /* Largest free chunk order */
	/* ... other fields ... */
};

/*
 * ext4_free_extent - Description of a free extent
 */
struct ext4_free_extent {
	ext4_grpblk_t fe_start;  /* Start block in group */
	ext4_grpblk_t fe_len;    /* Length of extent */
	ext4_group_t fe_group;   /* Group number */
};

/*
 * ext4_allocation_context - Allocation request context
 */
struct ext4_allocation_context {
	struct super_block *ac_sb;
	ext4_grpblk_t ac_2order;     /* Power-of-2 order requested */
	unsigned int ac_flags;        /* Hint flags */
	struct ext4_free_extent ac_g_ex;  /* Goal extent */
	/* ... other fields ... */
};

/*
 * =============================================================================
 * REFERENCED HELPER FUNCTIONS
 * =============================================================================
 */

/*
 * ext4_flex_bg_size - Get flex group size
 * @sbi: superblock info
 *
 * Flex groups combine multiple block groups for improved locality.
 */
static inline int ext4_flex_bg_size(struct ext4_sb_info *sbi);

/*
 * ext4_get_group_info - Get group info structure
 * @sb: superblock
 * @group: group number
 */
static struct ext4_group_info *ext4_get_group_info(struct super_block *sb,
						   ext4_group_t group);

/*
 * EXT4_MB_GRP_BBITMAP_CORRUPT - Check if group bitmap is corrupt
 */
#define EXT4_MB_GRP_BBITMAP_CORRUPT(grp)  /* ... */

/*
 * MB_NUM_ORDERS - Number of buddy orders
 */
#define MB_NUM_ORDERS(sb)  /* ... */

/*
 * =============================================================================
 * MAIN FUNCTION
 * =============================================================================
 */

/*
 * This is a good opportunity to scan group for possible
 * optimization. Check if the group can satisfy the request.
 */
static bool ext4_mb_good_group(struct ext4_allocation_context *ac,
				ext4_group_t group, enum criteria cr)
{
	ext4_grpblk_t free, fragments;
	int flex_size = ext4_flex_bg_size(EXT4_SB(ac->ac_sb));
	struct ext4_group_info *grp = ext4_get_group_info(ac->ac_sb, group);

	BUG_ON(cr < CR_POWER2_ALIGNED || cr >= EXT4_MB_NUM_CRS);

	if (unlikely(!grp || EXT4_MB_GRP_BBITMAP_CORRUPT(grp)))
		return false;

	free = grp->bb_free;
	if (free == 0)
		return false;

	fragments = grp->bb_fragments;
	if (fragments == 0)
		return false;

	switch (cr) {
	case CR_POWER2_ALIGNED:
		BUG_ON(ac->ac_2order == 0);

		/*
		 * FFS-style heuristic: Avoid using the first block group
		 * of a flex group for data files. This reserves space for
		 * metadata (inodes, directories) near the start of each
		 * flex group, similar to how FFS reserves space in cylinder
		 * groups.
		 */
		if ((ac->ac_flags & EXT4_MB_HINT_DATA) &&
		    (flex_size >= EXT4_FLEX_SIZE_DIR_ALLOC_SCHEME) &&
		    ((group % flex_size) == 0))
			return false;

		if (free < ac->ac_g_ex.fe_len)
			return false;

		if (ac->ac_2order >= MB_NUM_ORDERS(ac->ac_sb))
			return true;

		/* Check if largest free extent is big enough */
		if (grp->bb_largest_free_order < ac->ac_2order)
			return false;

		return true;

	case CR_GOAL_LEN_FAST:
	case CR_BEST_AVAIL_LEN:
		/* Average fragment size check - avoid fragmented groups */
		if ((free / fragments) >= ac->ac_g_ex.fe_len)
			return true;
		break;

	case CR_GOAL_LEN_SLOW:
		/* Just need enough total free space */
		if (free >= ac->ac_g_ex.fe_len)
			return true;
		break;

	case CR_ANY_FREE:
		/* Any group with free space will do */
		return true;

	default:
		BUG();
	}

	return false;
}
