/*
 * Code: ext4 Buddy Bitmap Generation
 * Source: linux/fs/ext4/mballoc.c
 * Function: ext4_mb_generate_buddy()
 * Lines: 1280-1323
 *
 * Description:
 * This function generates the buddy bitmap from the block bitmap.
 * The buddy system organizes free blocks into power-of-2 sized chunks
 * for efficient allocation. This is similar to FFS's block clustering.
 *
 * Chapter 41 (FFS) Concepts:
 * - Block clustering: Group blocks for efficient allocation
 * - Fragment tracking: Count free fragments for locality decisions
 * - Free block organization: Buddy system for O(1) allocation
 * - First free block: Track for sequential allocation
 */

/*
 * =============================================================================
 * REFERENCED DATA STRUCTURES
 * =============================================================================
 */

typedef __u32 ext4_group_t;
typedef __u32 ext4_grpblk_t;

/* Group state flags */
#define EXT4_GROUP_INFO_NEED_INIT_BIT  0
#define EXT4_GROUP_INFO_BBITMAP_CORRUPT  1

/*
 * ext4_group_info - Per-group allocation tracking
 */
struct ext4_group_info {
	ext4_grpblk_t bb_free;           /* Free blocks */
	ext4_grpblk_t bb_fragments;      /* Number of fragments */
	ext4_grpblk_t bb_first_free;     /* First free block */
	unsigned short bb_largest_free_order;
	unsigned long bb_state;          /* State flags */
	unsigned short bb_counters[];    /* Per-order free counts */
	ext4_group_t bb_group;           /* Group number */
};

/*
 * ext4_sb_info - Superblock info
 */
struct ext4_sb_info {
	atomic_t s_mb_buddies_generated;
	atomic64_t s_mb_generation_time;
	/* ... other fields ... */
};

/*
 * =============================================================================
 * REFERENCED HELPER FUNCTIONS
 * =============================================================================
 */

/*
 * EXT4_CLUSTERS_PER_GROUP - Clusters per group
 */
#define EXT4_CLUSTERS_PER_GROUP(sb)  /* ... */

/*
 * mb_find_next_zero_bit - Find next zero bit in bitmap
 */
static ext4_grpblk_t mb_find_next_zero_bit(void *bitmap,
					   ext4_grpblk_t max,
					   ext4_grpblk_t start);

/*
 * mb_find_next_bit - Find next set bit in bitmap
 */
static ext4_grpblk_t mb_find_next_bit(void *bitmap,
				      ext4_grpblk_t max,
				      ext4_grpblk_t start);

/*
 * ext4_mb_mark_free_simple - Mark extent in buddy bitmap
 */
static void ext4_mb_mark_free_simple(struct super_block *sb, void *buddy,
				     ext4_grpblk_t first, ext4_grpblk_t len,
				     struct ext4_group_info *grp);

/*
 * mb_set_largest_free_order - Update largest free order
 */
static void mb_set_largest_free_order(struct super_block *sb,
				      struct ext4_group_info *grp);

/*
 * mb_update_avg_fragment_size - Update average fragment size
 */
static void mb_update_avg_fragment_size(struct super_block *sb,
					struct ext4_group_info *grp);

/*
 * =============================================================================
 * MAIN FUNCTION
 * =============================================================================
 */

static void ext4_mb_generate_buddy(struct super_block *sb, void *buddy,
				   void *bitmap, ext4_group_t group,
				   struct ext4_group_info *grp)
{
	struct ext4_sb_info *sbi = EXT4_SB(sb);
	ext4_grpblk_t max = EXT4_CLUSTERS_PER_GROUP(sb);
	ext4_grpblk_t i = 0;
	ext4_grpblk_t first;
	ext4_grpblk_t len;
	unsigned free = 0;
	unsigned fragments = 0;
	unsigned long long period = get_cycles();

	/*
	 * Initialize buddy from bitmap which is aggregation
	 * of on-disk bitmap and preallocations.
	 *
	 * Scan the bitmap to find all free extents and build
	 * the buddy information.
	 */
	i = mb_find_next_zero_bit(bitmap, max, 0);
	grp->bb_first_free = i;  /* Track first free for sequential alloc */

	while (i < max) {
		fragments++;  /* Count separate free regions */
		first = i;
		i = mb_find_next_bit(bitmap, max, i);
		len = i - first;
		free += len;

		/*
		 * Mark free extent in buddy bitmap.
		 * Extents > 1 block are marked in higher-order buddies.
		 * Single blocks are counted separately.
		 */
		if (len > 1)
			ext4_mb_mark_free_simple(sb, buddy, first, len, grp);
		else
			grp->bb_counters[0]++;

		if (i < max)
			i = mb_find_next_zero_bit(bitmap, max, i);
	}
	grp->bb_fragments = fragments;

	/* Verify free count matches group descriptor */
	if (free != grp->bb_free) {
		ext4_grp_locked_error(sb, group, 0, 0,
				      "block bitmap and bg descriptor "
				      "inconsistent: %u vs %u free clusters",
				      free, grp->bb_free);
		grp->bb_free = free;
		ext4_mark_group_bitmap_corrupted(sb, group,
					EXT4_GROUP_INFO_BBITMAP_CORRUPT);
	}

	/* Set the largest free order for quick allocation decisions */
	mb_set_largest_free_order(sb, grp);
	mb_update_avg_fragment_size(sb, grp);

	clear_bit(EXT4_GROUP_INFO_NEED_INIT_BIT, &(grp->bb_state));

	/* Track generation time for statistics */
	period = get_cycles() - period;
	atomic_inc(&sbi->s_mb_buddies_generated);
	atomic64_add(period, &sbi->s_mb_generation_time);
}
