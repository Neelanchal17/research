/*
 * Code: ext4 In-Memory Inode Structure
 * Source: linux/fs/ext4/ext4.h
 * Structure: ext4_inode_info
 * Lines: 1040-1129
 *
 * Description:
 * This structure represents an ext4 inode in memory. It extends the generic
 * VFS inode with ext4-specific fields like block pointers, block group info,
 * and extended attributes.
 *
 * Chapter 40 Concepts:
 * - Inode: Core metadata structure for each file
 * - Contains: file size, permissions, timestamps, block pointers
 * - i_data[15]: Direct and indirect block pointers (traditional)
 * - i_block_group: Locality info for block allocation
 */

/*
 * =============================================================================
 * REFERENCED DATA STRUCTURES AND TYPES
 * =============================================================================
 */

typedef __u32 __le32;                /* Little-endian 32-bit */
typedef __u64 __le64;                /* Little-endian 64-bit */
typedef unsigned long long loff_t;   /* File offset type */
typedef __u32 ext4_lblk_t;           /* Logical block number */
typedef __u64 ext4_fsblk_t;          /* Filesystem block number */
typedef __u32 ext4_group_t;          /* Block group number */

/*
 * rw_semaphore - Read-write semaphore
 *
 * Allows multiple readers or a single writer.
 */
struct rw_semaphore {
	/* ... implementation details ... */
};

/*
 * list_head - Doubly-linked list
 */
struct list_head {
	struct list_head *next, *prev;
};

/*
 * inode - VFS inode (ext4_inode_info embeds this)
 */
struct inode {
	unsigned long i_ino;       /* Inode number */
	loff_t i_size;             /* File size in bytes */
	unsigned int i_nlink;      /* Link count */
	/* ... many other fields ... */
};

/*
 * =============================================================================
 * BLOCK POINTER LAYOUT (Traditional Indirect)
 * =============================================================================
 *
 * i_data[0-11]:  12 direct block pointers
 *                Each points directly to a data block
 *                Covers up to 48KB (12 × 4KB blocks)
 *
 * i_data[12]:    Single indirect
 *                Points to a block of 1024 pointers (4KB block / 4 bytes)
 *                Covers additional 4MB
 *
 * i_data[13]:    Double indirect
 *                Points to a block of pointers to indirect blocks
 *                Covers additional 4GB
 *
 * i_data[14]:    Triple indirect
 *                Points to a block of pointers to double indirect blocks
 *                Covers additional 4TB
 */

/*
 * =============================================================================
 * MAIN STRUCTURE
 * =============================================================================
 */

/*
 * fourth extended file system inode data in memory
 */
struct ext4_inode_info {
	/*
	 * Block pointers - traditional indirect mapping.
	 * i_data[0-11]: 12 direct block pointers
	 * i_data[12]: Single indirect (points to block of pointers)
	 * i_data[13]: Double indirect
	 * i_data[14]: Triple indirect
	 * Modern ext4 uses extents instead for large files.
	 */
	__le32	i_data[15];	/* unconverted */
	__u32	i_dtime;	/* Deletion time */
	ext4_fsblk_t	i_file_acl;	/* Extended attributes block */

	/*
	 * i_block_group is the number of the block group which contains
	 * this file's inode.  Constant across the lifetime of the inode,
	 * it is used for making block allocation decisions - we try to
	 * place a file's data blocks near its inode block, and new inodes
	 * near to their parent directory's inode.
	 */
	ext4_group_t	i_block_group;
	ext4_lblk_t	i_dir_start_lookup;

	unsigned long	i_flags;	/* Inode flags (immutable, append, etc) */

	struct rw_semaphore xattr_sem;	/* Extended attributes lock */

	union {
		struct list_head i_orphan;	/* unlinked but open inodes */
		unsigned int i_orphan_idx;	/* Index in orphan file */
	};

	/*
	 * i_disksize keeps track of what the inode size is ON DISK, not
	 * in memory.  During truncate, i_size is set to the new size by
	 * the VFS prior to calling ext4_truncate(), but the filesystem won't
	 * set i_disksize to 0 until the truncate is actually under way.
	 *
	 * The intent is that i_disksize always represents the blocks which
	 * are used by this file.  This allows recovery to restart truncate
	 * on orphans if we crash during truncate.
	 */
	loff_t	i_disksize;

	/*
	 * i_data_sem is for serialising ext4_truncate() against
	 * ext4_getblock().  This prevents race conditions during
	 * file truncation and block allocation.
	 */
	struct rw_semaphore i_data_sem;
	/* ... additional fields omitted for brevity ... */
};
