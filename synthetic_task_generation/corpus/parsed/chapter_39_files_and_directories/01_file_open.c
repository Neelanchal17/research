/*
 * Code: File Open System Call Implementation
 * Source: linux/fs/open.c
 * Function: do_sys_open(), SYSCALL_DEFINE3(open)
 * Lines: 1433-1445
 *
 * Description:
 * This code implements the open() system call, which is the primary way
 * applications access files. The open() call returns a file descriptor
 * that serves as a handle for all subsequent file operations.
 *
 * Chapter 39 Concepts:
 * - File Descriptor: Integer handle returned to user programs
 * - Open File Table: Kernel maintains table of open files
 * - Per-process file descriptor table: Maps fd to open file entry
 * - Flags: O_RDONLY, O_WRONLY, O_RDWR, O_CREAT, O_TRUNC, etc.
 */

/*
 * =============================================================================
 * REFERENCED DATA STRUCTURES AND CONSTANTS
 * =============================================================================
 */

/* Open flags from include/linux/fcntl.h */
#define O_RDONLY     00000000  /* Read only */
#define O_WRONLY     00000001  /* Write only */
#define O_RDWR       00000002  /* Read/write */
#define O_CREAT      00000100  /* Create if doesn't exist */
#define O_TRUNC      00001000  /* Truncate if exists */
#define O_APPEND     00002000  /* Append mode */
#define O_LARGEFILE  00100000  /* Large file support */

/* Special directory fd for *at() syscalls */
#define AT_FDCWD     -100  /* Use current working directory */

typedef unsigned short umode_t;  /* File mode (permissions) */

/*
 * open_how - Extended open parameters (for openat2)
 */
struct open_how {
	__u64 flags;     /* Open flags */
	__u64 mode;      /* File mode if creating */
	__u64 resolve;   /* Path resolution flags */
};

/*
 * =============================================================================
 * REFERENCED HELPER FUNCTIONS
 * =============================================================================
 */

/*
 * build_open_how - Build open_how from flags and mode
 * @flags: open flags
 * @mode: file mode
 */
static inline struct open_how build_open_how(int flags, umode_t mode);

/*
 * do_sys_openat2 - Core open implementation
 * @dfd: directory file descriptor
 * @filename: path to open
 * @how: open parameters
 *
 * This performs the actual work:
 * 1. Path lookup to find/create the inode
 * 2. Permission checks
 * 3. Allocate file structure
 * 4. Allocate file descriptor
 * 5. Install fd in process's fd table
 *
 * Returns: file descriptor on success, negative error code on failure
 */
static long do_sys_openat2(int dfd, const char __user *filename,
			   struct open_how *how);

/*
 * force_o_largefile - Check if O_LARGEFILE should be forced
 *
 * On 64-bit systems, all files are large file capable.
 */
static inline int force_o_largefile(void);

/*
 * SYSCALL_DEFINE3 - Macro to define a 3-argument system call
 *
 * Handles the plumbing between user space and kernel space.
 */
#define SYSCALL_DEFINE3(name, ...)  /* syscall definition macro */

/*
 * =============================================================================
 * MAIN FUNCTIONS
 * =============================================================================
 */

int do_sys_open(int dfd, const char __user *filename, int flags, umode_t mode)
{
	struct open_how how = build_open_how(flags, mode);
	return do_sys_openat2(dfd, filename, &how);
}

/*
 * The actual system call entry point.
 * AT_FDCWD means "relative to current working directory"
 * O_LARGEFILE enables support for files > 2GB on 32-bit systems
 */
SYSCALL_DEFINE3(open, const char __user *, filename, int, flags, umode_t, mode)
{
	if (force_o_largefile())
		flags |= O_LARGEFILE;
	return do_sys_open(AT_FDCWD, filename, flags, mode);
}

/*
 * openat() variant allows opening relative to any directory fd.
 * This is useful for avoiding race conditions (TOCTTOU attacks)
 * and for accessing files without changing current directory.
 */
SYSCALL_DEFINE4(openat, int, dfd, const char __user *, filename, int, flags,
		umode_t, mode)
{
	if (force_o_largefile())
		flags |= O_LARGEFILE;
	return do_sys_open(dfd, filename, flags, mode);
}
