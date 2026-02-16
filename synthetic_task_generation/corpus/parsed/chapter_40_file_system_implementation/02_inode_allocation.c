/*
 * Code: ext4 Inode Allocation
 * Source: linux/fs/ext4/ialloc.c
 * Function: __ext4_new_inode()
 * Lines: 925-999
 *
 * Description:
 * This function allocates a new inode from the inode bitmap. It implements
 * locality-aware allocation: directories use forward search for balanced
 * distribution, while files search forward from parent directory's block group.
 *
 * Chapter 40 Concepts:
 * - Inode bitmap: Tracks which inodes are free/allocated
 * - Block groups: Filesystem divided into groups for locality
 * - Allocation policy: Place inodes near related data
 * - Inode table: Fixed location within each block group
 */

/*
 * =============================================================================
 * REFERENCED DATA STRUCTURES
 * =============================================================================
 */

typedef unsigned short umode_t;
typedef unsigned int uid_t;
typedef __u32 ext4_group_t;

/*
 * handle_t - Journal transaction handle
 */
typedef struct handle_s handle_t;

/*
 * buffer_head - In-memory representation of a disk block
 */
struct buffer_head {
	char *b_data;                /* Block contents */
	unsigned long b_blocknr;     /* Block number */
	/* ... other fields ... */
};

/*
 * ext4_group_desc - Block group descriptor
 */
struct ext4_group_desc {
	__le32 bg_block_bitmap_lo;   /* Block bitmap location */
	__le32 bg_inode_bitmap_lo;   /* Inode bitmap location */
	__le32 bg_inode_table_lo;    /* Inode table location */
	__le16 bg_free_blocks_count_lo;
	__le16 bg_free_inodes_count_lo;
	/* ... other fields ... */
};

/*
 * ext4_sb_info - Superblock info (in memory)
 */
struct ext4_sb_info {
	ext4_group_t s_groups_count; /* Number of block groups */
	/* ... other fields ... */
};

/*
 * =============================================================================
 * REFERENCED HELPER FUNCTIONS
 * =============================================================================
 */

/*
 * EXT4_SB - Get ext4 superblock info from VFS superblock
 */
#define EXT4_SB(sb)  ((struct ext4_sb_info *)((sb)->s_fs_info))

/*
 * EXT4_I - Get ext4 inode info from VFS inode
 */
#define EXT4_I(inode)  ((struct ext4_inode_info *)container_of(inode, struct ext4_inode_info, vfs_inode))

/*
 * ext4_get_groups_count - Get number of block groups
 */
static inline ext4_group_t ext4_get_groups_count(struct super_block *sb);

/*
 * new_inode - Allocate VFS inode structure
 */
static struct inode *new_inode(struct super_block *sb);

/*
 * dquot_initialize - Initialize disk quotas for inode
 */
static int dquot_initialize(struct inode *inode);

/*
 * inode_init_owner - Initialize inode owner based on parent
 */
static void inode_init_owner(struct mnt_idmap *idmap, struct inode *inode,
			     const struct inode *dir, umode_t mode);

/*
 * =============================================================================
 * MAIN FUNCTION
 * =============================================================================
 */

/*
 * There are two policies for allocating an inode.  If the new inode is
 * a directory, then a forward search is made for a block group with both
 * free space and a low directory-to-inode ratio; if that fails, then of
 * the groups with above-average free space, that group with the fewest
 * directories already is chosen.
 *
 * For other inodes, search forward from the parent directory's block
 * group to find a free inode.
 */
struct inode *__ext4_new_inode(struct mnt_idmap *idmap,
			       handle_t *handle, struct inode *dir,
			       umode_t mode, const struct qstr *qstr,
			       __u32 goal, uid_t *owner, __u32 i_flags,
			       int handle_type, unsigned int line_no,
			       int nblocks)
{
	struct super_block *sb;
	struct buffer_head *inode_bitmap_bh = NULL;
	struct buffer_head *group_desc_bh;
	ext4_group_t ngroups, group = 0;
	unsigned long ino = 0;
	struct inode *inode;
	struct ext4_group_desc *gdp = NULL;
	struct ext4_inode_info *ei;
	struct ext4_sb_info *sbi;
	int ret2, err;
	struct inode *ret;
	ext4_group_t i;
	ext4_group_t flex_group;
	struct ext4_group_info *grp = NULL;
	bool encrypt = false;

	/* Cannot create files in a deleted directory */
	if (!dir || !dir->i_nlink)
		return ERR_PTR(-EPERM);

	sb = dir->i_sb;
	sbi = EXT4_SB(sb);

	/* Check for filesystem errors */
	ret2 = ext4_emergency_state(sb);
	if (unlikely(ret2))
		return ERR_PTR(ret2);

	ngroups = ext4_get_groups_count(sb);
	trace_ext4_request_inode(dir, mode);

	/* Allocate VFS inode structure */
	inode = new_inode(sb);
	if (!inode)
		return ERR_PTR(-ENOMEM);
	ei = EXT4_I(inode);

	/*
	 * Initialize owners and quota early so that we don't have to account
	 * for quota initialization worst case in standard inode creating
	 * transaction
	 */
	if (owner) {
		inode->i_mode = mode;
		i_uid_write(inode, owner[0]);
		i_gid_write(inode, owner[1]);
	} else if (test_opt(sb, GRPID)) {
		inode->i_mode = mode;
		inode_fsuid_set(inode, idmap);
		inode->i_gid = dir->i_gid;
	} else
		inode_init_owner(idmap, inode, dir, mode);

	/* Handle project quotas */
	if (ext4_has_feature_project(sb) &&
	    ext4_test_inode_flag(dir, EXT4_INODE_PROJINHERIT))
		ei->i_projid = EXT4_I(dir)->i_projid;
	else
		ei->i_projid = make_kprojid(&init_user_ns, EXT4_DEF_PROJID);

	/* Initialize disk quotas */
	err = dquot_initialize(inode);
	if (err)
		goto out;

	/* ... continues with inode bitmap search and allocation ... */
}
