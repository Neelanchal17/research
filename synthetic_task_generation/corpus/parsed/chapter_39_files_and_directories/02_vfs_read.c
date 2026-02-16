/*
 * Code: VFS Read Implementation
 * Source: linux/fs/read_write.c
 * Function: vfs_read()
 * Lines: 552-581
 *
 * Description:
 * This function implements the read() system call at the VFS layer.
 * It validates permissions, checks access, and dispatches to the
 * filesystem-specific read operation via function pointers.
 *
 * Chapter 39 Concepts:
 * - read() system call: Read bytes from file at current offset
 * - File position (offset): Maintained per open file, updated after read
 * - VFS abstraction: Generic interface, filesystem-specific implementation
 * - f_op->read: Pointer to filesystem's read function
 */

/*
 * =============================================================================
 * REFERENCED DATA STRUCTURES AND CONSTANTS
 * =============================================================================
 */

typedef long ssize_t;           /* Signed size type for return values */
typedef long long loff_t;       /* File offset type (64-bit) */

/* File mode bits */
#define FMODE_READ      (1 << 0)  /* File opened for reading */
#define FMODE_WRITE     (1 << 1)  /* File opened for writing */
#define FMODE_CAN_READ  (1 << 5)  /* File supports reading */

/* Maximum bytes per single read/write */
#define MAX_RW_COUNT  (INT_MAX & PAGE_MASK)

/*
 * file_operations - VFS file operations table
 *
 * Each filesystem provides its own implementation of these operations.
 * The VFS calls through these function pointers to reach the filesystem.
 */
struct file_operations {
	ssize_t (*read)(struct file *, char __user *, size_t, loff_t *);
	ssize_t (*read_iter)(struct kiocb *, struct iov_iter *);
	ssize_t (*write)(struct file *, const char __user *, size_t, loff_t *);
	/* ... many other operations ... */
};

/*
 * file - Open file structure
 *
 * Created when a file is opened, destroyed when closed.
 * Contains the current file position and operation pointers.
 */
struct file {
	const struct file_operations *f_op;  /* Operations table */
	unsigned int f_mode;                  /* Open mode (FMODE_READ, etc.) */
	loff_t f_pos;                         /* Current file position */
	/* ... other fields ... */
};

/*
 * =============================================================================
 * REFERENCED HELPER FUNCTIONS
 * =============================================================================
 */

/*
 * access_ok - Verify user buffer is accessible
 * @addr: user space address
 * @size: size of buffer
 *
 * Returns true if the user space buffer is valid.
 */
static inline bool access_ok(const void __user *addr, size_t size);

/*
 * rw_verify_area - Verify read/write area
 * @type: READ or WRITE
 * @file: file being accessed
 * @pos: file position
 * @count: bytes to transfer
 *
 * Checks file position is valid, handles mandatory locks, etc.
 */
static int rw_verify_area(int type, struct file *file, loff_t *pos, size_t count);

/*
 * new_sync_read - Wrapper for read_iter to sync read
 * @file: file
 * @buf: user buffer
 * @count: bytes to read
 * @pos: position
 *
 * Converts old-style read to new read_iter interface.
 */
static ssize_t new_sync_read(struct file *file, char __user *buf,
			     size_t count, loff_t *pos);

/*
 * fsnotify_access - Notify filesystem watchers of read
 * @file: file being read
 */
static void fsnotify_access(struct file *file);

/*
 * add_rchar / inc_syscr - Process accounting
 * @task: current task
 * @bytes: bytes read
 */
static void add_rchar(struct task_struct *task, ssize_t bytes);
static void inc_syscr(struct task_struct *task);

/*
 * =============================================================================
 * MAIN FUNCTION
 * =============================================================================
 */

ssize_t vfs_read(struct file *file, char __user *buf, size_t count, loff_t *pos)
{
	ssize_t ret;

	/* Check that file was opened for reading */
	if (!(file->f_mode & FMODE_READ))
		return -EBADF;
	if (!(file->f_mode & FMODE_CAN_READ))
		return -EINVAL;

	/* Verify user buffer is valid and accessible */
	if (unlikely(!access_ok(buf, count)))
		return -EFAULT;

	/* Verify the read range is within file bounds */
	ret = rw_verify_area(READ, file, pos, count);
	if (ret)
		return ret;
	if (count > MAX_RW_COUNT)
		count = MAX_RW_COUNT;

	/*
	 * Dispatch to filesystem-specific read implementation.
	 * Modern filesystems use read_iter; legacy use read directly.
	 * This is the VFS abstraction in action - same interface,
	 * different implementations (ext4, xfs, btrfs, etc.)
	 */
	if (file->f_op->read)
		ret = file->f_op->read(file, buf, count, pos);
	else if (file->f_op->read_iter)
		ret = new_sync_read(file, buf, count, pos);
	else
		ret = -EINVAL;

	/* Update statistics and notify watchers */
	if (ret > 0) {
		fsnotify_access(file);
		add_rchar(current, ret);  /* Track bytes read by process */
	}
	inc_syscr(current);  /* Increment syscall read counter */
	return ret;
}
