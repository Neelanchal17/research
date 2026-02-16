/*
 * Code: F2FS Garbage Collection - Data Block Migration
 * Source: linux/fs/f2fs/gc.c
 * Function: move_data_block() (partial)
 * Lines: 1300-1400
 *
 * Description:
 * This function migrates a live data block from a victim segment to
 * a new location. This is the core GC operation that compacts live
 * data and frees segments for reuse.
 *
 * Chapter 43 (LFS) Concepts:
 * - Segment cleaning: Move live blocks, free victim segment
 * - Copy-on-GC: Read old block, write to new location
 * - Update inode map: Point to new block location
 * - Hot/cold separation: Write to appropriate segment type
 */

/*
 * =============================================================================
 * REFERENCED DATA STRUCTURES
 * =============================================================================
 */

typedef __u32 block_t;

/* GC types */
enum {
	FG_GC = 0,  /* Foreground GC: Synchronous, blocking */
	BG_GC = 1,  /* Background GC: Async, non-blocking */
};

/* GC modes */
enum {
	GC_NORMAL = 0,     /* Normal GC */
	GC_IDLE_CB,        /* Idle cost-benefit GC */
	GC_IDLE_GREEDY,    /* Idle greedy GC */
	GC_URGENT_LOW,     /* Urgent low priority */
	GC_URGENT_MID,     /* Urgent mid priority */
	GC_URGENT_HIGH,    /* Urgent high priority */
};

/* Data temperature for hot/cold separation */
enum {
	HOT = 0,
	WARM,
	COLD,
};

/* Data type */
enum {
	DATA = 0,
	NODE = 1,
	META = 2,
};

/*
 * f2fs_io_info - I/O operation information
 */
struct f2fs_io_info {
	struct f2fs_sb_info *sbi;      /* Superblock info */
	nid_t ino;                      /* Inode number */
	enum page_type type;            /* Page type (DATA/NODE/META) */
	enum temp_type temp;            /* Temperature (HOT/WARM/COLD) */
	enum req_op op;                 /* Operation (READ/WRITE) */
	blk_opf_t op_flags;             /* Operation flags */
	block_t new_blkaddr;            /* New block address */
	block_t old_blkaddr;            /* Old block address */
	struct folio *folio;            /* Page folio */
	struct page *encrypted_page;    /* Encrypted page */
	bool in_list;                   /* In submission list */
	/* ... other fields ... */
};

/*
 * dnode_of_data - Direct node for data lookup
 */
struct dnode_of_data {
	struct inode *inode;           /* File inode */
	struct page *inode_page;       /* Inode page */
	struct page *node_page;        /* Node page */
	nid_t nid;                     /* Node ID */
	unsigned int ofs_in_node;      /* Offset in node */
	block_t data_blkaddr;          /* Current data block address */
	/* ... other fields ... */
};

/*
 * f2fs_atgc_management - Age-threshold GC management
 */
struct atgc_management {
	bool atgc_enabled;             /* ATGC enabled flag */
	/* ... other fields ... */
};

/*
 * =============================================================================
 * REFERENCED HELPER FUNCTIONS
 * =============================================================================
 */

/*
 * F2FS_I_SB - Get superblock info from inode
 */
#define F2FS_I_SB(inode)  ((struct f2fs_sb_info *)(inode)->i_sb->s_fs_info)

/*
 * F2FS_I - Get f2fs inode info
 */
#define F2FS_I(inode)  (container_of(inode, struct f2fs_inode_info, vfs_inode))

/*
 * META_MAPPING - Get metadata address space
 */
#define META_MAPPING(sbi)  ((sbi)->meta_inode->i_mapping)

/*
 * f2fs_is_cow_file - Check if file uses copy-on-write
 */
static inline bool f2fs_is_cow_file(struct inode *inode);

/*
 * f2fs_lfs_mode - Check if LFS mode is enabled
 */
static inline bool f2fs_lfs_mode(struct f2fs_sb_info *sbi);

/*
 * f2fs_grab_cache_folio - Get a page from cache
 * @mapping: address space
 * @index: page index
 * @fgp: get page flags
 */
static struct folio *f2fs_grab_cache_folio(struct address_space *mapping,
					   pgoff_t index, bool fgp);

/*
 * check_valid_map - Check if block is valid in segment
 * @sbi: superblock info
 * @segno: segment number
 * @offset: block offset
 *
 * Returns true if the block is still valid (not garbage).
 */
static bool check_valid_map(struct f2fs_sb_info *sbi,
			    unsigned int segno, int offset);

/*
 * set_new_dnode - Initialize dnode structure
 */
static void set_new_dnode(struct dnode_of_data *dn, struct inode *inode,
			  struct page *ipage, struct page *npage, nid_t nid);

/*
 * f2fs_get_dnode_of_data - Get dnode for data block
 * @dn: dnode structure
 * @index: block index
 * @mode: lookup mode
 *
 * Traverses node tree to find direct node containing the block.
 */
static int f2fs_get_dnode_of_data(struct dnode_of_data *dn,
				  pgoff_t index, int mode);

/*
 * f2fs_folio_wait_writeback - Wait for folio writeback
 */
static void f2fs_folio_wait_writeback(struct folio *folio, int type,
				      bool ordered, bool locked);

/*
 * f2fs_wait_on_block_writeback - Wait for block writeback
 */
static void f2fs_wait_on_block_writeback(struct inode *inode, block_t blkaddr);

/*
 * f2fs_submit_page_bio - Submit single page bio
 */
static int f2fs_submit_page_bio(struct f2fs_io_info *fio);

/*
 * f2fs_put_dnode - Release dnode resources
 */
static void f2fs_put_dnode(struct dnode_of_data *dn);

/*
 * f2fs_down_write / f2fs_up_write - Read-write semaphore ops
 */
static void f2fs_down_write(struct rw_semaphore *sem);
static void f2fs_up_write(struct rw_semaphore *sem);

/*
 * =============================================================================
 * MAIN FUNCTION
 * =============================================================================
 */

static int move_data_block(struct inode *inode, block_t bidx,
				int gc_type, unsigned int segno, int off)
{
	struct address_space *mapping = f2fs_is_cow_file(inode) ?
				F2FS_I(inode)->atomic_inode->i_mapping : inode->i_mapping;
	struct f2fs_io_info fio = {
		.sbi = F2FS_I_SB(inode),
		.ino = inode->i_ino,
		.type = DATA,
		.temp = COLD,       /* GC'd data goes to cold segment */
		.op = REQ_OP_READ,
		.op_flags = 0,
		.encrypted_page = NULL,
		.in_list = 0,
	};
	struct dnode_of_data dn;
	struct node_info ni;
	struct folio *folio, *mfolio;
	block_t newaddr;
	int err = 0;
	bool lfs_mode = f2fs_lfs_mode(fio.sbi);

	/*
	 * Choose target segment type:
	 * - Background GC: Use ATGC (age-threshold GC) for better wear leveling
	 * - Foreground GC: Use cold data segment
	 */
	int type = fio.sbi->am.atgc_enabled && (gc_type == BG_GC) &&
				(fio.sbi->gc_mode != GC_URGENT_HIGH) ?
				CURSEG_ALL_DATA_ATGC : CURSEG_COLD_DATA;

	/* Get cache page for this block */
	folio = f2fs_grab_cache_folio(mapping, bidx, false);
	if (IS_ERR(folio))
		return PTR_ERR(folio);

	/* Verify the block is still valid in this segment */
	if (!check_valid_map(F2FS_I_SB(inode), segno, off)) {
		err = -ENOENT;
		goto out;
	}

	/* Look up current block address in node */
	set_new_dnode(&dn, inode, NULL, NULL, 0);
	err = f2fs_get_dnode_of_data(&dn, bidx, LOOKUP_NODE);
	if (err)
		goto out;

	/* Block may have been invalidated since we started */
	if (unlikely(dn.data_blkaddr == NULL_ADDR)) {
		folio_clear_uptodate(folio);
		err = -ENOENT;
		goto put_out;
	}

	/* Wait for any pending writeback */
	f2fs_folio_wait_writeback(folio, DATA, true, true);
	f2fs_wait_on_block_writeback(inode, dn.data_blkaddr);

	/* Read the source block */
	fio.folio = folio;
	fio.new_blkaddr = fio.old_blkaddr = dn.data_blkaddr;

	if (lfs_mode)
		f2fs_down_write(&fio.sbi->io_order_lock);

	/* Read source block into mfolio (meta mapping) */
	mfolio = f2fs_grab_cache_folio(META_MAPPING(fio.sbi),
					fio.old_blkaddr, false);
	if (IS_ERR(mfolio)) {
		err = PTR_ERR(mfolio);
		goto up_out;
	}

	/* Submit read I/O if page not already uptodate */
	if (!folio_test_uptodate(mfolio)) {
		err = f2fs_submit_page_bio(&fio);
		if (err)
			goto up_out;
	}

	/*
	 * After reading, we'll allocate a new block in the current segment
	 * and write the data there. The inode will be updated to point
	 * to the new location. This is the essence of LFS cleaning.
	 */

	/* ... write to new location and update inode ... */

put_out:
	f2fs_put_dnode(&dn);
out:
	f2fs_folio_put(folio, true);
	return err;

up_out:
	if (lfs_mode)
		f2fs_up_write(&fio.sbi->io_order_lock);
	goto put_out;
}
