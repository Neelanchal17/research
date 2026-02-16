/*
 * Code: Path Lookup - RCU Fast Path vs Locked Slow Path
 * Source: linux/fs/namei.c
 * Functions: lookup_fast(), __lookup_slow(), lookup_slow()
 * Lines: 1767-1878
 *
 * Description:
 * This code implements the two-phase path lookup strategy in Linux VFS.
 * The fast path uses RCU for lock-free lookup, falling back to locked
 * lookup only when necessary. This is critical for pathname resolution
 * performance.
 *
 * Chapter 39 (Files and Directories) Concepts:
 * - Dentry cache: In-memory cache of directory entries
 * - RCU (Read-Copy-Update): Lock-free read access pattern
 * - Path resolution: Converting pathname to inode
 * - Revalidation: Checking cached entries are still valid
 * - Sequence locks: Detecting concurrent modifications
 */

/*
 * =============================================================================
 * REFERENCED DATA STRUCTURES
 * =============================================================================
 */

/* Lookup flags controlling path resolution behavior */
#define LOOKUP_RCU      0x0080  /* Use RCU (lock-free) mode */
#define LOOKUP_FOLLOW   0x0001  /* Follow symbolic links */
#define LOOKUP_DIRECTORY 0x0002 /* Must be a directory */

/*
 * nameidata - Path lookup state passed through resolution
 *
 * This structure tracks the current state during pathname resolution.
 * It accumulates information as we traverse each component of the path.
 */
struct nameidata {
	struct path path;       /* Current path (vfsmount + dentry) */
	struct qstr last;       /* Last component name being looked up */
	struct inode *inode;    /* Current inode */
	unsigned int flags;     /* Lookup flags (LOOKUP_RCU, etc.) */
	unsigned int seq;       /* Sequence number for RCU validation */
	unsigned int next_seq;  /* Next sequence number */
};

/*
 * =============================================================================
 * REFERENCED HELPER FUNCTIONS
 * =============================================================================
 */

/*
 * __d_lookup_rcu - RCU-protected hash table lookup
 * @parent: parent dentry
 * @name: name to search for
 * @seqp: output sequence number for validation
 *
 * Performs lock-free lookup in the dentry hash table.
 * Returns dentry if found, NULL otherwise.
 * The caller must validate with read_seqcount_retry().
 */
static struct dentry *__d_lookup_rcu(const struct dentry *parent,
				     const struct qstr *name,
				     unsigned *seqp);

/*
 * __d_lookup - Locked hash table lookup
 * @parent: parent dentry
 * @name: name to search for
 *
 * Traditional locked lookup when RCU mode can't be used.
 * Takes dentry reference before returning.
 */
static struct dentry *__d_lookup(const struct dentry *parent,
				 const struct qstr *name);

/*
 * try_to_unlazy - Transition from RCU to locked mode
 * @nd: nameidata state
 *
 * Called when RCU lookup fails and we need real locks.
 * Takes references and drops RCU read lock.
 * Returns false if the transition failed (must restart).
 */
static bool try_to_unlazy(struct nameidata *nd);

/*
 * try_to_unlazy_next - Transition to locked with pending dentry
 * @nd: nameidata state
 * @dentry: dentry we're transitioning with
 *
 * Like try_to_unlazy but also validates and takes reference on dentry.
 */
static bool try_to_unlazy_next(struct nameidata *nd, struct dentry *dentry);

/*
 * d_revalidate - Check if cached dentry is still valid
 * @dir: directory inode
 * @name: component name
 * @dentry: cached dentry to validate
 * @flags: lookup flags
 *
 * For network filesystems (NFS, CIFS), cached entries may become stale.
 * This calls the filesystem's d_revalidate() to check.
 * Returns: >0 valid, 0 invalid (need to redo), <0 error
 */
static int d_revalidate(struct inode *dir, const struct qstr *name,
			struct dentry *dentry, unsigned int flags);

/*
 * d_invalidate - Invalidate a dentry
 * @dentry: dentry to invalidate
 *
 * Marks dentry as invalid and removes from cache.
 * Called when revalidation indicates entry is stale.
 */
static void d_invalidate(struct dentry *dentry);

/*
 * dput - Release dentry reference
 * @dentry: dentry to release
 *
 * Decrements reference count. When it reaches zero,
 * dentry may be freed or placed on LRU for later reuse.
 */
static void dput(struct dentry *dentry);

/*
 * d_alloc_parallel - Allocate dentry with parallel lookup support
 * @parent: parent directory dentry
 * @name: name for new dentry
 * @wq: wait queue for coordination
 *
 * Either returns existing dentry, or allocates new one.
 * Coordinates parallel lookups so only one thread does actual lookup.
 */
static struct dentry *d_alloc_parallel(struct dentry *parent,
				       const struct qstr *name,
				       wait_queue_head_t *wq);

/*
 * d_in_lookup - Check if dentry is being looked up
 * @dentry: dentry to check
 *
 * Returns true if another thread is currently looking up this dentry.
 */
static bool d_in_lookup(struct dentry *dentry);

/*
 * d_lookup_done - Signal lookup completion
 * @dentry: dentry that was looked up
 *
 * Wakes up other threads waiting for this lookup to complete.
 */
static void d_lookup_done(struct dentry *dentry);

/*
 * inode_lock_shared / inode_unlock_shared - Directory locking
 * @inode: directory inode
 *
 * Shared (read) lock on directory allows parallel lookups.
 * Exclusive lock required for modifications (create, unlink).
 */
static void inode_lock_shared(struct inode *inode);
static void inode_unlock_shared(struct inode *inode);

/*
 * IS_DEADDIR - Check if directory has been deleted
 * @inode: directory inode
 *
 * Returns true if directory was unlinked while we hold reference.
 */
#define IS_DEADDIR(inode) /* test inode->i_flags & S_DEAD */

/*
 * =============================================================================
 * MAIN PATH LOOKUP FUNCTIONS
 * =============================================================================
 */

/**
 * lookup_fast - do fast lockless (but racy) lookup of a dentry
 * @nd: current nameidata
 *
 * RCU MODE (LOOKUP_RCU flag set):
 * - No locks held, uses sequence counters to detect races
 * - Can fail with -ECHILD if race detected, caller retries with locks
 * - Much faster for cached entries under concurrent access
 *
 * LOCKED MODE:
 * - Holds dentry locks, guaranteed consistent view
 * - Slower but always succeeds (or returns real error)
 *
 * Trade-off: RCU is speculative - we do work that might need to be
 * redone if a concurrent modification invalidates our lookup.
 */
static struct dentry *lookup_fast(struct nameidata *nd)
{
	struct dentry *dentry, *parent = nd->path.dentry;
	int status = 1;

	/*
	 * KEY INSIGHT: We don't take rename_lock here.
	 * If a rename races with our lookup, we might get a false negative.
	 * But that's OK - we'll fall back to the slow path which will
	 * find the correct result. This is the essence of RCU:
	 * prefer speed over guaranteed success.
	 */
	if (nd->flags & LOOKUP_RCU) {
		/*
		 * RCU LOOKUP:
		 * __d_lookup_rcu does a hash table lookup without locks.
		 * It returns a dentry and a sequence count for validation.
		 */
		dentry = __d_lookup_rcu(parent, &nd->last, &nd->next_seq);
		if (unlikely(!dentry)) {
			/*
			 * Not in cache - must drop RCU and do real lookup.
			 * try_to_unlazy() transitions us from RCU to locked mode.
			 */
			if (!try_to_unlazy(nd))
				return ERR_PTR(-ECHILD);
			return NULL;
		}

		/*
		 * SEQUENCE COUNTER VALIDATION:
		 * The parent's d_seq protects against renames.
		 * If it changed since we started, our lookup may be stale.
		 *
		 * Key insight: This is how we detect races without locks.
		 * The sequence counter is incremented on any modification.
		 */
		if (read_seqcount_retry(&parent->d_seq, nd->seq))
			return ERR_PTR(-ECHILD);

		/*
		 * DENTRY REVALIDATION:
		 * For network filesystems, cached dentries may become stale.
		 * d_revalidate() checks with the filesystem if entry is valid.
		 */
		status = d_revalidate(nd->inode, &nd->last, dentry, nd->flags);
		if (likely(status > 0))
			return dentry;

		/*
		 * Revalidation failed in RCU mode - need to retry with locks.
		 */
		if (!try_to_unlazy_next(nd, dentry))
			return ERR_PTR(-ECHILD);
		if (status == -ECHILD)
			/* Filesystem asked us to redo in non-RCU mode */
			status = d_revalidate(nd->inode, &nd->last,
					      dentry, nd->flags);
	} else {
		/*
		 * LOCKED LOOKUP:
		 * Holds parent inode's i_rwsem, guaranteed consistent.
		 */
		dentry = __d_lookup(parent, &nd->last);
		if (unlikely(!dentry))
			return NULL;
		status = d_revalidate(nd->inode, &nd->last, dentry, nd->flags);
	}

	/*
	 * Handle revalidation failure.
	 * status <= 0 means entry is stale or error occurred.
	 */
	if (unlikely(status <= 0)) {
		if (!status)
			d_invalidate(dentry);  /* Remove stale entry from cache */
		dput(dentry);
		return ERR_PTR(status);
	}
	return dentry;
}

/*
 * __lookup_slow - Slow path lookup with proper locking
 * @name: component name to look up
 * @dir: parent directory dentry
 * @flags: lookup flags
 *
 * Called when fast lookup fails (cache miss or RCU race).
 * This path actually queries the filesystem and populates the cache.
 *
 * KEY INSIGHT: This function may block for I/O and may sleep.
 * This is why RCU fast path is so important - it avoids this
 * expensive path for cache hits.
 */
static struct dentry *__lookup_slow(const struct qstr *name,
				    struct dentry *dir,
				    unsigned int flags)
{
	struct dentry *dentry, *old;
	struct inode *inode = dir->d_inode;
	DECLARE_WAIT_QUEUE_HEAD_ONSTACK(wq);

	/* Check for deleted directory */
	if (unlikely(IS_DEADDIR(inode)))
		return ERR_PTR(-ENOENT);

again:
	/*
	 * d_alloc_parallel: Allocate new dentry or find in-progress lookup.
	 *
	 * KEY INSIGHT: Multiple threads looking up same name coordinate here.
	 * Only one thread does the actual filesystem lookup, others wait.
	 * This prevents thundering herd on cache misses.
	 */
	dentry = d_alloc_parallel(dir, name, &wq);
	if (IS_ERR(dentry))
		return dentry;

	if (unlikely(!d_in_lookup(dentry))) {
		/*
		 * Found existing dentry (not in-progress lookup).
		 * Another thread already completed the lookup.
		 * Just revalidate and return.
		 */
		int error = d_revalidate(inode, name, dentry, flags);
		if (unlikely(error <= 0)) {
			if (!error) {
				d_invalidate(dentry);
				dput(dentry);
				goto again;  /* Retry after invalidation */
			}
			dput(dentry);
			dentry = ERR_PTR(error);
		}
	} else {
		/*
		 * WE WON THE RACE - must do actual filesystem lookup.
		 * Other threads looking up same name will wait on wq.
		 *
		 * inode->i_op->lookup: Filesystem-specific lookup.
		 * For ext4, this reads directory blocks and finds the entry.
		 * For NFS, this may do a network RPC.
		 */
		old = inode->i_op->lookup(inode, dentry, flags);
		d_lookup_done(dentry);  /* Wake up waiters */
		if (unlikely(old)) {
			dput(dentry);
			dentry = old;
		}
	}
	return dentry;
}

/*
 * lookup_slow - wrapper that acquires inode lock
 *
 * Takes shared lock on directory inode to prevent concurrent
 * modifications while we're looking up.
 */
static noinline struct dentry *lookup_slow(const struct qstr *name,
				  struct dentry *dir,
				  unsigned int flags)
{
	struct inode *inode = dir->d_inode;
	struct dentry *res;

	/*
	 * SHARED LOCK: Multiple lookups can proceed in parallel.
	 * Exclusive lock only needed for modifications (create, unlink, etc.)
	 */
	inode_lock_shared(inode);
	res = __lookup_slow(name, dir, flags);
	inode_unlock_shared(inode);
	return res;
}

/*
 * PERFORMANCE SUMMARY:
 *
 * Fast path (RCU mode):
 * - No locks, no atomic operations on hot paths
 * - Hash table lookup + sequence counter check
 * - ~100-200 cycles for cache hit
 *
 * Slow path (locked mode):
 * - Acquire inode lock, may block
 * - Allocate dentry, coordinate with other threads
 * - Filesystem lookup (may do disk I/O)
 * - ~1000+ cycles for cache miss, much more with I/O
 *
 * The RCU fast path handles >99% of lookups on typical workloads,
 * making pathname resolution extremely efficient.
 */

