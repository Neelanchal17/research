/*
 * Code: ext4 Block Group Descriptor Access
 * Source: linux/fs/ext4/balloc.c
 * Function: ext4_get_group_desc()
 * Lines: 258-308
 *
 * Description:
 * This function loads a block group descriptor from disk. Group descriptors
 * contain metadata about each block group: bitmap locations, free counts, etc.
 * They are loaded into memory when the filesystem is mounted.
 *
 * Chapter 40 Concepts:
 * - Block groups: Filesystem divided into fixed-size groups
 * - Group descriptor: Metadata about one block group
 * - Bitmap block: Location of block/inode allocation bitmaps
 * - Free block/inode counts: For efficient allocation
 */

/*
 * =============================================================================
 * REFERENCED DATA STRUCTURES
 * =============================================================================
 */

typedef __u32 ext4_group_t;

/*
 * ext4_group_desc - On-disk group descriptor structure
 *
 * Stored in blocks immediately after the superblock.
 * Contains pointers to bitmaps and inode table.
 */
struct ext4_group_desc {
	__le32 bg_block_bitmap_lo;   /* Block bitmap block */
	__le32 bg_inode_bitmap_lo;   /* Inode bitmap block */
	__le32 bg_inode_table_lo;    /* Inode table block */
	__le16 bg_free_blocks_count_lo;  /* Free blocks count */
	__le16 bg_free_inodes_count_lo;  /* Free inodes count */
	__le16 bg_used_dirs_count_lo;    /* Directory count */
	__le16 bg_flags;             /* Group flags */
	/* 64-bit extensions for large filesystems */
	__le32 bg_block_bitmap_hi;
	__le32 bg_inode_bitmap_hi;
	__le32 bg_inode_table_hi;
	__le16 bg_free_blocks_count_hi;
	__le16 bg_free_inodes_count_hi;
	/* ... more fields ... */
};

/*
 * buffer_head - Cached disk block
 */
struct buffer_head {
	char *b_data;          /* Block data */
	/* ... other fields ... */
};

/*
 * ext4_sb_info - In-memory superblock info
 */
struct ext4_sb_info {
	struct buffer_head **s_group_desc;  /* Array of group desc buffers */
	/* ... other fields ... */
};

/*
 * =============================================================================
 * REFERENCED HELPER FUNCTIONS AND MACROS
 * =============================================================================
 */

/*
 * EXT4_DESC_PER_BLOCK - Group descriptors per block
 */
#define EXT4_DESC_PER_BLOCK(sb)  /* ... */
#define EXT4_DESC_PER_BLOCK_BITS(sb)  /* log2 of above */

/*
 * EXT4_DESC_SIZE - Size of one group descriptor
 */
#define EXT4_DESC_SIZE(sb)  /* 32 or 64 bytes */

/*
 * ext4_get_groups_count - Total number of block groups
 */
static inline ext4_group_t ext4_get_groups_count(struct super_block *sb);

/*
 * EXT4_SB - Get ext4 superblock info
 */
#define EXT4_SB(sb)  ((struct ext4_sb_info *)((sb)->s_fs_info))

/*
 * ext4_error - Report filesystem error
 */
static void ext4_error(struct super_block *sb, const char *fmt, ...);

/*
 * =============================================================================
 * MAIN FUNCTION
 * =============================================================================
 */

/*
 * The file system contains group descriptors which are located after the
 * super block.  Each descriptor contains the number of the bitmap block and
 * the free blocks count in the block.  The descriptors are loaded in memory
 * when a file system is mounted (see ext4_fill_super).
 */

/**
 * ext4_get_group_desc() -- load group descriptor from disk
 * @sb:			super block
 * @block_group:	given block group
 * @bh:			pointer to the buffer head to store the block
 *			group descriptor
 */
struct ext4_group_desc * ext4_get_group_desc(struct super_block *sb,
					     ext4_group_t block_group,
					     struct buffer_head **bh)
{
	unsigned int group_desc;
	unsigned int offset;
	ext4_group_t ngroups = ext4_get_groups_count(sb);
	struct ext4_group_desc *desc;
	struct ext4_sb_info *sbi = EXT4_SB(sb);
	struct buffer_head *bh_p;

	/* Validate block group number */
	if (block_group >= ngroups) {
		ext4_error(sb, "block_group >= groups_count - block_group = %u,"
			   " groups_count = %u", block_group, ngroups);
		return NULL;
	}

	/*
	 * Group descriptors are stored in blocks after the superblock.
	 * Calculate which descriptor block contains this group's descriptor.
	 */
	group_desc = block_group >> EXT4_DESC_PER_BLOCK_BITS(sb);
	offset = block_group & (EXT4_DESC_PER_BLOCK(sb) - 1);

	/* Get the buffer containing the group descriptor */
	bh_p = sbi_array_rcu_deref(sbi, s_group_desc, group_desc);
	if (!bh_p) {
		ext4_error(sb, "Group descriptor not loaded - "
			   "block_group = %u, group_desc = %u, desc = %u",
			   block_group, group_desc, offset);
		return NULL;
	}

	/*
	 * Calculate pointer to the specific group descriptor within the block.
	 * Each group descriptor has a fixed size (EXT4_DESC_SIZE).
	 */
	desc = (struct ext4_group_desc *)(
		(__u8 *)bh_p->b_data +
		offset * EXT4_DESC_SIZE(sb));

	if (bh)
		*bh = bh_p;
	return desc;
}
