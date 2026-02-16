/*
 * Code: ext4 Block Mapping (Logical to Physical)
 * Source: linux/fs/ext4/inode.c
 * Functions: ext4_map_query_blocks(), ext4_map_create_blocks()
 * Lines: 540-610
 *
 * Description:
 * These functions map logical block numbers (within a file) to physical
 * block numbers (on disk). ext4 supports two methods: traditional indirect
 * blocks and modern extent trees.
 *
 * Chapter 40 Concepts:
 * - Logical block: Block number within a file (0, 1, 2, ...)
 * - Physical block: Actual location on disk
 * - Indirect blocks: Tree of pointers for block mapping
 * - Extents: Contiguous ranges for efficient large files
 */

/*
 * =============================================================================
 * REFERENCED DATA STRUCTURES
 * =============================================================================
 */

typedef __u32 ext4_lblk_t;     /* Logical block number */
typedef __u64 ext4_fsblk_t;    /* Physical block number */
typedef struct handle_s handle_t;

/* Map flags */
#define EXT4_MAP_UNWRITTEN  (1 << 0)  /* Unwritten extent */
#define EXT4_MAP_DELAYED    (1 << 1)  /* Delayed allocation */
#define EXT4_MAP_FLAGS      0xFF      /* All map flags */

/* Query flags */
#define EXT4_EX_QUERY_FILTER  0xFF

/* Extent status */
#define EXTENT_STATUS_WRITTEN   1
#define EXTENT_STATUS_UNWRITTEN 2

/* Inode flags */
#define EXT4_INODE_EXTENTS  (1 << 19)  /* Uses extent tree */

/*
 * ext4_map_blocks - Block mapping request/result
 */
struct ext4_map_blocks {
	ext4_fsblk_t m_pblk;    /* Physical block (result) */
	ext4_lblk_t m_lblk;     /* Logical block (input) */
	unsigned int m_len;     /* Number of blocks */
	unsigned int m_flags;   /* Mapping flags */
	unsigned int m_seq;     /* Sequence number */
};

/*
 * extent_status - Cached extent info
 */
struct extent_status {
	ext4_lblk_t es_lblk;    /* Logical block start */
	unsigned int es_len;    /* Length */
	ext4_fsblk_t es_pblk;   /* Physical block */
	unsigned int es_status; /* Status flags */
};

/*
 * =============================================================================
 * REFERENCED HELPER FUNCTIONS
 * =============================================================================
 */

/*
 * ext4_test_inode_flag - Test inode flag
 * @inode: inode
 * @flag: flag to test
 */
static inline bool ext4_test_inode_flag(struct inode *inode, int flag);

/*
 * ext4_ext_map_blocks - Map using extent tree (modern)
 *
 * Extents are efficient for large files - one extent can
 * map many contiguous blocks with a single entry.
 */
static int ext4_ext_map_blocks(handle_t *handle, struct inode *inode,
			       struct ext4_map_blocks *map, int flags);

/*
 * ext4_ind_map_blocks - Map using indirect blocks (legacy)
 *
 * Uses traditional Unix multilevel indirect blocks.
 * Less efficient but more compatible.
 */
static int ext4_ind_map_blocks(handle_t *handle, struct inode *inode,
			       struct ext4_map_blocks *map, int flags);

/*
 * ext4_es_insert_extent - Cache extent in status tree
 */
static void ext4_es_insert_extent(struct inode *inode, ext4_lblk_t lblk,
				  unsigned int len, ext4_fsblk_t pblk,
				  unsigned int status, bool prealloc);

/*
 * =============================================================================
 * MAIN FUNCTIONS
 * =============================================================================
 */

static int ext4_map_query_blocks(handle_t *handle, struct inode *inode,
				 struct ext4_map_blocks *map, int flags)
{
	unsigned int status;
	int retval;
	unsigned int orig_mlen = map->m_len;

	flags &= EXT4_EX_QUERY_FILTER;

	/*
	 * Dispatch to appropriate mapping function based on inode type.
	 * - ext4_ext_map_blocks: Uses extent tree (modern, efficient)
	 * - ext4_ind_map_blocks: Uses indirect blocks (legacy compat)
	 */
	if (ext4_test_inode_flag(inode, EXT4_INODE_EXTENTS))
		retval = ext4_ext_map_blocks(handle, inode, map, flags);
	else
		retval = ext4_ind_map_blocks(handle, inode, map, flags);
	if (retval < 0)
		return retval;

	/* A hole? (sparse file - no physical block allocated) */
	if (retval == 0)
		goto out;

	if (unlikely(retval != map->m_len)) {
		ext4_warning(inode->i_sb,
			     "ES len assertion failed for inode "
			     "%lu: retval %d != map->m_len %d",
			     inode->i_ino, retval, map->m_len);
		WARN_ON(1);
	}

	/*
	 * Cache the mapping in extent status tree for faster future lookups.
	 * This avoids re-reading extent tree from disk.
	 */
	status = map->m_flags & EXT4_MAP_UNWRITTEN ?
			EXTENT_STATUS_UNWRITTEN : EXTENT_STATUS_WRITTEN;
	ext4_es_insert_extent(inode, map->m_lblk, map->m_len,
			      map->m_pblk, status, false);
out:
	map->m_seq = READ_ONCE(EXT4_I(inode)->i_es_seq);
	return retval;
}

/*
 * ext4_map_create_blocks - allocate new blocks if needed
 *
 * When writing to a file, if no physical block exists for the
 * logical offset, this function allocates new blocks.
 */
static int ext4_map_create_blocks(handle_t *handle, struct inode *inode,
				  struct ext4_map_blocks *map, int flags)
{
	struct extent_status es;
	unsigned int status;
	int err, retval = 0;

	/*
	 * We pass in the magic EXT4_GET_BLOCKS_DELALLOC_RESERVE
	 * indicates that the blocks and quotas has already been
	 * checked when the data was copied into the page cache.
	 */
	if (map->m_flags & EXT4_MAP_DELAYED)
		flags |= EXT4_GET_BLOCKS_DELALLOC_RESERVE;

	/* Clear flags - they will be set again after allocation */
	map->m_flags &= ~EXT4_MAP_FLAGS;

	/* ... continues with block allocation ... */
}
