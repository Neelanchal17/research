/*
 * Code: F2FS Garbage Collection - Block Liveness Check
 * Source: linux/fs/f2fs/gc.c
 * Function: is_alive()
 * Lines: 1140-1200
 *
 * Description:
 * This function determines if a data block is still "alive" (valid).
 * In LFS, blocks become invalid when updated (new copy written elsewhere).
 * GC must identify dead blocks to reclaim their space.
 *
 * Chapter 43 (LFS) Concepts:
 * - Block liveness: Is this block still referenced?
 * - Version numbers: Detect stale block references
 * - Inode map: Find current block locations
 * - Garbage collection: Reclaim space from dead blocks
 */

/*
 * =============================================================================
 * REFERENCED DATA STRUCTURES
 * =============================================================================
 */

typedef __u32 nid_t;     /* Node ID type */
typedef __u32 block_t;   /* Block address type */

/* Special block addresses */
#define NULL_ADDR       0x0UL
#define NEW_ADDR        0x1UL

/*
 * f2fs_summary - Summary entry for a data block
 * Stored in segment summary area, used for GC
 */
struct f2fs_summary {
	__le32 nid;           /* Parent node ID */
	union {
		__u8 reserved;
		__u8 version;      /* Version for liveness check */
	};
	__le16 ofs_in_node;   /* Offset within node page */
} __packed;

/*
 * node_info - Node information from NAT
 */
struct node_info {
	nid_t nid;            /* Node ID */
	nid_t ino;            /* Inode number */
	block_t blk_addr;     /* Current block address */
	unsigned char version;/* Version number */
	unsigned char flag;   /* Flags */
};

/*
 * f2fs_inode - On-disk inode structure
 */
struct f2fs_inode {
	__le16 i_mode;        /* File mode */
	__u8 i_advise;        /* File hints */
	__u8 i_inline;        /* Inline flags */
	__le32 i_uid;         /* User ID */
	__le32 i_gid;         /* Group ID */
	__le32 i_links;       /* Hard links */
	__le64 i_size;        /* File size */
	__le64 i_blocks;      /* Block count */
	/* ... block addresses follow ... */
};

/* Address counts */
#define DEF_ADDRS_PER_INODE  923  /* Addresses in inode */
#define DEF_ADDRS_PER_BLOCK  1018 /* Addresses in node block */

/* SBI flags */
#define SBI_NEED_FSCK  0x01  /* Filesystem needs fsck */

/*
 * =============================================================================
 * REFERENCED HELPER FUNCTIONS
 * =============================================================================
 */

/*
 * le32_to_cpu / le16_to_cpu - Convert little-endian to CPU
 */
static inline __u32 le32_to_cpu(__le32 val);
static inline __u16 le16_to_cpu(__le16 val);

/*
 * f2fs_get_node_folio - Read a node page
 * @sbi: superblock info
 * @nid: node ID
 * @type: node type
 *
 * Reads the node page from disk or cache.
 */
static struct folio *f2fs_get_node_folio(struct f2fs_sb_info *sbi,
					 nid_t nid, int type);

/*
 * f2fs_get_node_info - Get node info from NAT
 * @sbi: superblock info
 * @nid: node ID
 * @ni: output node info
 * @checkpoint: from checkpoint
 *
 * Looks up the Node Address Table for block location.
 */
static int f2fs_get_node_info(struct f2fs_sb_info *sbi, nid_t nid,
			      struct node_info *ni, bool checkpoint);

/*
 * f2fs_check_nid_range - Validate NID is in valid range
 */
static bool f2fs_check_nid_range(struct f2fs_sb_info *sbi, nid_t nid);

/*
 * IS_INODE - Check if node folio is an inode
 */
static inline bool IS_INODE(struct folio *folio);

/*
 * F2FS_INODE - Get f2fs_inode from folio
 */
#define F2FS_INODE(folio)  /* Get inode from node folio */

/*
 * offset_in_addr - Get address offset in inode
 */
static inline int offset_in_addr(struct f2fs_inode *inode);

/*
 * ofs_of_node - Get offset of node in tree
 */
static unsigned int ofs_of_node(struct folio *node_folio);

/*
 * data_blkaddr - Get block address from node
 * @inode: inode (can be NULL)
 * @node_folio: node page
 * @offset: offset in node
 *
 * Returns the current block address stored in the node.
 * Core function for liveness checking.
 */
static block_t data_blkaddr(struct inode *inode, struct folio *node_folio,
			    unsigned int offset);

/*
 * f2fs_folio_put - Release folio reference
 */
static void f2fs_folio_put(struct folio *folio, bool unlock);

/*
 * set_sbi_flag - Set superblock flag
 */
static void set_sbi_flag(struct f2fs_sb_info *sbi, unsigned int flag);

/*
 * f2fs_warn - Print warning message
 */
#define f2fs_warn(sbi, fmt, ...)  pr_warn("F2FS: " fmt, ##__VA_ARGS__)

/*
 * =============================================================================
 * MAIN FUNCTION
 * =============================================================================
 */

/*
 * Check if a block is still alive (valid and referenced).
 * Returns true if the block should be preserved during GC.
 */
static bool is_alive(struct f2fs_sb_info *sbi, struct f2fs_summary *sum,
		struct node_info *dni, block_t blkaddr, unsigned int *nofs)
{
	struct folio *node_folio;
	nid_t nid;
	unsigned int ofs_in_node, max_addrs, base;
	block_t source_blkaddr;

	/* Extract node ID and offset from the summary entry */
	nid = le32_to_cpu(sum->nid);
	ofs_in_node = le16_to_cpu(sum->ofs_in_node);

	/* Read the node page that should reference this data block */
	node_folio = f2fs_get_node_folio(sbi, nid, NODE_TYPE_REGULAR);
	if (IS_ERR(node_folio))
		return false;

	/* Get current node information */
	if (f2fs_get_node_info(sbi, nid, dni, false)) {
		f2fs_folio_put(node_folio, true);
		return false;
	}

	/*
	 * Check version consistency.
	 * If versions don't match, the block reference is stale.
	 * This is how LFS detects that a block has been superseded.
	 */
	if (sum->version != dni->version) {
		f2fs_warn(sbi, "%s: valid data with mismatched node version.",
			  __func__);
		set_sbi_flag(sbi, SBI_NEED_FSCK);
	}

	/* Validate inode number */
	if (f2fs_check_nid_range(sbi, dni->ino)) {
		f2fs_folio_put(node_folio, true);
		return false;
	}

	/* Determine address layout based on node type */
	if (IS_INODE(node_folio)) {
		base = offset_in_addr(F2FS_INODE(node_folio));
		max_addrs = DEF_ADDRS_PER_INODE;
	} else {
		base = 0;
		max_addrs = DEF_ADDRS_PER_BLOCK;
	}

	/* Bounds check */
	if (base + ofs_in_node >= max_addrs) {
		f2fs_err(sbi, "Inconsistent blkaddr offset");
		f2fs_folio_put(node_folio, true);
		return false;
	}

	*nofs = ofs_of_node(node_folio);

	/*
	 * Get the CURRENT block address from the inode/node.
	 * If it doesn't match blkaddr, this block is dead (superseded).
	 */
	source_blkaddr = data_blkaddr(NULL, node_folio, ofs_in_node);
	f2fs_folio_put(node_folio, true);

	/*
	 * Core LFS liveness check:
	 * If the current address doesn't match, this block is dead.
	 * The file was updated and a new block was written elsewhere.
	 */
	if (source_blkaddr != blkaddr) {
		/* Block is dead - can be garbage collected */
		return false;
	}

	/* Block is alive - must be preserved */
	return true;
}
