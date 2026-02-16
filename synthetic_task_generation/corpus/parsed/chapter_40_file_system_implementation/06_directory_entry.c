/*
 * Code: ext4 Directory Entry Operations
 * Source: linux/fs/ext4/namei.c
 * Functions: ext4_insert_dentry(), add_dirent_to_buf()
 * Lines: 2068-2129
 *
 * Description:
 * These functions handle insertion of new directory entries. Each directory
 * is a file containing a list of (name, inode_number) pairs. Entries are
 * variable-length records to save space.
 *
 * Chapter 40 Concepts:
 * - Directory: Special file containing name-to-inode mappings
 * - Directory entry: (name, inode_number, type, length) tuple
 * - Linear search: Simple directories scan entries sequentially
 * - rec_len: Record length for variable-size entries
 */

/*
 * =============================================================================
 * REFERENCED DATA STRUCTURES
 * =============================================================================
 */

typedef struct handle_s handle_t;

/* File types for directory entries */
#define EXT4_FT_UNKNOWN   0
#define EXT4_FT_REG_FILE  1
#define EXT4_FT_DIR       2
#define EXT4_FT_CHRDEV    3
#define EXT4_FT_BLKDEV    4
#define EXT4_FT_FIFO      5
#define EXT4_FT_SOCK      6
#define EXT4_FT_SYMLINK   7

/*
 * ext4_dir_entry_2 - Directory entry structure (version 2)
 *
 * Variable-length record: header + name (up to 255 bytes)
 */
struct ext4_dir_entry_2 {
	__le32 inode;          /* Inode number (0 = deleted entry) */
	__le16 rec_len;        /* Record length (to next entry) */
	__u8   name_len;       /* Name length (1-255) */
	__u8   file_type;      /* File type (EXT4_FT_*) */
	char   name[];         /* Filename (not null-terminated) */
};

/*
 * ext4_filename - Filename information for operations
 */
struct ext4_filename {
	const char *name;       /* Filename */
	int len;                /* Length */
	struct dx_hash_info hinfo;  /* Hash info for htree dirs */
};

/*
 * dx_hash_info - Hash values for htree directories
 */
struct dx_hash_info {
	__u32 hash;             /* Primary hash */
	__u32 minor_hash;       /* Secondary hash */
};

/*
 * buffer_head - Cached disk block
 */
struct buffer_head {
	char *b_data;           /* Block contents */
	/* ... other fields ... */
};

/*
 * =============================================================================
 * REFERENCED HELPER FUNCTIONS
 * =============================================================================
 */

/*
 * ext4_dir_rec_len - Calculate record length for name
 * @name_len: length of name
 * @dir: directory inode
 *
 * Returns minimum record length needed for this name.
 * Entries are 4-byte aligned.
 */
static inline unsigned int ext4_dir_rec_len(__u8 name_len, struct inode *dir);

/*
 * ext4_rec_len_from_disk - Convert on-disk rec_len to memory
 */
static inline unsigned int ext4_rec_len_from_disk(__le16 rec_len, unsigned blocksize);

/*
 * ext4_rec_len_to_disk - Convert memory rec_len to on-disk
 */
static inline __le16 ext4_rec_len_to_disk(unsigned len, unsigned blocksize);

/*
 * ext4_set_de_type - Set file type in directory entry
 */
static void ext4_set_de_type(struct super_block *sb,
			     struct ext4_dir_entry_2 *de, umode_t mode);

/*
 * ext4_hash_in_dirent - Check if dir uses inline hash
 */
static inline bool ext4_hash_in_dirent(struct inode *dir);

/*
 * fname_len / fname_name - Get filename info
 */
static inline int fname_len(struct ext4_filename *fname);
static inline const char *fname_name(struct ext4_filename *fname);

/*
 * ext4_journal_get_write_access - Get journal write access
 */
static int ext4_journal_get_write_access(handle_t *handle, struct super_block *sb,
					 struct buffer_head *bh, int type);

/*
 * =============================================================================
 * MAIN FUNCTIONS
 * =============================================================================
 */

/*
 * ext4_insert_dentry - insert directory entry into existing slot
 *
 * Inserts a new directory entry (filename -> inode mapping).
 * The entry format includes: inode number, record length, name length,
 * file type, and the name itself.
 */
void ext4_insert_dentry(struct inode *dir,
			struct inode *inode,
			struct ext4_dir_entry_2 *de,
			int buf_size,
			struct ext4_filename *fname)
{
	int nlen, rlen;

	/*
	 * Calculate space requirements:
	 * nlen = actual bytes needed for existing entry's name
	 * rlen = total record length (may include slack space)
	 */
	nlen = ext4_dir_rec_len(de->name_len, dir);
	rlen = ext4_rec_len_from_disk(de->rec_len, buf_size);

	/*
	 * If this slot has an existing entry, split it:
	 * The existing entry keeps its actual length (nlen),
	 * and we create a new entry in the slack space.
	 */
	if (de->inode) {
		struct ext4_dir_entry_2 *de1 =
			(struct ext4_dir_entry_2 *)((char *)de + nlen);
		de1->rec_len = ext4_rec_len_to_disk(rlen - nlen, buf_size);
		de->rec_len = ext4_rec_len_to_disk(nlen, buf_size);
		de = de1;
	}

	/* Fill in the new directory entry */
	de->file_type = EXT4_FT_UNKNOWN;
	de->inode = cpu_to_le32(inode->i_ino);
	ext4_set_de_type(inode->i_sb, de, inode->i_mode);
	de->name_len = fname_len(fname);
	memcpy(de->name, fname_name(fname), fname_len(fname));

	/* For hash-tree directories, store hash values */
	if (ext4_hash_in_dirent(dir)) {
		struct dx_hash_info *hinfo = &fname->hinfo;
		EXT4_DIRENT_HASHES(de)->hash = cpu_to_le32(hinfo->hash);
		EXT4_DIRENT_HASHES(de)->minor_hash =
						cpu_to_le32(hinfo->minor_hash);
	}
}

/*
 * Add a new entry into a directory (leaf) block.  If de is non-NULL,
 * it points to a directory entry which is guaranteed to be large
 * enough for new directory entry.  If de is NULL, then
 * add_dirent_to_buf will attempt search the directory block for
 * space.  It will return -ENOSPC if no space is available, and -EIO
 * and -EEXIST if directory entry already exists.
 */
static int add_dirent_to_buf(handle_t *handle, struct ext4_filename *fname,
			     struct inode *dir,
			     struct inode *inode, struct ext4_dir_entry_2 *de,
			     struct buffer_head *bh)
{
	unsigned int blocksize = dir->i_sb->s_blocksize;
	int csum_size = 0;
	int err, err2;

	if (ext4_has_feature_metadata_csum(inode->i_sb))
		csum_size = sizeof(struct ext4_dir_entry_tail);

	/* Find space for new entry if not provided */
	if (!de) {
		err = ext4_find_dest_de(dir, bh, bh->b_data,
					blocksize - csum_size, fname, &de);
		if (err)
			return err;
	}

	/* Get write access through journal */
	BUFFER_TRACE(bh, "get_write_access");
	err = ext4_journal_get_write_access(handle, dir->i_sb, bh,
					    EXT4_JTR_NONE);
	if (err)
		return err;

	/* Insert the entry and mark buffer dirty */
	ext4_insert_dentry(dir, inode, de, blocksize, fname);
	/* ... continues with checksum and journal handling ... */
}
