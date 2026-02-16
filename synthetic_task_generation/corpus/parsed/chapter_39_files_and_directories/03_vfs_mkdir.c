/*
 * Code: VFS mkdir Implementation
 * Source: linux/fs/namei.c
 * Function: vfs_mkdir(), do_mkdirat()
 * Lines: 5101-5192
 *
 * Description:
 * This function implements directory creation at the VFS layer.
 * It validates permissions, checks for errors, and calls the
 * filesystem-specific mkdir operation.
 *
 * Chapter 39 Concepts:
 * - Directory creation: Creates new directory entry and inode
 * - Permissions: Mode bits (rwx) for new directory
 * - Parent directory: New directory is created within parent
 * - Link count: Parent's link count incremented (for ".." entry)
 */

/*
 * =============================================================================
 * REFERENCED DATA STRUCTURES AND CONSTANTS
 * =============================================================================
 */

typedef unsigned short umode_t;

/* Mode bits for permissions */
#define S_IRWXU  0700  /* Owner: rwx */
#define S_IRWXG  0070  /* Group: rwx */
#define S_IRWXO  0007  /* Other: rwx */
#define S_IRWXUGO (S_IRWXU | S_IRWXG | S_IRWXO)
#define S_ISVTX  01000 /* Sticky bit */

/*
 * inode_operations - VFS inode operations table
 */
struct inode_operations {
	struct dentry *(*mkdir)(struct mnt_idmap *, struct inode *,
				struct dentry *, umode_t);
	int (*unlink)(struct inode *, struct dentry *);
	int (*link)(struct dentry *, struct inode *, struct dentry *);
	/* ... other operations ... */
};

/*
 * inode - In-memory representation of a file
 */
struct inode {
	umode_t i_mode;                    /* File type and permissions */
	unsigned int i_nlink;              /* Link count */
	struct super_block *i_sb;          /* Superblock pointer */
	const struct inode_operations *i_op;  /* Inode operations */
	/* ... other fields ... */
};

/*
 * dentry - Directory entry cache object
 *
 * Links names to inodes. Part of the dcache.
 */
struct dentry {
	struct inode *d_inode;  /* Associated inode (NULL if negative) */
	struct dentry *d_parent;/* Parent directory */
	/* ... other fields ... */
};

/*
 * super_block - Filesystem superblock
 */
struct super_block {
	unsigned int s_max_links;  /* Maximum link count */
	/* ... other fields ... */
};

/*
 * =============================================================================
 * REFERENCED HELPER FUNCTIONS
 * =============================================================================
 */

/*
 * may_create - Check permission to create in directory
 * @idmap: ID mapping
 * @dir: directory inode
 * @dentry: dentry for new entry
 */
static int may_create(struct mnt_idmap *idmap, struct inode *dir,
		      struct dentry *dentry);

/*
 * vfs_prepare_mode - Prepare mode bits for new file
 * @idmap: ID mapping
 * @dir: parent directory
 * @mode: requested mode
 * @mask: bits that can be set
 * @type: additional type bits
 */
static umode_t vfs_prepare_mode(struct mnt_idmap *idmap, struct inode *dir,
				umode_t mode, umode_t mask, umode_t type);

/*
 * security_inode_mkdir - LSM hook for mkdir
 */
static int security_inode_mkdir(struct inode *dir, struct dentry *dentry,
				umode_t mode);

/*
 * try_break_deleg - Break any delegations on inode
 */
static int try_break_deleg(struct inode *inode,
			   struct delegated_inode **delegated);

/*
 * fsnotify_mkdir - Notify watchers of directory creation
 */
static void fsnotify_mkdir(struct inode *dir, struct dentry *dentry);

/*
 * =============================================================================
 * MAIN FUNCTION
 * =============================================================================
 */

struct dentry *vfs_mkdir(struct mnt_idmap *idmap, struct inode *dir,
			 struct dentry *dentry, umode_t mode,
			 struct delegated_inode *delegated_inode)
{
	int error;
	unsigned max_links = dir->i_sb->s_max_links;
	struct dentry *de;

	/* Check if we're allowed to create in this directory */
	error = may_create(idmap, dir, dentry);
	if (error)
		goto err;

	/* Filesystem must support mkdir */
	error = -EPERM;
	if (!dir->i_op->mkdir)
		goto err;

	/* Apply umask and prepare mode bits */
	mode = vfs_prepare_mode(idmap, dir, mode, S_IRWXUGO | S_ISVTX, 0);

	/* Security module check */
	error = security_inode_mkdir(dir, dentry, mode);
	if (error)
		goto err;

	/* Check max link count (prevents overflow) */
	error = -EMLINK;
	if (max_links && dir->i_nlink >= max_links)
		goto err;

	/* Handle delegation (for NFS) */
	error = try_break_deleg(dir, delegated_inode);
	if (error)
		goto err;

	/*
	 * Call filesystem-specific mkdir.
	 * This creates the actual directory inode and links it.
	 * dir->i_op->mkdir is set by each filesystem (ext4, xfs, etc.)
	 */
	de = dir->i_op->mkdir(idmap, dir, dentry, mode);
	error = PTR_ERR(de);
	if (IS_ERR(de))
		goto err;
	if (de) {
		dput(dentry);
		dentry = de;
	}

	/* Notify filesystem watchers of new directory */
	fsnotify_mkdir(dir, dentry);
	return dentry;

err:
	end_creating(dentry);
	return ERR_PTR(error);
}
EXPORT_SYMBOL(vfs_mkdir);

/* System call wrapper */
SYSCALL_DEFINE2(mkdir, const char __user *, pathname, umode_t, mode)
{
	return do_mkdirat(AT_FDCWD, getname(pathname), mode);
}
