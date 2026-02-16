#!/usr/bin/env python3
import os

base_dir = '/home/daixuan2/Storage-System-Design-Benchmark/synthetic_task_generation/generated_questions/claude-code-round0/file_system_api/basic_implementation'

os.makedirs(base_dir, exist_ok=True)

# Question 1: File Descriptor Table
q01 = r'''# Basic Implementation Question 1: File Descriptor Table
**Type:** UNIT_TEST
**Difficulty:** Easy
**Topics:** File System API, File Descriptors, open/close
**Language:** C

**Task:**
Implement a file descriptor table that manages open file handles in a simulated file system.

```c
#include <stdint.h>
#include <stdbool.h>
#include <string.h>

#define MAX_FD 256
#define MAX_PATH 256

typedef struct {
    bool in_use;
    char path[MAX_PATH];
    int flags;          /* O_RDONLY=0, O_WRONLY=1, O_RDWR=2 */
    size_t offset;      /* Current read/write position */
    int inode;          /* Inode number of opened file */
} fd_entry_t;

typedef struct {
    fd_entry_t entries[MAX_FD];
    int num_open;
} fd_table_t;

/* Initialize file descriptor table */
void fd_table_init(fd_table_t *table);

/* Allocate new file descriptor for path with given flags.
 * Returns fd number (>=3 since 0,1,2 reserved), or -1 if table full.
 */
int fd_alloc(fd_table_t *table, const char *path, int flags, int inode);

/* Free file descriptor, returns 0 on success, -1 if fd invalid */
int fd_free(fd_table_t *table, int fd);

/* Get entry for fd, returns NULL if invalid */
fd_entry_t* fd_get(fd_table_t *table, int fd);

/* Check if fd is valid and open */
bool fd_is_valid(fd_table_t *table, int fd);
```

**Test Harness:**
```c
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdbool.h>
#include <stdint.h>

#define MAX_FD 256
#define MAX_PATH 256

typedef struct {
    bool in_use;
    char path[MAX_PATH];
    int flags;
    size_t offset;
    int inode;
} fd_entry_t;

typedef struct {
    fd_entry_t entries[MAX_FD];
    int num_open;
} fd_table_t;

__STUDENT_CODE__

int main() {
    int passed = 0;
    fd_table_t table;

    /* Test 1: Initialize and allocate first fd */
    fd_table_init(&table);
    int fd1 = fd_alloc(&table, "/test/file1.txt", 0, 100);
    if (fd1 >= 3) {
        printf("Test 1 (first alloc fd=%d): PASS\n", fd1);
        passed++;
    } else {
        printf("Test 1 (first alloc): FAIL (fd=%d)\n", fd1);
    }

    /* Test 2: Allocate multiple fds */
    int fd2 = fd_alloc(&table, "/test/file2.txt", 1, 101);
    int fd3 = fd_alloc(&table, "/test/file3.txt", 2, 102);
    if (fd2 != fd1 && fd3 != fd2 && fd3 != fd1 && fd2 >= 3 && fd3 >= 3) {
        printf("Test 2 (multiple allocs): PASS\n");
        passed++;
    } else {
        printf("Test 2 (multiple allocs): FAIL\n");
    }

    /* Test 3: Get fd entry and verify contents */
    fd_entry_t *entry = fd_get(&table, fd1);
    if (entry != NULL && entry->in_use && strcmp(entry->path, "/test/file1.txt") == 0 &&
        entry->flags == 0 && entry->inode == 100) {
        printf("Test 3 (get entry): PASS\n");
        passed++;
    } else {
        printf("Test 3 (get entry): FAIL\n");
    }

    /* Test 4: Check validity */
    if (fd_is_valid(&table, fd1) && fd_is_valid(&table, fd2) && !fd_is_valid(&table, 999)) {
        printf("Test 4 (validity check): PASS\n");
        passed++;
    } else {
        printf("Test 4 (validity check): FAIL\n");
    }

    /* Test 5: Free fd and verify */
    int ret = fd_free(&table, fd2);
    if (ret == 0 && !fd_is_valid(&table, fd2)) {
        printf("Test 5 (free fd): PASS\n");
        passed++;
    } else {
        printf("Test 5 (free fd): FAIL\n");
    }

    /* Test 6: Reuse freed fd */
    int fd4 = fd_alloc(&table, "/test/file4.txt", 0, 103);
    if (fd4 == fd2) {
        printf("Test 6 (reuse freed fd): PASS\n");
        passed++;
    } else {
        printf("Test 6 (reuse freed fd): FAIL (got %d, expected %d)\n", fd4, fd2);
    }

    /* Test 7: Invalid fd operations */
    if (fd_free(&table, 999) == -1 && fd_get(&table, 999) == NULL) {
        printf("Test 7 (invalid fd ops): PASS\n");
        passed++;
    } else {
        printf("Test 7 (invalid fd ops): FAIL\n");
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

# Question 2: Basic Read/Write Operations
q02 = r'''# Basic Implementation Question 2: Read/Write with File Offset
**Type:** UNIT_TEST
**Difficulty:** Easy
**Topics:** File System API, read/write, File Offset
**Language:** C

**Task:**
Implement read and write operations that maintain file offset position.

```c
#include <stdint.h>
#include <stdbool.h>
#include <string.h>

#define BLOCK_SIZE 4096
#define MAX_FILE_SIZE (BLOCK_SIZE * 16)

typedef struct {
    uint8_t data[MAX_FILE_SIZE];
    size_t size;           /* Current file size */
    size_t offset;         /* Current read/write position */
    int flags;             /* O_RDONLY=0, O_WRONLY=1, O_RDWR=2 */
} file_handle_t;

/* Initialize file handle with empty file */
void file_init(file_handle_t *fh, int flags);

/* Read up to count bytes from file into buf.
 * Returns number of bytes read, 0 at EOF, -1 on error.
 * Updates offset after read.
 */
ssize_t file_read(file_handle_t *fh, void *buf, size_t count);

/* Write count bytes from buf to file.
 * Returns number of bytes written, -1 on error.
 * Extends file if writing past current size.
 * Updates offset after write.
 */
ssize_t file_write(file_handle_t *fh, const void *buf, size_t count);

/* Seek to position in file.
 * whence: 0=SEEK_SET, 1=SEEK_CUR, 2=SEEK_END
 * Returns new offset, -1 on error.
 */
off_t file_seek(file_handle_t *fh, off_t offset, int whence);

/* Get current file offset */
off_t file_tell(file_handle_t *fh);
```

**Test Harness:**
```c
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdbool.h>
#include <stdint.h>
#include <sys/types.h>

#define BLOCK_SIZE 4096
#define MAX_FILE_SIZE (BLOCK_SIZE * 16)

typedef struct {
    uint8_t data[MAX_FILE_SIZE];
    size_t size;
    size_t offset;
    int flags;
} file_handle_t;

__STUDENT_CODE__

int main() {
    int passed = 0;
    file_handle_t fh;
    char buf[256];

    /* Test 1: Write to empty file */
    file_init(&fh, 2);  /* O_RDWR */
    ssize_t written = file_write(&fh, "Hello, World!", 13);
    if (written == 13 && fh.size == 13 && file_tell(&fh) == 13) {
        printf("Test 1 (basic write): PASS\n");
        passed++;
    } else {
        printf("Test 1 (basic write): FAIL\n");
    }

    /* Test 2: Seek and read */
    file_seek(&fh, 0, 0);  /* SEEK_SET */
    ssize_t rd = file_read(&fh, buf, 13);
    buf[13] = '\0';
    if (rd == 13 && strcmp(buf, "Hello, World!") == 0) {
        printf("Test 2 (seek and read): PASS\n");
        passed++;
    } else {
        printf("Test 2 (seek and read): FAIL\n");
    }

    /* Test 3: Partial read */
    file_seek(&fh, 7, 0);
    rd = file_read(&fh, buf, 100);
    buf[rd] = '\0';
    if (rd == 6 && strcmp(buf, "World!") == 0) {
        printf("Test 3 (partial read): PASS\n");
        passed++;
    } else {
        printf("Test 3 (partial read): FAIL (rd=%zd, buf=%s)\n", rd, buf);
    }

    /* Test 4: SEEK_CUR */
    file_seek(&fh, 0, 0);
    file_seek(&fh, 5, 1);  /* SEEK_CUR */
    if (file_tell(&fh) == 5) {
        printf("Test 4 (SEEK_CUR): PASS\n");
        passed++;
    } else {
        printf("Test 4 (SEEK_CUR): FAIL\n");
    }

    /* Test 5: SEEK_END */
    off_t pos = file_seek(&fh, -3, 2);  /* SEEK_END */
    if (pos == 10) {
        printf("Test 5 (SEEK_END): PASS\n");
        passed++;
    } else {
        printf("Test 5 (SEEK_END): FAIL (pos=%ld)\n", (long)pos);
    }

    /* Test 6: Overwrite in middle */
    file_seek(&fh, 7, 0);
    file_write(&fh, "C!", 2);
    file_seek(&fh, 0, 0);
    file_read(&fh, buf, 20);
    buf[13] = '\0';
    if (strcmp(buf, "Hello, C!rld!") == 0) {
        printf("Test 6 (overwrite middle): PASS\n");
        passed++;
    } else {
        printf("Test 6 (overwrite middle): FAIL (buf=%s)\n", buf);
    }

    /* Test 7: Read-only file write fails */
    file_init(&fh, 0);  /* O_RDONLY */
    written = file_write(&fh, "test", 4);
    if (written == -1) {
        printf("Test 7 (read-only write): PASS\n");
        passed++;
    } else {
        printf("Test 7 (read-only write): FAIL\n");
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

# Question 3: Simple Inode Structure
q03 = r'''# Basic Implementation Question 3: Inode Operations
**Type:** UNIT_TEST
**Difficulty:** Medium
**Topics:** File System API, Inodes, Metadata
**Language:** C

**Task:**
Implement basic inode operations for file metadata management.

```c
#include <stdint.h>
#include <stdbool.h>
#include <time.h>

#define MAX_INODES 1024
#define DIRECT_BLOCKS 12

typedef struct {
    uint32_t mode;           /* File type and permissions */
    uint32_t uid;            /* Owner user ID */
    uint32_t gid;            /* Owner group ID */
    uint64_t size;           /* File size in bytes */
    time_t atime;            /* Last access time */
    time_t mtime;            /* Last modification time */
    time_t ctime;            /* Last status change time */
    uint32_t nlinks;         /* Number of hard links */
    uint32_t blocks[DIRECT_BLOCKS];  /* Direct block pointers */
    bool in_use;
} inode_t;

typedef struct {
    inode_t inodes[MAX_INODES];
    int num_used;
} inode_table_t;

/* Initialize inode table */
void inode_table_init(inode_table_t *table);

/* Allocate new inode, returns inode number or -1 if full */
int inode_alloc(inode_table_t *table, uint32_t mode);

/* Free inode, returns 0 on success, -1 on error */
int inode_free(inode_table_t *table, int inum);

/* Get inode by number, returns NULL if invalid */
inode_t* inode_get(inode_table_t *table, int inum);

/* Update inode access time */
void inode_touch_atime(inode_t *inode);

/* Update inode modification time (also updates ctime) */
void inode_touch_mtime(inode_t *inode);

/* Increment link count */
void inode_link(inode_t *inode);

/* Decrement link count, returns new count */
int inode_unlink(inode_t *inode);
```

**Test Harness:**
```c
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdbool.h>
#include <stdint.h>
#include <time.h>
#include <unistd.h>

#define MAX_INODES 1024
#define DIRECT_BLOCKS 12

typedef struct {
    uint32_t mode;
    uint32_t uid;
    uint32_t gid;
    uint64_t size;
    time_t atime;
    time_t mtime;
    time_t ctime;
    uint32_t nlinks;
    uint32_t blocks[DIRECT_BLOCKS];
    bool in_use;
} inode_t;

typedef struct {
    inode_t inodes[MAX_INODES];
    int num_used;
} inode_table_t;

__STUDENT_CODE__

int main() {
    int passed = 0;
    inode_table_t table;

    /* Test 1: Initialize and allocate inode */
    inode_table_init(&table);
    int inum1 = inode_alloc(&table, 0100644);  /* Regular file, rw-r--r-- */
    if (inum1 >= 0 && inum1 < MAX_INODES) {
        printf("Test 1 (alloc inode): PASS\n");
        passed++;
    } else {
        printf("Test 1 (alloc inode): FAIL\n");
    }

    /* Test 2: Get inode and verify mode */
    inode_t *inode = inode_get(&table, inum1);
    if (inode != NULL && inode->mode == 0100644 && inode->in_use) {
        printf("Test 2 (get inode): PASS\n");
        passed++;
    } else {
        printf("Test 2 (get inode): FAIL\n");
    }

    /* Test 3: Link count operations */
    inode_link(inode);
    inode_link(inode);
    if (inode->nlinks == 3) {  /* Initial 1 + 2 links */
        printf("Test 3 (link count): PASS\n");
        passed++;
    } else {
        printf("Test 3 (link count): FAIL (nlinks=%d)\n", inode->nlinks);
    }

    /* Test 4: Unlink and check count */
    int count = inode_unlink(inode);
    if (count == 2) {
        printf("Test 4 (unlink): PASS\n");
        passed++;
    } else {
        printf("Test 4 (unlink): FAIL\n");
    }

    /* Test 5: Touch modification time */
    time_t old_mtime = inode->mtime;
    sleep(1);
    inode_touch_mtime(inode);
    if (inode->mtime > old_mtime && inode->ctime >= inode->mtime) {
        printf("Test 5 (touch mtime): PASS\n");
        passed++;
    } else {
        printf("Test 5 (touch mtime): FAIL\n");
    }

    /* Test 6: Free inode */
    int ret = inode_free(&table, inum1);
    inode_t *freed = inode_get(&table, inum1);
    if (ret == 0 && (freed == NULL || !freed->in_use)) {
        printf("Test 6 (free inode): PASS\n");
        passed++;
    } else {
        printf("Test 6 (free inode): FAIL\n");
    }

    /* Test 7: Invalid inode number */
    if (inode_get(&table, -1) == NULL && inode_get(&table, MAX_INODES) == NULL) {
        printf("Test 7 (invalid inum): PASS\n");
        passed++;
    } else {
        printf("Test 7 (invalid inum): FAIL\n");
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

# Question 4: Directory Entry Management
q04 = r'''# Basic Implementation Question 4: Directory Entry Management
**Type:** UNIT_TEST
**Difficulty:** Medium
**Topics:** File System API, Directory Operations, Path Resolution
**Language:** C

**Task:**
Implement directory entry management for a simulated file system.

```c
#include <stdint.h>
#include <stdbool.h>
#include <string.h>

#define MAX_NAME_LEN 255
#define MAX_DIR_ENTRIES 128

typedef struct {
    char name[MAX_NAME_LEN + 1];
    uint32_t inode;
    uint8_t type;      /* 1=file, 2=directory */
    bool in_use;
} dir_entry_t;

typedef struct {
    dir_entry_t entries[MAX_DIR_ENTRIES];
    int count;
    uint32_t parent_inode;
} directory_t;

/* Initialize empty directory with parent inode */
void dir_init(directory_t *dir, uint32_t parent_inode);

/* Add entry to directory, returns 0 on success, -1 if exists or full */
int dir_add(directory_t *dir, const char *name, uint32_t inode, uint8_t type);

/* Remove entry by name, returns 0 on success, -1 if not found */
int dir_remove(directory_t *dir, const char *name);

/* Lookup entry by name, returns inode or -1 if not found */
int dir_lookup(directory_t *dir, const char *name);

/* Get entry type by name, returns type or 0 if not found */
uint8_t dir_get_type(directory_t *dir, const char *name);

/* Check if directory is empty (only . and ..) */
bool dir_is_empty(directory_t *dir);

/* Get number of entries (excluding . and ..) */
int dir_count(directory_t *dir);
```

**Test Harness:**
```c
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdbool.h>
#include <stdint.h>

#define MAX_NAME_LEN 255
#define MAX_DIR_ENTRIES 128

typedef struct {
    char name[MAX_NAME_LEN + 1];
    uint32_t inode;
    uint8_t type;
    bool in_use;
} dir_entry_t;

typedef struct {
    dir_entry_t entries[MAX_DIR_ENTRIES];
    int count;
    uint32_t parent_inode;
} directory_t;

__STUDENT_CODE__

int main() {
    int passed = 0;
    directory_t dir;

    /* Test 1: Initialize directory */
    dir_init(&dir, 1);  /* Parent inode = 1 */
    if (dir.parent_inode == 1 && dir_is_empty(&dir)) {
        printf("Test 1 (init directory): PASS\n");
        passed++;
    } else {
        printf("Test 1 (init directory): FAIL\n");
    }

    /* Test 2: Add file entry */
    int ret = dir_add(&dir, "file1.txt", 10, 1);
    if (ret == 0 && dir_lookup(&dir, "file1.txt") == 10) {
        printf("Test 2 (add file): PASS\n");
        passed++;
    } else {
        printf("Test 2 (add file): FAIL\n");
    }

    /* Test 3: Add directory entry */
    ret = dir_add(&dir, "subdir", 20, 2);
    if (ret == 0 && dir_get_type(&dir, "subdir") == 2) {
        printf("Test 3 (add directory): PASS\n");
        passed++;
    } else {
        printf("Test 3 (add directory): FAIL\n");
    }

    /* Test 4: Duplicate name fails */
    ret = dir_add(&dir, "file1.txt", 30, 1);
    if (ret == -1) {
        printf("Test 4 (duplicate name): PASS\n");
        passed++;
    } else {
        printf("Test 4 (duplicate name): FAIL\n");
    }

    /* Test 5: Entry count */
    dir_add(&dir, "file2.txt", 11, 1);
    if (dir_count(&dir) == 3 && !dir_is_empty(&dir)) {
        printf("Test 5 (entry count): PASS\n");
        passed++;
    } else {
        printf("Test 5 (entry count): FAIL (count=%d)\n", dir_count(&dir));
    }

    /* Test 6: Remove entry */
    ret = dir_remove(&dir, "file1.txt");
    if (ret == 0 && dir_lookup(&dir, "file1.txt") == -1 && dir_count(&dir) == 2) {
        printf("Test 6 (remove entry): PASS\n");
        passed++;
    } else {
        printf("Test 6 (remove entry): FAIL\n");
    }

    /* Test 7: Remove non-existent */
    ret = dir_remove(&dir, "nonexistent");
    if (ret == -1) {
        printf("Test 7 (remove non-existent): PASS\n");
        passed++;
    } else {
        printf("Test 7 (remove non-existent): FAIL\n");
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

# Question 5: Path Resolution
q05 = r'''# Basic Implementation Question 5: Path Resolution
**Type:** UNIT_TEST
**Difficulty:** Medium
**Topics:** File System API, Path Resolution, Directory Traversal
**Language:** C

**Task:**
Implement path parsing and resolution functions for a file system.

```c
#include <stdint.h>
#include <stdbool.h>
#include <string.h>

#define MAX_PATH 4096
#define MAX_NAME_LEN 255
#define MAX_PATH_COMPONENTS 64

typedef struct {
    char components[MAX_PATH_COMPONENTS][MAX_NAME_LEN + 1];
    int count;
    bool is_absolute;
} parsed_path_t;

/* Parse path into components.
 * Handles /foo/bar, foo/bar, ./foo, ../foo
 * Returns 0 on success, -1 on error.
 */
int path_parse(const char *path, parsed_path_t *result);

/* Get parent directory path from full path.
 * /foo/bar/baz -> /foo/bar
 * Returns 0 on success, -1 on error.
 */
int path_dirname(const char *path, char *parent, size_t parent_size);

/* Get base name from full path.
 * /foo/bar/baz -> baz
 * Returns 0 on success, -1 on error.
 */
int path_basename(const char *path, char *name, size_t name_size);

/* Join two paths.
 * /foo + bar -> /foo/bar
 * /foo/ + bar -> /foo/bar
 * Returns 0 on success, -1 on error.
 */
int path_join(const char *base, const char *name, char *result, size_t result_size);

/* Normalize path (remove . and .., collapse //)
 * /foo/./bar/../baz -> /foo/baz
 * Returns 0 on success, -1 on error.
 */
int path_normalize(const char *path, char *normalized, size_t size);
```

**Test Harness:**
```c
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdbool.h>
#include <stdint.h>

#define MAX_PATH 4096
#define MAX_NAME_LEN 255
#define MAX_PATH_COMPONENTS 64

typedef struct {
    char components[MAX_PATH_COMPONENTS][MAX_NAME_LEN + 1];
    int count;
    bool is_absolute;
} parsed_path_t;

__STUDENT_CODE__

int main() {
    int passed = 0;
    parsed_path_t parsed;
    char buf[MAX_PATH];

    /* Test 1: Parse absolute path */
    int ret = path_parse("/foo/bar/baz", &parsed);
    if (ret == 0 && parsed.is_absolute && parsed.count == 3 &&
        strcmp(parsed.components[0], "foo") == 0 &&
        strcmp(parsed.components[2], "baz") == 0) {
        printf("Test 1 (parse absolute): PASS\n");
        passed++;
    } else {
        printf("Test 1 (parse absolute): FAIL\n");
    }

    /* Test 2: Parse relative path */
    ret = path_parse("foo/bar", &parsed);
    if (ret == 0 && !parsed.is_absolute && parsed.count == 2) {
        printf("Test 2 (parse relative): PASS\n");
        passed++;
    } else {
        printf("Test 2 (parse relative): FAIL\n");
    }

    /* Test 3: Get dirname */
    ret = path_dirname("/foo/bar/baz.txt", buf, sizeof(buf));
    if (ret == 0 && strcmp(buf, "/foo/bar") == 0) {
        printf("Test 3 (dirname): PASS\n");
        passed++;
    } else {
        printf("Test 3 (dirname): FAIL (got: %s)\n", buf);
    }

    /* Test 4: Get basename */
    ret = path_basename("/foo/bar/baz.txt", buf, sizeof(buf));
    if (ret == 0 && strcmp(buf, "baz.txt") == 0) {
        printf("Test 4 (basename): PASS\n");
        passed++;
    } else {
        printf("Test 4 (basename): FAIL (got: %s)\n", buf);
    }

    /* Test 5: Join paths */
    ret = path_join("/foo/bar", "baz.txt", buf, sizeof(buf));
    if (ret == 0 && strcmp(buf, "/foo/bar/baz.txt") == 0) {
        printf("Test 5 (join paths): PASS\n");
        passed++;
    } else {
        printf("Test 5 (join paths): FAIL (got: %s)\n", buf);
    }

    /* Test 6: Normalize with . and .. */
    ret = path_normalize("/foo/./bar/../baz", buf, sizeof(buf));
    if (ret == 0 && strcmp(buf, "/foo/baz") == 0) {
        printf("Test 6 (normalize): PASS\n");
        passed++;
    } else {
        printf("Test 6 (normalize): FAIL (got: %s)\n", buf);
    }

    /* Test 7: Normalize double slashes */
    ret = path_normalize("/foo//bar///baz", buf, sizeof(buf));
    if (ret == 0 && strcmp(buf, "/foo/bar/baz") == 0) {
        printf("Test 7 (normalize slashes): PASS\n");
        passed++;
    } else {
        printf("Test 7 (normalize slashes): FAIL (got: %s)\n", buf);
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

# Question 6: File Permission Checking
q06 = r'''# Basic Implementation Question 6: File Permission Checking
**Type:** UNIT_TEST
**Difficulty:** Medium
**Topics:** File System API, Permissions, Access Control
**Language:** C

**Task:**
Implement UNIX-style file permission checking.

```c
#include <stdint.h>
#include <stdbool.h>

/* Permission bits */
#define PERM_READ    4
#define PERM_WRITE   2
#define PERM_EXEC    1

/* Access request flags */
#define F_OK  0  /* File exists */
#define R_OK  4  /* Read permission */
#define W_OK  2  /* Write permission */
#define X_OK  1  /* Execute permission */

typedef struct {
    uint32_t mode;      /* e.g., 0755 for rwxr-xr-x */
    uint32_t uid;       /* Owner user ID */
    uint32_t gid;       /* Owner group ID */
} file_perms_t;

typedef struct {
    uint32_t uid;       /* User ID */
    uint32_t gid;       /* Primary group ID */
    uint32_t *groups;   /* Supplementary groups */
    int ngroups;        /* Number of supplementary groups */
} user_creds_t;

/* Check if user has requested access to file.
 * Returns 0 if access granted, -1 if denied.
 */
int check_access(const file_perms_t *file, const user_creds_t *user, int access_mode);

/* Extract owner permissions from mode */
int get_owner_perms(uint32_t mode);

/* Extract group permissions from mode */
int get_group_perms(uint32_t mode);

/* Extract other permissions from mode */
int get_other_perms(uint32_t mode);

/* Check if user is owner of file */
bool is_owner(const file_perms_t *file, const user_creds_t *user);

/* Check if user is in file's group */
bool is_in_group(const file_perms_t *file, const user_creds_t *user);
```

**Test Harness:**
```c
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdbool.h>
#include <stdint.h>

#define PERM_READ    4
#define PERM_WRITE   2
#define PERM_EXEC    1

#define F_OK  0
#define R_OK  4
#define W_OK  2
#define X_OK  1

typedef struct {
    uint32_t mode;
    uint32_t uid;
    uint32_t gid;
} file_perms_t;

typedef struct {
    uint32_t uid;
    uint32_t gid;
    uint32_t *groups;
    int ngroups;
} user_creds_t;

__STUDENT_CODE__

int main() {
    int passed = 0;
    uint32_t supp_groups[] = {100, 200};

    file_perms_t file = {0755, 1000, 100};  /* rwxr-xr-x, owner=1000, group=100 */
    user_creds_t owner = {1000, 100, NULL, 0};
    user_creds_t group_member = {2000, 100, NULL, 0};
    user_creds_t other = {3000, 300, NULL, 0};
    user_creds_t supp_group = {4000, 400, supp_groups, 2};

    /* Test 1: Owner has full access */
    if (check_access(&file, &owner, R_OK | W_OK | X_OK) == 0) {
        printf("Test 1 (owner access): PASS\n");
        passed++;
    } else {
        printf("Test 1 (owner access): FAIL\n");
    }

    /* Test 2: Group member has r-x */
    if (check_access(&file, &group_member, R_OK | X_OK) == 0 &&
        check_access(&file, &group_member, W_OK) == -1) {
        printf("Test 2 (group access): PASS\n");
        passed++;
    } else {
        printf("Test 2 (group access): FAIL\n");
    }

    /* Test 3: Other has r-x */
    if (check_access(&file, &other, R_OK | X_OK) == 0 &&
        check_access(&file, &other, W_OK) == -1) {
        printf("Test 3 (other access): PASS\n");
        passed++;
    } else {
        printf("Test 3 (other access): FAIL\n");
    }

    /* Test 4: Permission extraction */
    if (get_owner_perms(0755) == 7 && get_group_perms(0755) == 5 && get_other_perms(0755) == 5) {
        printf("Test 4 (permission extraction): PASS\n");
        passed++;
    } else {
        printf("Test 4 (permission extraction): FAIL\n");
    }

    /* Test 5: Ownership check */
    if (is_owner(&file, &owner) && !is_owner(&file, &other)) {
        printf("Test 5 (ownership check): PASS\n");
        passed++;
    } else {
        printf("Test 5 (ownership check): FAIL\n");
    }

    /* Test 6: Group membership with supplementary groups */
    if (is_in_group(&file, &supp_group)) {
        printf("Test 6 (supplementary groups): PASS\n");
        passed++;
    } else {
        printf("Test 6 (supplementary groups): FAIL\n");
    }

    /* Test 7: File with no permissions for others (mode 0770) */
    file_perms_t restricted = {0770, 1000, 100};
    if (check_access(&restricted, &other, R_OK) == -1) {
        printf("Test 7 (no other perms): PASS\n");
        passed++;
    } else {
        printf("Test 7 (no other perms): FAIL\n");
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
    ('question_01.txt', q01),
    ('question_02.txt', q02),
    ('question_03.txt', q03),
    ('question_04.txt', q04),
    ('question_05.txt', q05),
    ('question_06.txt', q06),
]

for filename, content in questions:
    filepath = os.path.join(base_dir, filename)
    with open(filepath, 'w') as f:
        f.write(content)
    print(f"Created {filename}")

print("Done creating basic_implementation questions 1-6")
