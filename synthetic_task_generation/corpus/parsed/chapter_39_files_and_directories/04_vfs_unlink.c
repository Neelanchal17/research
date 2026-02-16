/*
 * Code: VFS unlink Implementation
 * Source: linux/fs/namei.c
 * Function: vfs_unlink()
 * Lines: 5343-5389
 *
 * Description:
 * This function implements file deletion (unlink) at the VFS layer.
 * Unlinking removes a directory entry but the file data persists
 * until all references (links, open file handles) are gone.
 *
 * Chapter 39 Concepts:
 * - unlink(): Remove a directory entry (hard link)
 * - Reference counting: File deleted when link count reaches 0
 * - Open files: File data persists while any process has it open
 * - Inode freeing: Happens when both nlink=0 and no open references
 */

/*
 * =============================================================================
 * REFERENCED DATA STRUCTURES
 * =============================================================================
 */

/*
 * inode - In-memory representation of a file
 */
struct inode {
	unsigned int i_nlink;              /* Link count - key for deletion */
	const struct inode_operations *i_op;
	spinlock_t i_lock;                 /* Protects inode fields */
	unsigned long i_state;             /* Inode state flags */
	/* ... other fields ... */
};

/*
 * dentry - Directory entry cache object
 */
struct dentry {
	struct inode *d_inode;  /* Associated inode */
	unsigned int d_flags;   /* Dentry flags */
	/* ... other fields ... */
};

#define DCACHE_NFSFS_RENAMED  0x00001000  /* NFS rename tracking */

/*
 * inode_operations - VFS inode operations
 */
struct inode_operations {
	int (*unlink)(struct inode *, struct dentry *);
	/* ... other ops ... */
};

/*
 * =============================================================================
 * REFERENCED HELPER FUNCTIONS
 * =============================================================================
 */

/*
 * may_delete - Check permission to delete file
 * @idmap: ID mapping
 * @dir: directory inode
 * @victim: dentry being deleted
 * @isdir: is this a directory?
 *
 * Checks write permission on directory, sticky bit, etc.
 */
static int may_delete(struct mnt_idmap *idmap, struct inode *dir,
		      struct dentry *victim, int isdir);

/*
 * inode_lock / inode_unlock - Lock/unlock inode
 * @inode: inode to lock
 *
 * Serializes operations on the inode.
 */
static void inode_lock(struct inode *inode);
static void inode_unlock(struct inode *inode);

/*
 * IS_SWAPFILE - Check if inode is a swap file
 * @inode: inode to check
 *
 * Swap files cannot be deleted while in use.
 */
#define IS_SWAPFILE(inode)  /* ... */

/*
 * is_local_mountpoint - Check if dentry is a mount point
 * @dentry: dentry to check
 *
 * Cannot unlink mount points.
 */
static bool is_local_mountpoint(struct dentry *dentry);

/*
 * security_inode_unlink - LSM hook for unlink
 */
static int security_inode_unlink(struct inode *dir, struct dentry *dentry);

/*
 * fsnotify_unlink - Notify watchers of unlink
 */
static void fsnotify_unlink(struct inode *dir, struct dentry *dentry);

/*
 * fsnotify_link_count - Notify watchers of link count change
 */
static void fsnotify_link_count(struct inode *inode);

/*
 * =============================================================================
 * MAIN FUNCTION
 * =============================================================================
 */

int vfs_unlink(struct mnt_idmap *idmap, struct inode *dir,
	       struct dentry *dentry, struct delegated_inode *delegated_inode)
{
	struct inode *target = dentry->d_inode;
	int error = may_delete(idmap, dir, dentry, 0);

	if (error)
		return error;

	/* Filesystem must support unlink */
	if (!dir->i_op->unlink)
		return -EPERM;

	/* Lock the inode being deleted */
	inode_lock(target);

	/* Cannot unlink swap files or mount points */
	if (IS_SWAPFILE(target))
		error = -EPERM;
	else if (is_local_mountpoint(dentry))
		error = -EBUSY;
	else {
		/* Security module check */
		error = security_inode_unlink(dir, dentry);
		if (!error) {
			/* Handle delegations (for NFS) */
			error = try_break_deleg(dir, delegated_inode);
			if (error)
				goto out;
			error = try_break_deleg(target, delegated_inode);
			if (error)
				goto out;

			/*
			 * Call filesystem-specific unlink.
			 * This decrements nlink and removes directory entry.
			 * Actual inode/data deletion happens when nlink=0
			 * and no processes have the file open.
			 */
			error = dir->i_op->unlink(dir, dentry);
			if (!error) {
				dont_mount(dentry);
				detach_mounts(dentry);
			}
		}
	}
out:
	inode_unlock(target);

	/* Notify filesystem watchers */
	if (!error && dentry->d_flags & DCACHE_NFSFS_RENAMED) {
		fsnotify_unlink(dir, dentry);
	} else if (!error) {
		fsnotify_link_count(target);
		d_delete_notify(dir, dentry);
	}

	return error;
}
EXPORT_SYMBOL(vfs_unlink);
