/*
 * Code: VFS Hard Link Implementation
 * Source: linux/fs/namei.c
 * Function: vfs_link()
 * Lines: 5596-5659
 *
 * Description:
 * This function implements hard link creation at the VFS layer.
 * A hard link creates a new directory entry pointing to an existing
 * inode, incrementing the inode's link count.
 *
 * Chapter 39 Concepts:
 * - Hard links: Multiple directory entries pointing to same inode
 * - Link count (nlink): Number of hard links to a file
 * - Same filesystem: Hard links cannot cross filesystem boundaries
 * - Inode sharing: All hard links share same inode number and data
 */

/*
 * =============================================================================
 * REFERENCED DATA STRUCTURES AND CONSTANTS
 * =============================================================================
 */

/* Inode state flags */
#define I_LINKABLE  (1 << 10)  /* Inode can be linked to */

/* File type check macros */
#define S_ISDIR(mode)  (((mode) & S_IFMT) == S_IFDIR)

/*
 * inode - In-memory representation of a file
 */
struct inode {
	unsigned int i_nlink;              /* Link count */
	struct super_block *i_sb;          /* Superblock (filesystem) */
	const struct inode_operations *i_op;
	spinlock_t i_lock;
	unsigned long i_state;
	umode_t i_mode;                    /* File type and permissions */
	/* ... other fields ... */
};

/*
 * dentry - Directory entry
 */
struct dentry {
	struct inode *d_inode;
	/* ... other fields ... */
};

/*
 * super_block - Filesystem superblock
 */
struct super_block {
	unsigned int s_max_links;  /* Maximum link count (0 = unlimited) */
	/* ... other fields ... */
};

/*
 * =============================================================================
 * REFERENCED HELPER FUNCTIONS
 * =============================================================================
 */

/*
 * may_create - Check permission to create in directory
 */
static int may_create(struct mnt_idmap *idmap, struct inode *dir,
		      struct dentry *dentry);

/*
 * IS_APPEND - Check if inode is append-only
 * @inode: inode to check
 *
 * Append-only files cannot have new links created.
 */
#define IS_APPEND(inode)  /* ... */

/*
 * IS_IMMUTABLE - Check if inode is immutable
 * @inode: inode to check
 *
 * Immutable files cannot be modified in any way.
 */
#define IS_IMMUTABLE(inode)  /* ... */

/*
 * HAS_UNMAPPED_ID - Check for unmapped user/group ID
 */
#define HAS_UNMAPPED_ID(idmap, inode)  /* ... */

/*
 * security_inode_link - LSM hook for link
 */
static int security_inode_link(struct dentry *old, struct inode *dir,
			       struct dentry *new);

/*
 * inode_lock / inode_unlock - Lock inode
 */
static void inode_lock(struct inode *inode);
static void inode_unlock(struct inode *inode);

/*
 * inode_state_read_once - Read inode state atomically
 */
static unsigned long inode_state_read_once(struct inode *inode);

/*
 * inode_state_clear - Clear inode state bit
 */
static void inode_state_clear(struct inode *inode, unsigned long flag);

/*
 * fsnotify_link - Notify watchers of new link
 */
static void fsnotify_link(struct inode *dir, struct inode *inode,
			  struct dentry *dentry);

/*
 * =============================================================================
 * MAIN FUNCTION
 * =============================================================================
 */

int vfs_link(struct dentry *old_dentry, struct mnt_idmap *idmap,
	     struct inode *dir, struct dentry *new_dentry,
	     struct delegated_inode *delegated_inode)
{
	struct inode *inode = old_dentry->d_inode;
	unsigned max_links = dir->i_sb->s_max_links;
	int error;

	if (!inode)
		return -ENOENT;

	/* Check permission to create in target directory */
	error = may_create(idmap, dir, new_dentry);
	if (error)
		return error;

	/*
	 * Hard links cannot cross filesystem boundaries.
	 * Both source and destination must be on same filesystem.
	 * This is because inode numbers are only unique within a filesystem.
	 */
	if (dir->i_sb != inode->i_sb)
		return -EXDEV;

	/* Cannot link to append-only or immutable files */
	if (IS_APPEND(inode) || IS_IMMUTABLE(inode))
		return -EPERM;

	/* ID mapping check */
	if (HAS_UNMAPPED_ID(idmap, inode))
		return -EPERM;

	/* Filesystem must support link */
	if (!dir->i_op->link)
		return -EPERM;

	/* Cannot create hard links to directories (prevents cycles) */
	if (S_ISDIR(inode->i_mode))
		return -EPERM;

	/* Security module check */
	error = security_inode_link(old_dentry, dir, new_dentry);
	if (error)
		return error;

	inode_lock(inode);

	/* Cannot link to already-unlinked file */
	if (inode->i_nlink == 0 && !(inode_state_read_once(inode) & I_LINKABLE))
		error = -ENOENT;
	/* Check max link count */
	else if (max_links && inode->i_nlink >= max_links)
		error = -EMLINK;
	else {
		/* Handle delegations and create the link */
		error = try_break_deleg(dir, delegated_inode);
		if (!error)
			error = try_break_deleg(inode, delegated_inode);
		if (!error)
			/*
			 * Call filesystem-specific link.
			 * This increments nlink and creates new directory entry.
			 */
			error = dir->i_op->link(old_dentry, dir, new_dentry);
	}

	if (!error && (inode_state_read_once(inode) & I_LINKABLE)) {
		spin_lock(&inode->i_lock);
		inode_state_clear(inode, I_LINKABLE);
		spin_unlock(&inode->i_lock);
	}
	inode_unlock(inode);

	/* Notify filesystem watchers */
	if (!error)
		fsnotify_link(dir, inode, new_dentry);
	return error;
}
EXPORT_SYMBOL(vfs_link);
