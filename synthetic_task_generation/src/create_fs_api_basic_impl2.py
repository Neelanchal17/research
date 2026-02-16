#!/usr/bin/env python3
import os

base_dir = '/home/daixuan2/Storage-System-Design-Benchmark/synthetic_task_generation/generated_questions/claude-code-round0/file_system_api/basic_implementation'

# Question 7: Simple Open File Table
q07 = r'''# Basic Implementation Question 7: Open File Table
**Type:** UNIT_TEST
**Difficulty:** Medium
**Topics:** File System API, Open File Table, File State
**Language:** C

**Task:**
Implement a system-wide open file table that tracks all open files.

```c
#include <stdint.h>
#include <stdbool.h>
#include <string.h>

#define MAX_OPEN_FILES 1024
#define MAX_PATH 256

typedef struct {
    int inode;              /* Inode number */
    int flags;              /* Open flags */
    size_t offset;          /* Current file offset */
    int ref_count;          /* Number of file descriptors referencing this */
    bool in_use;
} open_file_entry_t;

typedef struct {
    open_file_entry_t entries[MAX_OPEN_FILES];
    int num_open;
} open_file_table_t;

/* Initialize open file table */
void oft_init(open_file_table_t *table);

/* Add new open file entry, returns index or -1 if full */
int oft_add(open_file_table_t *table, int inode, int flags);

/* Get entry by index, returns NULL if invalid */
open_file_entry_t* oft_get(open_file_table_t *table, int index);

/* Increment reference count for entry */
void oft_ref(open_file_table_t *table, int index);

/* Decrement reference count, remove if zero. Returns new count or -1 on error */
int oft_unref(open_file_table_t *table, int index);

/* Find entry by inode number, returns index or -1 if not found */
int oft_find_by_inode(open_file_table_t *table, int inode);

/* Get total number of open files */
int oft_count(open_file_table_t *table);
```

**Test Harness:**
```c
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdbool.h>
#include <stdint.h>

#define MAX_OPEN_FILES 1024
#define MAX_PATH 256

typedef struct {
    int inode;
    int flags;
    size_t offset;
    int ref_count;
    bool in_use;
} open_file_entry_t;

typedef struct {
    open_file_entry_t entries[MAX_OPEN_FILES];
    int num_open;
} open_file_table_t;

__STUDENT_CODE__

int main() {
    int passed = 0;
    open_file_table_t table;

    /* Test 1: Initialize and add entry */
    oft_init(&table);
    int idx1 = oft_add(&table, 100, 2);  /* inode 100, O_RDWR */
    if (idx1 >= 0) {
        printf("Test 1 (add entry): PASS\n");
        passed++;
    } else {
        printf("Test 1 (add entry): FAIL\n");
    }

    /* Test 2: Get entry and verify */
    open_file_entry_t *entry = oft_get(&table, idx1);
    if (entry != NULL && entry->inode == 100 && entry->flags == 2 && entry->ref_count == 1) {
        printf("Test 2 (get entry): PASS\n");
        passed++;
    } else {
        printf("Test 2 (get entry): FAIL\n");
    }

    /* Test 3: Reference counting */
    oft_ref(&table, idx1);
    oft_ref(&table, idx1);
    entry = oft_get(&table, idx1);
    if (entry->ref_count == 3) {
        printf("Test 3 (ref count): PASS\n");
        passed++;
    } else {
        printf("Test 3 (ref count): FAIL (count=%d)\n", entry->ref_count);
    }

    /* Test 4: Unreference */
    int count = oft_unref(&table, idx1);
    if (count == 2) {
        printf("Test 4 (unref): PASS\n");
        passed++;
    } else {
        printf("Test 4 (unref): FAIL\n");
    }

    /* Test 5: Find by inode */
    int idx2 = oft_add(&table, 200, 0);
    int found = oft_find_by_inode(&table, 200);
    if (found == idx2) {
        printf("Test 5 (find by inode): PASS\n");
        passed++;
    } else {
        printf("Test 5 (find by inode): FAIL\n");
    }

    /* Test 6: Count open files */
    if (oft_count(&table) == 2) {
        printf("Test 6 (count): PASS\n");
        passed++;
    } else {
        printf("Test 6 (count): FAIL\n");
    }

    /* Test 7: Unref to zero removes entry */
    oft_unref(&table, idx1);
    oft_unref(&table, idx1);  /* ref_count now 0, should remove */
    if (oft_find_by_inode(&table, 100) == -1 && oft_count(&table) == 1) {
        printf("Test 7 (remove on zero ref): PASS\n");
        passed++;
    } else {
        printf("Test 7 (remove on zero ref): FAIL\n");
    }

    printf("Score: %d/7\n", passed);
    return passed == 7 ? 0 : 1;
}
```

**Evaluation Script:**
```python
def evaluate(submission_code: str) -> dict:
    result = compile_and_run_c(submission_code, test_harness)
    return {"score": result.passed / 7, "passed": result.passed, "total": 7}
```

**Scoring:**
- Each test case: 1 point
- Total: 7 points
- Pass threshold: 7/7 (100%)
'''

# Question 8: File Locking
q08 = r'''# Basic Implementation Question 8: File Locking
**Type:** UNIT_TEST
**Difficulty:** Medium
**Topics:** File System API, File Locking, Concurrency
**Language:** C

**Task:**
Implement advisory file locking with support for shared and exclusive locks.

```c
#include <stdint.h>
#include <stdbool.h>

#define MAX_LOCKS 256
#define LOCK_SHARED    1
#define LOCK_EXCLUSIVE 2

typedef struct {
    int inode;
    int lock_type;      /* LOCK_SHARED or LOCK_EXCLUSIVE */
    int owner_pid;      /* Process holding the lock */
    uint64_t start;     /* Start of locked region */
    uint64_t length;    /* Length of locked region (0 = to end of file) */
    bool in_use;
} file_lock_t;

typedef struct {
    file_lock_t locks[MAX_LOCKS];
    int count;
} lock_table_t;

/* Initialize lock table */
void lock_table_init(lock_table_t *table);

/* Try to acquire lock. Returns 0 if granted, -1 if would block */
int lock_acquire(lock_table_t *table, int inode, int pid, int type,
                 uint64_t start, uint64_t length);

/* Release lock. Returns 0 on success, -1 if not found */
int lock_release(lock_table_t *table, int inode, int pid,
                 uint64_t start, uint64_t length);

/* Check if lock can be granted without actually acquiring it */
bool lock_would_block(lock_table_t *table, int inode, int pid, int type,
                      uint64_t start, uint64_t length);

/* Release all locks held by a process (for process exit) */
void lock_release_all(lock_table_t *table, int pid);

/* Count locks on an inode */
int lock_count(lock_table_t *table, int inode);
```

**Test Harness:**
```c
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdbool.h>
#include <stdint.h>

#define MAX_LOCKS 256
#define LOCK_SHARED    1
#define LOCK_EXCLUSIVE 2

typedef struct {
    int inode;
    int lock_type;
    int owner_pid;
    uint64_t start;
    uint64_t length;
    bool in_use;
} file_lock_t;

typedef struct {
    file_lock_t locks[MAX_LOCKS];
    int count;
} lock_table_t;

__STUDENT_CODE__

int main() {
    int passed = 0;
    lock_table_t table;

    /* Test 1: Acquire exclusive lock */
    lock_table_init(&table);
    int ret = lock_acquire(&table, 100, 1, LOCK_EXCLUSIVE, 0, 100);
    if (ret == 0 && lock_count(&table, 100) == 1) {
        printf("Test 1 (exclusive lock): PASS\n");
        passed++;
    } else {
        printf("Test 1 (exclusive lock): FAIL\n");
    }

    /* Test 2: Second exclusive lock on same region blocked */
    ret = lock_acquire(&table, 100, 2, LOCK_EXCLUSIVE, 50, 50);
    if (ret == -1) {
        printf("Test 2 (exclusive conflict): PASS\n");
        passed++;
    } else {
        printf("Test 2 (exclusive conflict): FAIL\n");
    }

    /* Test 3: Shared locks can coexist */
    lock_release(&table, 100, 1, 0, 100);
    lock_acquire(&table, 100, 1, LOCK_SHARED, 0, 100);
    ret = lock_acquire(&table, 100, 2, LOCK_SHARED, 0, 100);
    if (ret == 0 && lock_count(&table, 100) == 2) {
        printf("Test 3 (shared coexist): PASS\n");
        passed++;
    } else {
        printf("Test 3 (shared coexist): FAIL\n");
    }

    /* Test 4: Exclusive blocked by shared */
    ret = lock_acquire(&table, 100, 3, LOCK_EXCLUSIVE, 50, 10);
    if (ret == -1) {
        printf("Test 4 (exclusive blocked by shared): PASS\n");
        passed++;
    } else {
        printf("Test 4 (exclusive blocked by shared): FAIL\n");
    }

    /* Test 5: Non-overlapping regions OK */
    ret = lock_acquire(&table, 100, 3, LOCK_EXCLUSIVE, 200, 50);
    if (ret == 0) {
        printf("Test 5 (non-overlapping): PASS\n");
        passed++;
    } else {
        printf("Test 5 (non-overlapping): FAIL\n");
    }

    /* Test 6: Release all by pid */
    lock_release_all(&table, 1);
    if (lock_count(&table, 100) == 2) {  /* pid 2 and 3 locks remain */
        printf("Test 6 (release all by pid): PASS\n");
        passed++;
    } else {
        printf("Test 6 (release all by pid): FAIL (count=%d)\n", lock_count(&table, 100));
    }

    /* Test 7: Check would_block */
    lock_table_init(&table);
    lock_acquire(&table, 100, 1, LOCK_EXCLUSIVE, 0, 100);
    if (lock_would_block(&table, 100, 2, LOCK_SHARED, 50, 10) &&
        !lock_would_block(&table, 100, 2, LOCK_SHARED, 200, 10)) {
        printf("Test 7 (would_block): PASS\n");
        passed++;
    } else {
        printf("Test 7 (would_block): FAIL\n");
    }

    printf("Score: %d/7\n", passed);
    return passed == 7 ? 0 : 1;
}
```

**Evaluation Script:**
```python
def evaluate(submission_code: str) -> dict:
    result = compile_and_run_c(submission_code, test_harness)
    return {"score": result.passed / 7, "passed": result.passed, "total": 7}
```

**Scoring:**
- Each test case: 1 point
- Total: 7 points
- Pass threshold: 7/7 (100%)
'''

# Question 9: File Mode String Parsing
q09 = r'''# Basic Implementation Question 9: File Mode String Parsing
**Type:** UNIT_TEST
**Difficulty:** Easy
**Topics:** File System API, Permissions, String Parsing
**Language:** C

**Task:**
Implement functions to convert between numeric and symbolic permission representations.

```c
#include <stdint.h>
#include <stdbool.h>
#include <string.h>

/* File type flags */
#define S_IFREG  0100000  /* Regular file */
#define S_IFDIR  0040000  /* Directory */
#define S_IFLNK  0120000  /* Symbolic link */

/* Convert numeric mode to ls-style string (e.g., "drwxr-xr-x") */
void mode_to_string(uint32_t mode, char *str);

/* Convert ls-style string to numeric mode. Returns mode or -1 on error */
int string_to_mode(const char *str);

/* Convert octal string (e.g., "755") to mode. Returns mode or -1 on error */
int octal_to_mode(const char *octal);

/* Convert mode to octal string */
void mode_to_octal(uint32_t mode, char *octal, size_t size);

/* Apply chmod-style modification (e.g., "u+x", "go-w", "a=r") */
uint32_t apply_chmod(uint32_t current_mode, const char *changes);
```

**Test Harness:**
```c
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdbool.h>
#include <stdint.h>

#define S_IFREG  0100000
#define S_IFDIR  0040000
#define S_IFLNK  0120000

__STUDENT_CODE__

int main() {
    int passed = 0;
    char str[16];

    /* Test 1: Mode to string - regular file */
    mode_to_string(S_IFREG | 0755, str);
    if (strcmp(str, "-rwxr-xr-x") == 0) {
        printf("Test 1 (mode to string file): PASS\n");
        passed++;
    } else {
        printf("Test 1 (mode to string file): FAIL (got: %s)\n", str);
    }

    /* Test 2: Mode to string - directory */
    mode_to_string(S_IFDIR | 0750, str);
    if (strcmp(str, "drwxr-x---") == 0) {
        printf("Test 2 (mode to string dir): PASS\n");
        passed++;
    } else {
        printf("Test 2 (mode to string dir): FAIL (got: %s)\n", str);
    }

    /* Test 3: String to mode */
    int mode = string_to_mode("-rw-r--r--");
    if (mode == (S_IFREG | 0644)) {
        printf("Test 3 (string to mode): PASS\n");
        passed++;
    } else {
        printf("Test 3 (string to mode): FAIL (got: %o)\n", mode);
    }

    /* Test 4: Octal to mode */
    mode = octal_to_mode("755");
    if (mode == 0755) {
        printf("Test 4 (octal to mode): PASS\n");
        passed++;
    } else {
        printf("Test 4 (octal to mode): FAIL\n");
    }

    /* Test 5: Mode to octal */
    mode_to_octal(0644, str, sizeof(str));
    if (strcmp(str, "644") == 0) {
        printf("Test 5 (mode to octal): PASS\n");
        passed++;
    } else {
        printf("Test 5 (mode to octal): FAIL (got: %s)\n", str);
    }

    /* Test 6: Apply chmod u+x */
    uint32_t new_mode = apply_chmod(0644, "u+x");
    if (new_mode == 0744) {
        printf("Test 6 (chmod u+x): PASS\n");
        passed++;
    } else {
        printf("Test 6 (chmod u+x): FAIL (got: %o)\n", new_mode);
    }

    /* Test 7: Apply chmod go-rwx */
    new_mode = apply_chmod(0777, "go-rwx");
    if (new_mode == 0700) {
        printf("Test 7 (chmod go-rwx): PASS\n");
        passed++;
    } else {
        printf("Test 7 (chmod go-rwx): FAIL (got: %o)\n", new_mode);
    }

    printf("Score: %d/7\n", passed);
    return passed == 7 ? 0 : 1;
}
```

**Evaluation Script:**
```python
def evaluate(submission_code: str) -> dict:
    result = compile_and_run_c(submission_code, test_harness)
    return {"score": result.passed / 7, "passed": result.passed, "total": 7}
```

**Scoring:**
- Each test case: 1 point
- Total: 7 points
- Pass threshold: 7/7 (100%)
'''

# Question 10: Symbolic Link Resolution
q10 = r'''# Basic Implementation Question 10: Symbolic Link Resolution
**Type:** UNIT_TEST
**Difficulty:** Medium
**Topics:** File System API, Symbolic Links, Path Resolution
**Language:** C

**Task:**
Implement symbolic link storage and resolution with loop detection.

```c
#include <stdint.h>
#include <stdbool.h>
#include <string.h>

#define MAX_PATH 4096
#define MAX_SYMLINKS 100
#define MAX_SYMLINK_DEPTH 40

typedef struct {
    char link_path[MAX_PATH];
    char target_path[MAX_PATH];
    bool in_use;
} symlink_entry_t;

typedef struct {
    symlink_entry_t links[MAX_SYMLINKS];
    int count;
} symlink_table_t;

/* Initialize symlink table */
void symlink_init(symlink_table_t *table);

/* Create symbolic link. Returns 0 on success, -1 if exists or full */
int symlink_create(symlink_table_t *table, const char *link, const char *target);

/* Read symlink target. Returns target path or NULL if not a symlink */
const char* symlink_read(symlink_table_t *table, const char *link);

/* Remove symlink. Returns 0 on success, -1 if not found */
int symlink_remove(symlink_table_t *table, const char *link);

/* Resolve path following all symlinks. Returns 0 on success,
 * -1 if loop detected or max depth exceeded.
 * resolved buffer receives final path.
 */
int symlink_resolve(symlink_table_t *table, const char *path,
                    char *resolved, size_t size);

/* Check if path is a symbolic link */
bool is_symlink(symlink_table_t *table, const char *path);
```

**Test Harness:**
```c
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdbool.h>
#include <stdint.h>

#define MAX_PATH 4096
#define MAX_SYMLINKS 100
#define MAX_SYMLINK_DEPTH 40

typedef struct {
    char link_path[MAX_PATH];
    char target_path[MAX_PATH];
    bool in_use;
} symlink_entry_t;

typedef struct {
    symlink_entry_t links[MAX_SYMLINKS];
    int count;
} symlink_table_t;

__STUDENT_CODE__

int main() {
    int passed = 0;
    symlink_table_t table;
    char resolved[MAX_PATH];

    /* Test 1: Create symlink */
    symlink_init(&table);
    int ret = symlink_create(&table, "/link1", "/target1");
    if (ret == 0 && is_symlink(&table, "/link1")) {
        printf("Test 1 (create symlink): PASS\n");
        passed++;
    } else {
        printf("Test 1 (create symlink): FAIL\n");
    }

    /* Test 2: Read symlink target */
    const char *target = symlink_read(&table, "/link1");
    if (target != NULL && strcmp(target, "/target1") == 0) {
        printf("Test 2 (read symlink): PASS\n");
        passed++;
    } else {
        printf("Test 2 (read symlink): FAIL\n");
    }

    /* Test 3: Resolve simple symlink */
    ret = symlink_resolve(&table, "/link1", resolved, sizeof(resolved));
    if (ret == 0 && strcmp(resolved, "/target1") == 0) {
        printf("Test 3 (resolve simple): PASS\n");
        passed++;
    } else {
        printf("Test 3 (resolve simple): FAIL (resolved=%s)\n", resolved);
    }

    /* Test 4: Chain of symlinks */
    symlink_create(&table, "/link2", "/link1");
    ret = symlink_resolve(&table, "/link2", resolved, sizeof(resolved));
    if (ret == 0 && strcmp(resolved, "/target1") == 0) {
        printf("Test 4 (resolve chain): PASS\n");
        passed++;
    } else {
        printf("Test 4 (resolve chain): FAIL\n");
    }

    /* Test 5: Detect loop */
    symlink_create(&table, "/loopA", "/loopB");
    symlink_create(&table, "/loopB", "/loopA");
    ret = symlink_resolve(&table, "/loopA", resolved, sizeof(resolved));
    if (ret == -1) {
        printf("Test 5 (detect loop): PASS\n");
        passed++;
    } else {
        printf("Test 5 (detect loop): FAIL\n");
    }

    /* Test 6: Non-symlink path unchanged */
    ret = symlink_resolve(&table, "/regular/file", resolved, sizeof(resolved));
    if (ret == 0 && strcmp(resolved, "/regular/file") == 0) {
        printf("Test 6 (non-symlink): PASS\n");
        passed++;
    } else {
        printf("Test 6 (non-symlink): FAIL\n");
    }

    /* Test 7: Remove symlink */
    ret = symlink_remove(&table, "/link1");
    if (ret == 0 && !is_symlink(&table, "/link1")) {
        printf("Test 7 (remove symlink): PASS\n");
        passed++;
    } else {
        printf("Test 7 (remove symlink): FAIL\n");
    }

    printf("Score: %d/7\n", passed);
    return passed == 7 ? 0 : 1;
}
```

**Evaluation Script:**
```python
def evaluate(submission_code: str) -> dict:
    result = compile_and_run_c(submission_code, test_harness)
    return {"score": result.passed / 7, "passed": result.passed, "total": 7}
```

**Scoring:**
- Each test case: 1 point
- Total: 7 points
- Pass threshold: 7/7 (100%)
'''

# Question 11: File Truncate Operation
q11 = r'''# Basic Implementation Question 11: File Truncate Operation
**Type:** UNIT_TEST
**Difficulty:** Easy
**Topics:** File System API, Truncate, File Size
**Language:** C

**Task:**
Implement file truncation that adjusts file size and manages data blocks.

```c
#include <stdint.h>
#include <stdbool.h>
#include <string.h>

#define BLOCK_SIZE 4096
#define MAX_BLOCKS 256

typedef struct {
    uint8_t *data;              /* Pointer to file data */
    size_t size;                /* Current file size */
    size_t capacity;            /* Allocated capacity */
    int block_count;            /* Number of blocks used */
    uint32_t blocks[MAX_BLOCKS]; /* Block numbers */
} file_data_t;

/* Initialize file data structure */
void file_data_init(file_data_t *fd);

/* Free file data structure */
void file_data_free(file_data_t *fd);

/* Truncate file to given length.
 * If length < size: shrinks file, frees blocks
 * If length > size: extends file, allocates blocks, fills with zeros
 * Returns 0 on success, -1 on error.
 */
int file_truncate(file_data_t *fd, size_t length);

/* Get current file size */
size_t file_get_size(file_data_t *fd);

/* Get number of blocks used */
int file_get_block_count(file_data_t *fd);

/* Calculate blocks needed for given size */
int blocks_needed(size_t size);
```

**Test Harness:**
```c
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdbool.h>
#include <stdint.h>

#define BLOCK_SIZE 4096
#define MAX_BLOCKS 256

typedef struct {
    uint8_t *data;
    size_t size;
    size_t capacity;
    int block_count;
    uint32_t blocks[MAX_BLOCKS];
} file_data_t;

__STUDENT_CODE__

int main() {
    int passed = 0;
    file_data_t fd;

    /* Test 1: Initialize empty file */
    file_data_init(&fd);
    if (file_get_size(&fd) == 0 && file_get_block_count(&fd) == 0) {
        printf("Test 1 (init): PASS\n");
        passed++;
    } else {
        printf("Test 1 (init): FAIL\n");
    }

    /* Test 2: Extend file */
    int ret = file_truncate(&fd, 5000);
    if (ret == 0 && file_get_size(&fd) == 5000 && file_get_block_count(&fd) == 2) {
        printf("Test 2 (extend): PASS\n");
        passed++;
    } else {
        printf("Test 2 (extend): FAIL (size=%zu, blocks=%d)\n",
               file_get_size(&fd), file_get_block_count(&fd));
    }

    /* Test 3: Extended area is zero-filled */
    bool zeros = true;
    for (size_t i = 0; i < 5000 && zeros; i++) {
        if (fd.data[i] != 0) zeros = false;
    }
    if (zeros) {
        printf("Test 3 (zero-filled): PASS\n");
        passed++;
    } else {
        printf("Test 3 (zero-filled): FAIL\n");
    }

    /* Test 4: Shrink file */
    ret = file_truncate(&fd, 1000);
    if (ret == 0 && file_get_size(&fd) == 1000 && file_get_block_count(&fd) == 1) {
        printf("Test 4 (shrink): PASS\n");
        passed++;
    } else {
        printf("Test 4 (shrink): FAIL\n");
    }

    /* Test 5: Truncate to zero */
    ret = file_truncate(&fd, 0);
    if (ret == 0 && file_get_size(&fd) == 0 && file_get_block_count(&fd) == 0) {
        printf("Test 5 (truncate to zero): PASS\n");
        passed++;
    } else {
        printf("Test 5 (truncate to zero): FAIL\n");
    }

    /* Test 6: Blocks needed calculation */
    if (blocks_needed(0) == 0 && blocks_needed(1) == 1 &&
        blocks_needed(4096) == 1 && blocks_needed(4097) == 2) {
        printf("Test 6 (blocks_needed): PASS\n");
        passed++;
    } else {
        printf("Test 6 (blocks_needed): FAIL\n");
    }

    /* Test 7: Large file truncation */
    file_truncate(&fd, BLOCK_SIZE * 10 + 500);
    if (file_get_block_count(&fd) == 11) {
        printf("Test 7 (large file): PASS\n");
        passed++;
    } else {
        printf("Test 7 (large file): FAIL (blocks=%d)\n", file_get_block_count(&fd));
    }

    file_data_free(&fd);
    printf("Score: %d/7\n", passed);
    return passed == 7 ? 0 : 1;
}
```

**Evaluation Script:**
```python
def evaluate(submission_code: str) -> dict:
    result = compile_and_run_c(submission_code, test_harness)
    return {"score": result.passed / 7, "passed": result.passed, "total": 7}
```

**Scoring:**
- Each test case: 1 point
- Total: 7 points
- Pass threshold: 7/7 (100%)
'''

# Question 12: File Stat Structure
q12 = r'''# Basic Implementation Question 12: File Stat Structure
**Type:** UNIT_TEST
**Difficulty:** Easy
**Topics:** File System API, Stat, File Metadata
**Language:** C

**Task:**
Implement stat-like operations that retrieve file metadata.

```c
#include <stdint.h>
#include <stdbool.h>
#include <time.h>

#define S_IFREG  0100000
#define S_IFDIR  0040000
#define S_IFLNK  0120000
#define S_IFBLK  0060000
#define S_IFCHR  0020000

typedef struct {
    uint64_t st_dev;        /* Device ID */
    uint64_t st_ino;        /* Inode number */
    uint32_t st_mode;       /* File type and permissions */
    uint32_t st_nlink;      /* Number of hard links */
    uint32_t st_uid;        /* Owner user ID */
    uint32_t st_gid;        /* Owner group ID */
    uint64_t st_rdev;       /* Device ID (if special file) */
    int64_t st_size;        /* File size in bytes */
    int64_t st_blksize;     /* Block size for I/O */
    int64_t st_blocks;      /* Number of 512-byte blocks */
    time_t st_atime;        /* Last access time */
    time_t st_mtime;        /* Last modification time */
    time_t st_ctime;        /* Last status change time */
} file_stat_t;

/* Initialize stat structure with default values */
void stat_init(file_stat_t *st);

/* Check if file is regular file */
bool S_ISREG(uint32_t mode);

/* Check if file is directory */
bool S_ISDIR(uint32_t mode);

/* Check if file is symbolic link */
bool S_ISLNK(uint32_t mode);

/* Check if file is block device */
bool S_ISBLK(uint32_t mode);

/* Check if file is character device */
bool S_ISCHR(uint32_t mode);

/* Get file type from mode */
uint32_t S_IFMT(uint32_t mode);

/* Get permission bits from mode */
uint32_t S_IPERMS(uint32_t mode);

/* Calculate number of 512-byte blocks from size */
int64_t size_to_blocks(int64_t size);
```

**Test Harness:**
```c
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdbool.h>
#include <stdint.h>
#include <time.h>

#define S_IFREG  0100000
#define S_IFDIR  0040000
#define S_IFLNK  0120000
#define S_IFBLK  0060000
#define S_IFCHR  0020000

typedef struct {
    uint64_t st_dev;
    uint64_t st_ino;
    uint32_t st_mode;
    uint32_t st_nlink;
    uint32_t st_uid;
    uint32_t st_gid;
    uint64_t st_rdev;
    int64_t st_size;
    int64_t st_blksize;
    int64_t st_blocks;
    time_t st_atime;
    time_t st_mtime;
    time_t st_ctime;
} file_stat_t;

__STUDENT_CODE__

int main() {
    int passed = 0;
    file_stat_t st;

    /* Test 1: Initialize stat */
    stat_init(&st);
    if (st.st_nlink == 1 && st.st_blksize == 4096) {
        printf("Test 1 (stat init): PASS\n");
        passed++;
    } else {
        printf("Test 1 (stat init): FAIL\n");
    }

    /* Test 2: Regular file detection */
    st.st_mode = S_IFREG | 0644;
    if (S_ISREG(st.st_mode) && !S_ISDIR(st.st_mode) && !S_ISLNK(st.st_mode)) {
        printf("Test 2 (regular file): PASS\n");
        passed++;
    } else {
        printf("Test 2 (regular file): FAIL\n");
    }

    /* Test 3: Directory detection */
    st.st_mode = S_IFDIR | 0755;
    if (S_ISDIR(st.st_mode) && !S_ISREG(st.st_mode)) {
        printf("Test 3 (directory): PASS\n");
        passed++;
    } else {
        printf("Test 3 (directory): FAIL\n");
    }

    /* Test 4: Symbolic link detection */
    st.st_mode = S_IFLNK | 0777;
    if (S_ISLNK(st.st_mode)) {
        printf("Test 4 (symlink): PASS\n");
        passed++;
    } else {
        printf("Test 4 (symlink): FAIL\n");
    }

    /* Test 5: Permission extraction */
    st.st_mode = S_IFREG | 0755;
    if (S_IPERMS(st.st_mode) == 0755) {
        printf("Test 5 (permissions): PASS\n");
        passed++;
    } else {
        printf("Test 5 (permissions): FAIL (got: %o)\n", S_IPERMS(st.st_mode));
    }

    /* Test 6: File type extraction */
    if (S_IFMT(S_IFREG | 0644) == S_IFREG && S_IFMT(S_IFDIR | 0755) == S_IFDIR) {
        printf("Test 6 (file type): PASS\n");
        passed++;
    } else {
        printf("Test 6 (file type): FAIL\n");
    }

    /* Test 7: Block calculation */
    if (size_to_blocks(0) == 0 && size_to_blocks(512) == 1 &&
        size_to_blocks(513) == 2 && size_to_blocks(1024) == 2) {
        printf("Test 7 (block calculation): PASS\n");
        passed++;
    } else {
        printf("Test 7 (block calculation): FAIL\n");
    }

    printf("Score: %d/7\n", passed);
    return passed == 7 ? 0 : 1;
}
```

**Evaluation Script:**
```python
def evaluate(submission_code: str) -> dict:
    result = compile_and_run_c(submission_code, test_harness)
    return {"score": result.passed / 7, "passed": result.passed, "total": 7}
```

**Scoring:**
- Each test case: 1 point
- Total: 7 points
- Pass threshold: 7/7 (100%)
'''

# Write all questions
questions = [
    ('question_07.txt', q07),
    ('question_08.txt', q08),
    ('question_09.txt', q09),
    ('question_10.txt', q10),
    ('question_11.txt', q11),
    ('question_12.txt', q12),
]

for filename, content in questions:
    filepath = os.path.join(base_dir, filename)
    with open(filepath, 'w') as f:
        f.write(content)
    print(f"Created {filename}")

print("Done creating basic_implementation questions 7-12")
