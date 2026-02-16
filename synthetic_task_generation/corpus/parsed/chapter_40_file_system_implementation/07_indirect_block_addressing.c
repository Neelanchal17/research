/*
 * Code: Multi-Level Indirect Block Addressing
 * Source: linux/fs/ext4/indirect.c
 * Functions: ext4_block_to_path(), ext4_get_branch()
 * Lines: 74-169
 *
 * Description:
 * This code implements the classic Unix indirect block addressing scheme.
 * It converts logical block numbers to physical block locations through
 * a multi-level indirection tree, supporting files up to terabytes in size.
 *
 * Chapter 40 (File System Implementation) Concepts:
 * - Direct blocks: First 12 blocks stored in inode
 * - Single indirect: One level of indirection (adds ~1000 blocks)
 * - Double indirect: Two levels (adds ~1M blocks)
 * - Triple indirect: Three levels (adds ~1B blocks)
 * - Block-to-path: Convert logical block to traversal path
 */

/*
 * =============================================================================
 * REFERENCED CONSTANTS AND MACROS
 * =============================================================================
 */

/* Number of direct block pointers in inode */
#define EXT4_NDIR_BLOCKS    12

/* Indices for indirect block pointers in inode's i_data array */
#define EXT4_IND_BLOCK      12   /* Single indirect block index */
#define EXT4_DIND_BLOCK     13   /* Double indirect block index */
#define EXT4_TIND_BLOCK     14   /* Triple indirect block index */

/*
 * EXT4_ADDR_PER_BLOCK - Number of block pointers per block
 * @sb: superblock
 *
 * For 4KB blocks with 4-byte pointers: 4096/4 = 1024 pointers
 * This determines how many blocks each indirect block can address.
 */
#define EXT4_ADDR_PER_BLOCK(sb)      (1 << EXT4_ADDR_PER_BLOCK_BITS(sb))
#define EXT4_ADDR_PER_BLOCK_BITS(sb) ((sb)->s_blocksize_bits - 2)

/*
 * EXT4_I - Get ext4-specific inode information
 * @inode: VFS inode
 *
 * Returns pointer to ext4_inode_info which contains:
 * - i_data[15]: block pointers (12 direct + 3 indirect)
 * - i_block_group: inode's block group
 * - extent tree root (for extent-based files)
 */
#define EXT4_I(inode)        container_of(inode, struct ext4_inode_info, vfs_inode)

/*
 * EXT4_SB - Get ext4-specific superblock information
 * @sb: VFS superblock
 *
 * Returns pointer to ext4_sb_info with filesystem metadata.
 */
#define EXT4_SB(sb)          ((struct ext4_sb_info *)(sb)->s_fs_info)

/*
 * =============================================================================
 * REFERENCED DATA STRUCTURES
 * =============================================================================
 */

/*
 * Indirect - Represents one step in the indirect block chain
 *
 * Used to track the path from inode to data block.
 * Each entry remembers:
 * - Where the block number came from (for atomic updates)
 * - The buffer_head containing the indirect block
 * - The actual block number (key)
 */
typedef struct {
	__le32 *p;           /* Pointer to block number in parent */
	__le32 key;          /* Block number value */
	struct buffer_head *bh;  /* Buffer containing this indirect block */
} Indirect;

/*
 * =============================================================================
 * REFERENCED HELPER FUNCTIONS
 * =============================================================================
 */

/*
 * add_chain - Add entry to indirect chain
 * @chain: chain entry to initialize
 * @bh: buffer_head (NULL for inode's i_data)
 * @p: pointer to block number
 *
 * Initializes chain entry with location and value of block pointer.
 */
static inline void add_chain(Indirect *chain, struct buffer_head *bh, __le32 *p)
{
	chain->p = p;
	chain->key = *p;
	chain->bh = bh;
}

/*
 * ext4_blocks_count - Get total blocks in filesystem
 * @es: ext4 superblock
 *
 * Returns total number of blocks for bounds checking.
 */
static inline ext4_fsblk_t ext4_blocks_count(struct ext4_super_block *es);

/*
 * sb_getblk - Get buffer_head for block
 * @sb: superblock
 * @blocknr: block number
 *
 * Returns buffer_head for the block, allocating if necessary.
 * Does NOT read block from disk - use sb_bread for that.
 */
static struct buffer_head *sb_getblk(struct super_block *sb,
				     sector_t blocknr);

/*
 * ll_rw_block - Submit block I/O
 * @op: operation (REQ_OP_READ, REQ_OP_WRITE)
 * @nr: number of buffer_heads
 * @bhs: array of buffer_heads
 *
 * Submits buffer_heads for I/O. Does not wait for completion.
 */
static void ll_rw_block(int op, int nr, struct buffer_head *bhs[]);

/*
 * wait_on_buffer - Wait for buffer I/O to complete
 * @bh: buffer_head to wait on
 *
 * Blocks until buffer I/O is complete.
 */
static void wait_on_buffer(struct buffer_head *bh);

/*
 * buffer_uptodate - Check if buffer contains valid data
 * @bh: buffer_head
 *
 * Returns true if buffer was successfully read from disk.
 */
static bool buffer_uptodate(struct buffer_head *bh);

/*
 * brelse - Release buffer_head
 * @bh: buffer_head to release
 *
 * Decrements reference count on buffer.
 */
static void brelse(struct buffer_head *bh);

/*
 * =============================================================================
 * MAIN INDIRECT BLOCK FUNCTIONS
 * =============================================================================
 */

/*
 * Block addressing constants (assuming 4KB blocks, 4-byte pointers):
 * - Direct blocks: 12 blocks = 48KB
 * - Single indirect: 1024 blocks = 4MB
 * - Double indirect: 1024^2 = 1M blocks = 4GB
 * - Triple indirect: 1024^3 = 1G blocks = 4TB
 *
 * Total addressable: ~4TB per file with traditional indirect blocks.
 */

/**
 * ext4_block_to_path - compute the path through indirect blocks
 * @inode: inode containing the file
 * @i_block: logical block number to look up
 * @offsets: output array of offsets at each level
 * @boundary: output - blocks until end of current indirect block
 *
 * CORE ALGORITHM:
 * Converts a logical block number to a sequence of offsets that describe
 * the path from inode to the block pointer.
 *
 * KEY INSIGHT: The function modifies i_block as it goes, subtracting
 * the range covered by each level. This elegant approach handles all
 * levels uniformly.
 *
 * Returns: depth of indirection (1-4), or 0 on error
 */
static int ext4_block_to_path(struct inode *inode,
			      ext4_lblk_t i_block,
			      ext4_lblk_t offsets[4], int *boundary)
{
	int ptrs = EXT4_ADDR_PER_BLOCK(inode->i_sb);      /* 1024 for 4KB blocks */
	int ptrs_bits = EXT4_ADDR_PER_BLOCK_BITS(inode->i_sb);  /* 10 bits */
	const long direct_blocks = EXT4_NDIR_BLOCKS,     /* 12 */
		indirect_blocks = ptrs,                   /* 1024 */
		double_blocks = (1 << (ptrs_bits * 2));   /* 1048576 */
	int n = 0;
	int final = 0;

	/*
	 * LEVEL 0: DIRECT BLOCKS
	 * Blocks 0-11 are stored directly in the inode.
	 * No indirection needed - fastest access.
	 */
	if (i_block < direct_blocks) {
		offsets[n++] = i_block;
		final = direct_blocks;
	}
	/*
	 * LEVEL 1: SINGLE INDIRECT
	 * Blocks 12 to 12+1023 go through one indirect block.
	 * Path: inode -> indirect block -> data block
	 */
	else if ((i_block -= direct_blocks) < indirect_blocks) {
		offsets[n++] = EXT4_IND_BLOCK;   /* Slot 12 in inode */
		offsets[n++] = i_block;          /* Offset within indirect block */
		final = ptrs;
	}
	/*
	 * LEVEL 2: DOUBLE INDIRECT
	 * Two-level tree: inode -> ind -> ind -> data
	 *
	 * BIT MANIPULATION INSIGHT:
	 * We use bit shifting to extract indices at each level:
	 * - High bits (>> ptrs_bits): index in first indirect
	 * - Low bits (& ptrs-1): index in second indirect
	 */
	else if ((i_block -= indirect_blocks) < double_blocks) {
		offsets[n++] = EXT4_DIND_BLOCK;        /* Slot 13 in inode */
		offsets[n++] = i_block >> ptrs_bits;    /* First indirect offset */
		offsets[n++] = i_block & (ptrs - 1);    /* Second indirect offset */
		final = ptrs;
	}
	/*
	 * LEVEL 3: TRIPLE INDIRECT
	 * Three-level tree for largest files.
	 * Similar bit extraction for three levels.
	 */
	else if (((i_block -= double_blocks) >> (ptrs_bits * 2)) < ptrs) {
		offsets[n++] = EXT4_TIND_BLOCK;                   /* Slot 14 */
		offsets[n++] = i_block >> (ptrs_bits * 2);        /* Level 1 offset */
		offsets[n++] = (i_block >> ptrs_bits) & (ptrs - 1); /* Level 2 */
		offsets[n++] = i_block & (ptrs - 1);              /* Level 3 */
		final = ptrs;
	} else {
		/* Block number too large - file system corruption or bug */
		ext4_warning(inode->i_sb, "block %lu > max in inode %lu",
			     i_block + direct_blocks +
			     indirect_blocks + double_blocks, inode->i_ino);
	}

	/*
	 * BOUNDARY CALCULATION:
	 * How many more blocks can be read sequentially before
	 * needing to read a different indirect block?
	 * Useful for read-ahead optimization.
	 */
	if (boundary)
		*boundary = final - 1 - (i_block & (ptrs - 1));

	return n;  /* Depth of indirection */
}

/**
 * ext4_get_branch - read the chain of indirect blocks leading to data
 * @inode: inode in question
 * @depth: depth of the chain (1-4)
 * @offsets: offsets computed by ext4_block_to_path
 * @chain: place to store the result (block numbers and buffer_heads)
 * @err: error return
 *
 * Traverses the indirect block tree, reading each level.
 * Returns NULL on success (full chain read), or pointer to
 * incomplete entry (hole or allocation needed).
 *
 * KEY INSIGHT: The chain array stores both the block numbers AND
 * where they came from, allowing atomic updates during allocation.
 */
static Indirect *ext4_get_branch(struct inode *inode, int depth,
				 ext4_lblk_t  *offsets,
				 Indirect chain[4], int *err)
{
	struct super_block *sb = inode->i_sb;
	Indirect *p = chain;
	struct buffer_head *bh;
	unsigned int key;
	int ret = -EIO;

	*err = 0;

	/*
	 * FIRST ENTRY: Always from inode's i_data array.
	 * No buffer_head needed since inode is already in memory.
	 */
	add_chain(chain, NULL, EXT4_I(inode)->i_data + *offsets);
	if (!p->key)
		goto no_block;  /* Hole - block not allocated */

	/*
	 * TRAVERSE INDIRECT BLOCKS:
	 * Read each level, following pointers until we reach data block.
	 */
	while (--depth) {
		key = le32_to_cpu(p->key);

		/*
		 * CORRUPTION CHECK:
		 * Block number must be within filesystem bounds.
		 */
		if (key > ext4_blocks_count(EXT4_SB(sb)->s_es)) {
			ret = -EFSCORRUPTED;
			goto failure;
		}

		/*
		 * READ INDIRECT BLOCK:
		 * sb_getblk allocates buffer_head if not in cache.
		 * May need to read from disk if not cached.
		 */
		bh = sb_getblk(sb, key);
		if (unlikely(!bh)) {
			ret = -ENOMEM;
			goto failure;
		}

		/*
		 * CHECK CACHE / READ FROM DISK:
		 * If buffer not up-to-date, need disk I/O.
		 */
		if (!buffer_uptodate(bh)) {
			if (ext4_buffer_uptodate(bh))
				set_buffer_uptodate(bh);
			else {
				/* Synchronous read of indirect block */
				ll_rw_block(REQ_OP_READ, 1, &bh);
				wait_on_buffer(bh);
				if (!buffer_uptodate(bh)) {
					brelse(bh);
					ret = -EIO;
					goto failure;
				}
			}
		}

		/*
		 * ADD TO CHAIN:
		 * Store both the buffer_head (for later updates) and
		 * the pointer to the next level's block number.
		 */
		add_chain(++p, bh, (__le32 *)bh->b_data + *++offsets);
		if (!p->key)
			goto no_block;  /* Hole at this level */
	}

	return NULL;  /* Success - found the data block */

failure:
	*err = ret;
no_block:
	return p;  /* Return incomplete chain for allocation */
}

/*
 * PERFORMANCE CONSIDERATIONS:
 *
 * Direct blocks (0-11): 1 memory access (inode already cached)
 * Single indirect: 2 accesses (inode + 1 indirect block)
 * Double indirect: 3 accesses (inode + 2 indirect blocks)
 * Triple indirect: 4 accesses (inode + 3 indirect blocks)
 *
 * For a 1GB file with 4KB blocks:
 * - First 48KB: direct blocks
 * - Next 4MB: single indirect
 * - Next 4GB: double indirect (handles all of our 1GB file)
 *
 * FRAGMENTATION ISSUE:
 * Random writes can scatter indirect blocks across disk,
 * making metadata reads expensive. This is why ext4 prefers
 * extent-based allocation for new files.
 */

