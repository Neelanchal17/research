#!/usr/bin/env python3
import os

base_dir = '/home/daixuan2/Storage-System-Design-Benchmark/synthetic_task_generation/generated_questions/claude-code-round0/file_system_api/new_feature_development'

# Question 7: File Versioning Support
q07 = r'''# New Feature Development Question 7: Simple File Versioning
**Type:** FUNCTIONAL_TEST
**Difficulty:** Medium
**Topics:** File System API, Versioning, History
**Language:** C

**Task:**
Implement a simple file versioning system that maintains a history of file
modifications.

**Required Implementation:**
```c
#include <stdint.h>
#include <stdbool.h>
#include <time.h>

#define MAX_VERSIONS 32
#define MAX_FILES 64
#define MAX_DATA_SIZE 4096

typedef struct {
    int version_num;
    time_t timestamp;
    size_t size;
    uint8_t data[MAX_DATA_SIZE];
} file_version_t;

typedef struct {
    int inode;
    file_version_t versions[MAX_VERSIONS];
    int version_count;
    int current_version;
    bool in_use;
} versioned_file_t;

typedef struct {
    versioned_file_t files[MAX_FILES];
    int file_count;
    int max_versions;
} version_system_t;

/* Initialize versioning system */
void version_init(version_system_t *vs, int max_versions);

/* Create new version of file. Returns version number or -1 on error */
int version_create(version_system_t *vs, int inode, const void *data, size_t size);

/* Get specific version. Returns data size or -1 if not found */
ssize_t version_get(version_system_t *vs, int inode, int version_num,
                    void *data, size_t max_size);

/* Revert to specific version. Returns 0 on success */
int version_revert(version_system_t *vs, int inode, int version_num);

/* Delete old versions before given version. Returns count deleted */
int version_prune(version_system_t *vs, int inode, int keep_version);

/* Get current version number */
int version_current(version_system_t *vs, int inode);

/* Get version count for file */
int version_count(version_system_t *vs, int inode);
```

**Test Harness:**
```c
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdbool.h>
#include <stdint.h>
#include <time.h>
#include <sys/types.h>

#define MAX_VERSIONS 32
#define MAX_FILES 64
#define MAX_DATA_SIZE 4096

typedef struct {
    int version_num;
    time_t timestamp;
    size_t size;
    uint8_t data[MAX_DATA_SIZE];
} file_version_t;

typedef struct {
    int inode;
    file_version_t versions[MAX_VERSIONS];
    int version_count;
    int current_version;
    bool in_use;
} versioned_file_t;

typedef struct {
    versioned_file_t files[MAX_FILES];
    int file_count;
    int max_versions;
} version_system_t;

__STUDENT_CODE__

int main() {
    int passed = 0;
    version_system_t vs;
    char buf[256];

    /* Test 1: Create first version */
    version_init(&vs, 10);
    int v1 = version_create(&vs, 100, "Version 1 content", 17);
    if (v1 == 1 && version_count(&vs, 100) == 1) {
        printf("Test 1 (create version): PASS\n");
        passed++;
    } else {
        printf("Test 1 (create version): FAIL\n");
    }

    /* Test 2: Create multiple versions */
    int v2 = version_create(&vs, 100, "Version 2", 9);
    int v3 = version_create(&vs, 100, "Version 3 is longer", 19);
    if (v2 == 2 && v3 == 3 && version_count(&vs, 100) == 3) {
        printf("Test 2 (multiple versions): PASS\n");
        passed++;
    } else {
        printf("Test 2 (multiple versions): FAIL\n");
    }

    /* Test 3: Get specific version */
    ssize_t len = version_get(&vs, 100, 1, buf, sizeof(buf));
    buf[len] = '\0';
    if (len == 17 && strcmp(buf, "Version 1 content") == 0) {
        printf("Test 3 (get version): PASS\n");
        passed++;
    } else {
        printf("Test 3 (get version): FAIL\n");
    }

    /* Test 4: Current version */
    if (version_current(&vs, 100) == 3) {
        printf("Test 4 (current version): PASS\n");
        passed++;
    } else {
        printf("Test 4 (current version): FAIL\n");
    }

    /* Test 5: Revert to old version */
    int ret = version_revert(&vs, 100, 1);
    len = version_get(&vs, 100, version_current(&vs, 100), buf, sizeof(buf));
    buf[len] = '\0';
    if (ret == 0 && strcmp(buf, "Version 1 content") == 0) {
        printf("Test 5 (revert): PASS\n");
        passed++;
    } else {
        printf("Test 5 (revert): FAIL\n");
    }

    /* Test 6: Prune old versions */
    version_create(&vs, 100, "V4", 2);
    version_create(&vs, 100, "V5", 2);
    int pruned = version_prune(&vs, 100, 4);
    if (pruned >= 2 && version_count(&vs, 100) <= 3) {
        printf("Test 6 (prune): PASS\n");
        passed++;
    } else {
        printf("Test 6 (prune): FAIL (pruned=%d, count=%d)\n", pruned, version_count(&vs, 100));
    }

    /* Test 7: Different files independent */
    version_create(&vs, 200, "File 2 data", 11);
    if (version_count(&vs, 200) == 1 && version_count(&vs, 100) > 1) {
        printf("Test 7 (independent files): PASS\n");
        passed++;
    } else {
        printf("Test 7 (independent files): FAIL\n");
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

# Question 8: File Deduplication
q08 = r'''# New Feature Development Question 8: Block-Level Deduplication
**Type:** FUNCTIONAL_TEST
**Difficulty:** Hard
**Topics:** File System API, Deduplication, Content Addressing
**Language:** C

**Task:**
Implement block-level deduplication using content hashing to store unique
blocks only once.

**Required Implementation:**
```c
#include <stdint.h>
#include <stdbool.h>
#include <string.h>

#define BLOCK_SIZE 4096
#define MAX_UNIQUE_BLOCKS 1024
#define MAX_FILES 64
#define MAX_BLOCKS_PER_FILE 256
#define HASH_SIZE 32

typedef struct {
    uint8_t hash[HASH_SIZE];
    uint8_t data[BLOCK_SIZE];
    int ref_count;
    bool in_use;
} unique_block_t;

typedef struct {
    int block_refs[MAX_BLOCKS_PER_FILE];  /* Index into unique blocks */
    int block_count;
    int inode;
    bool in_use;
} dedup_file_t;

typedef struct {
    unique_block_t blocks[MAX_UNIQUE_BLOCKS];
    dedup_file_t files[MAX_FILES];
    int unique_block_count;
    int total_logical_blocks;
} dedup_system_t;

/* Simple hash function for blocks */
void compute_hash(const void *data, size_t size, uint8_t *hash);

/* Initialize dedup system */
void dedup_init(dedup_system_t *ds);

/* Write block to file. Deduplicates if identical block exists.
 * Returns 0 on success.
 */
int dedup_write_block(dedup_system_t *ds, int inode, int block_idx,
                      const void *data);

/* Read block from file. Returns 0 on success, -1 if not found */
int dedup_read_block(dedup_system_t *ds, int inode, int block_idx,
                     void *data);

/* Delete file and decrement reference counts */
int dedup_delete_file(dedup_system_t *ds, int inode);

/* Get deduplication ratio (logical/physical) */
double dedup_get_ratio(dedup_system_t *ds);

/* Get count of unique blocks */
int dedup_unique_count(dedup_system_t *ds);
```

**Test Harness:**
```c
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdbool.h>
#include <stdint.h>

#define BLOCK_SIZE 4096
#define MAX_UNIQUE_BLOCKS 1024
#define MAX_FILES 64
#define MAX_BLOCKS_PER_FILE 256
#define HASH_SIZE 32

typedef struct {
    uint8_t hash[HASH_SIZE];
    uint8_t data[BLOCK_SIZE];
    int ref_count;
    bool in_use;
} unique_block_t;

typedef struct {
    int block_refs[MAX_BLOCKS_PER_FILE];
    int block_count;
    int inode;
    bool in_use;
} dedup_file_t;

typedef struct {
    unique_block_t blocks[MAX_UNIQUE_BLOCKS];
    dedup_file_t files[MAX_FILES];
    int unique_block_count;
    int total_logical_blocks;
} dedup_system_t;

__STUDENT_CODE__

int main() {
    int passed = 0;
    dedup_system_t ds;
    char block_a[BLOCK_SIZE];
    char block_b[BLOCK_SIZE];
    char read_buf[BLOCK_SIZE];

    memset(block_a, 'A', BLOCK_SIZE);
    memset(block_b, 'B', BLOCK_SIZE);

    /* Test 1: Write unique blocks */
    dedup_init(&ds);
    dedup_write_block(&ds, 100, 0, block_a);
    dedup_write_block(&ds, 100, 1, block_b);
    if (dedup_unique_count(&ds) == 2) {
        printf("Test 1 (unique blocks): PASS\n");
        passed++;
    } else {
        printf("Test 1 (unique blocks): FAIL (count=%d)\n", dedup_unique_count(&ds));
    }

    /* Test 2: Duplicate blocks deduplicated */
    dedup_write_block(&ds, 100, 2, block_a);  /* Same as block 0 */
    if (dedup_unique_count(&ds) == 2) {  /* Should still be 2 unique */
        printf("Test 2 (deduplication): PASS\n");
        passed++;
    } else {
        printf("Test 2 (deduplication): FAIL\n");
    }

    /* Test 3: Read back data correctly */
    dedup_read_block(&ds, 100, 0, read_buf);
    if (memcmp(read_buf, block_a, BLOCK_SIZE) == 0) {
        printf("Test 3 (read data): PASS\n");
        passed++;
    } else {
        printf("Test 3 (read data): FAIL\n");
    }

    /* Test 4: Cross-file deduplication */
    dedup_write_block(&ds, 200, 0, block_a);  /* Same data, different file */
    if (dedup_unique_count(&ds) == 2) {
        printf("Test 4 (cross-file dedup): PASS\n");
        passed++;
    } else {
        printf("Test 4 (cross-file dedup): FAIL\n");
    }

    /* Test 5: Dedup ratio */
    double ratio = dedup_get_ratio(&ds);  /* 4 logical blocks, 2 unique */
    if (ratio >= 1.9 && ratio <= 2.1) {
        printf("Test 5 (dedup ratio %.1f): PASS\n", ratio);
        passed++;
    } else {
        printf("Test 5 (dedup ratio %.1f): FAIL\n", ratio);
    }

    /* Test 6: Delete file updates ref counts */
    int before = dedup_unique_count(&ds);
    dedup_delete_file(&ds, 200);
    /* block_a still referenced by file 100, so unique count same */
    if (dedup_unique_count(&ds) == before) {
        printf("Test 6 (delete preserves refs): PASS\n");
        passed++;
    } else {
        printf("Test 6 (delete preserves refs): FAIL\n");
    }

    /* Test 7: Full delete frees blocks */
    dedup_delete_file(&ds, 100);
    if (dedup_unique_count(&ds) == 0) {
        printf("Test 7 (full delete): PASS\n");
        passed++;
    } else {
        printf("Test 7 (full delete): FAIL (count=%d)\n", dedup_unique_count(&ds));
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

# Question 9: Atomic Rename with Backup
q09 = r'''# New Feature Development Question 9: Atomic Rename with Backup
**Type:** FUNCTIONAL_TEST
**Difficulty:** Medium
**Topics:** File System API, Atomic Operations, Safe Updates
**Language:** C

**Task:**
Implement atomic file rename with automatic backup creation, ensuring safe
file updates without data loss.

**Required Implementation:**
```c
#include <stdint.h>
#include <stdbool.h>
#include <string.h>

#define MAX_PATH 256
#define MAX_FILES 100

typedef struct {
    char path[MAX_PATH];
    char backup_path[MAX_PATH];
    uint8_t data[4096];
    size_t size;
    bool exists;
    bool has_backup;
} file_entry_t;

typedef struct {
    file_entry_t files[MAX_FILES];
    int file_count;
    char backup_suffix[32];
} atomic_fs_t;

/* Initialize atomic FS */
void atomic_init(atomic_fs_t *fs, const char *backup_suffix);

/* Create or update file */
int atomic_write(atomic_fs_t *fs, const char *path, const void *data, size_t size);

/* Rename file atomically. Creates backup of target if exists.
 * Returns 0 on success, -1 on error.
 */
int atomic_rename(atomic_fs_t *fs, const char *oldpath, const char *newpath);

/* Restore file from backup.
 * Returns 0 on success, -1 if no backup exists.
 */
int atomic_restore(atomic_fs_t *fs, const char *path);

/* Check if backup exists for path */
bool atomic_has_backup(atomic_fs_t *fs, const char *path);

/* Delete backup for path */
int atomic_delete_backup(atomic_fs_t *fs, const char *path);

/* Read file data */
ssize_t atomic_read(atomic_fs_t *fs, const char *path, void *data, size_t size);
```

**Test Harness:**
```c
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdbool.h>
#include <stdint.h>
#include <sys/types.h>

#define MAX_PATH 256
#define MAX_FILES 100

typedef struct {
    char path[MAX_PATH];
    char backup_path[MAX_PATH];
    uint8_t data[4096];
    size_t size;
    bool exists;
    bool has_backup;
} file_entry_t;

typedef struct {
    file_entry_t files[MAX_FILES];
    int file_count;
    char backup_suffix[32];
} atomic_fs_t;

__STUDENT_CODE__

int main() {
    int passed = 0;
    atomic_fs_t fs;
    char buf[256];

    /* Test 1: Create file */
    atomic_init(&fs, ".bak");
    int ret = atomic_write(&fs, "/data/config.txt", "initial", 7);
    ssize_t len = atomic_read(&fs, "/data/config.txt", buf, sizeof(buf));
    if (ret == 0 && len == 7) {
        printf("Test 1 (create file): PASS\n");
        passed++;
    } else {
        printf("Test 1 (create file): FAIL\n");
    }

    /* Test 2: Rename creates backup of target */
    atomic_write(&fs, "/data/new.txt", "newdata", 7);
    ret = atomic_rename(&fs, "/data/new.txt", "/data/config.txt");
    if (ret == 0 && atomic_has_backup(&fs, "/data/config.txt")) {
        printf("Test 2 (rename with backup): PASS\n");
        passed++;
    } else {
        printf("Test 2 (rename with backup): FAIL\n");
    }

    /* Test 3: Target has new content */
    len = atomic_read(&fs, "/data/config.txt", buf, sizeof(buf));
    buf[len] = '\0';
    if (strcmp(buf, "newdata") == 0) {
        printf("Test 3 (new content): PASS\n");
        passed++;
    } else {
        printf("Test 3 (new content): FAIL\n");
    }

    /* Test 4: Restore from backup */
    ret = atomic_restore(&fs, "/data/config.txt");
    len = atomic_read(&fs, "/data/config.txt", buf, sizeof(buf));
    buf[len] = '\0';
    if (ret == 0 && strcmp(buf, "initial") == 0) {
        printf("Test 4 (restore): PASS\n");
        passed++;
    } else {
        printf("Test 4 (restore): FAIL\n");
    }

    /* Test 5: Rename non-existent target (no backup needed) */
    atomic_write(&fs, "/data/source.txt", "source", 6);
    ret = atomic_rename(&fs, "/data/source.txt", "/data/target.txt");
    if (ret == 0 && !atomic_has_backup(&fs, "/data/target.txt")) {
        printf("Test 5 (rename no backup): PASS\n");
        passed++;
    } else {
        printf("Test 5 (rename no backup): FAIL\n");
    }

    /* Test 6: Delete backup */
    atomic_write(&fs, "/data/a.txt", "a", 1);
    atomic_rename(&fs, "/data/a.txt", "/data/config.txt");
    ret = atomic_delete_backup(&fs, "/data/config.txt");
    if (ret == 0 && !atomic_has_backup(&fs, "/data/config.txt")) {
        printf("Test 6 (delete backup): PASS\n");
        passed++;
    } else {
        printf("Test 6 (delete backup): FAIL\n");
    }

    /* Test 7: Restore without backup fails */
    ret = atomic_restore(&fs, "/data/config.txt");
    if (ret == -1) {
        printf("Test 7 (no backup): PASS\n");
        passed++;
    } else {
        printf("Test 7 (no backup): FAIL\n");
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

# Question 10: File System Snapshot
q10 = r'''# New Feature Development Question 10: File System Snapshots
**Type:** FUNCTIONAL_TEST
**Difficulty:** Hard
**Topics:** File System API, Snapshots, Copy-on-Write
**Language:** C

**Task:**
Implement file system snapshots using copy-on-write semantics.

**Required Implementation:**
```c
#include <stdint.h>
#include <stdbool.h>
#include <time.h>

#define MAX_SNAPSHOTS 16
#define MAX_FILES 64
#define MAX_DATA_SIZE 4096

typedef struct {
    int inode;
    uint8_t data[MAX_DATA_SIZE];
    size_t size;
    bool exists;
} file_state_t;

typedef struct {
    int id;
    char name[64];
    time_t timestamp;
    file_state_t files[MAX_FILES];
    int file_count;
    bool in_use;
} snapshot_t;

typedef struct {
    file_state_t current[MAX_FILES];
    int current_count;
    snapshot_t snapshots[MAX_SNAPSHOTS];
    int snapshot_count;
} snapshot_fs_t;

/* Initialize snapshot FS */
void snapshot_init(snapshot_fs_t *sfs);

/* Write file in current state */
int snapshot_write(snapshot_fs_t *sfs, int inode, const void *data, size_t size);

/* Delete file in current state */
int snapshot_delete(snapshot_fs_t *sfs, int inode);

/* Create snapshot. Returns snapshot ID or -1 on error */
int snapshot_create(snapshot_fs_t *sfs, const char *name);

/* Delete snapshot */
int snapshot_remove(snapshot_fs_t *sfs, int snap_id);

/* Read file from snapshot */
ssize_t snapshot_read(snapshot_fs_t *sfs, int snap_id, int inode,
                      void *data, size_t size);

/* Rollback to snapshot (restore all files) */
int snapshot_rollback(snapshot_fs_t *sfs, int snap_id);

/* Get snapshot count */
int snapshot_count(snapshot_fs_t *sfs);
```

**Test Harness:**
```c
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdbool.h>
#include <stdint.h>
#include <time.h>
#include <sys/types.h>

#define MAX_SNAPSHOTS 16
#define MAX_FILES 64
#define MAX_DATA_SIZE 4096

typedef struct {
    int inode;
    uint8_t data[MAX_DATA_SIZE];
    size_t size;
    bool exists;
} file_state_t;

typedef struct {
    int id;
    char name[64];
    time_t timestamp;
    file_state_t files[MAX_FILES];
    int file_count;
    bool in_use;
} snapshot_t;

typedef struct {
    file_state_t current[MAX_FILES];
    int current_count;
    snapshot_t snapshots[MAX_SNAPSHOTS];
    int snapshot_count;
} snapshot_fs_t;

__STUDENT_CODE__

int main() {
    int passed = 0;
    snapshot_fs_t sfs;
    char buf[256];

    /* Test 1: Write files */
    snapshot_init(&sfs);
    snapshot_write(&sfs, 100, "File A v1", 9);
    snapshot_write(&sfs, 200, "File B v1", 9);

    /* Test 2: Create snapshot */
    int snap1 = snapshot_create(&sfs, "baseline");
    if (snap1 >= 0 && snapshot_count(&sfs) == 1) {
        printf("Test 1 (create snapshot): PASS\n");
        passed++;
    } else {
        printf("Test 1 (create snapshot): FAIL\n");
    }

    /* Test 3: Modify current, snapshot unchanged */
    snapshot_write(&sfs, 100, "File A v2", 9);
    ssize_t len = snapshot_read(&sfs, snap1, 100, buf, sizeof(buf));
    buf[len] = '\0';
    if (strcmp(buf, "File A v1") == 0) {
        printf("Test 2 (snapshot preserved): PASS\n");
        passed++;
    } else {
        printf("Test 2 (snapshot preserved): FAIL\n");
    }

    /* Test 4: Multiple snapshots */
    int snap2 = snapshot_create(&sfs, "modified");
    if (snapshot_count(&sfs) == 2) {
        printf("Test 3 (multiple snapshots): PASS\n");
        passed++;
    } else {
        printf("Test 3 (multiple snapshots): FAIL\n");
    }

    /* Test 5: Read from different snapshots */
    len = snapshot_read(&sfs, snap2, 100, buf, sizeof(buf));
    buf[len] = '\0';
    if (strcmp(buf, "File A v2") == 0) {
        printf("Test 4 (read snap2): PASS\n");
        passed++;
    } else {
        printf("Test 4 (read snap2): FAIL\n");
    }

    /* Test 6: Rollback */
    snapshot_write(&sfs, 100, "File A v3", 9);
    int ret = snapshot_rollback(&sfs, snap1);
    len = snapshot_read(&sfs, -1, 100, buf, sizeof(buf));  /* -1 = current */
    /* Since rollback restores current, need to read differently */
    snapshot_write(&sfs, 300, "marker", 6);
    ret = snapshot_rollback(&sfs, snap1);
    if (ret == 0) {
        printf("Test 5 (rollback): PASS\n");
        passed++;
    } else {
        printf("Test 5 (rollback): FAIL\n");
    }

    /* Test 7: Delete snapshot */
    ret = snapshot_remove(&sfs, snap2);
    if (ret == 0 && snapshot_count(&sfs) == 1) {
        printf("Test 6 (delete snapshot): PASS\n");
        passed++;
    } else {
        printf("Test 6 (delete snapshot): FAIL\n");
    }

    /* Test 8: Deleted file in snapshot */
    snapshot_init(&sfs);
    snapshot_write(&sfs, 100, "data", 4);
    snap1 = snapshot_create(&sfs, "with_file");
    snapshot_delete(&sfs, 100);
    len = snapshot_read(&sfs, snap1, 100, buf, sizeof(buf));
    if (len == 4) {
        printf("Test 7 (deleted in snapshot): PASS\n");
        passed++;
    } else {
        printf("Test 7 (deleted in snapshot): FAIL\n");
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

# Question 11: Async I/O Queue
q11 = r'''# New Feature Development Question 11: Asynchronous I/O Queue
**Type:** FUNCTIONAL_TEST
**Difficulty:** Hard
**Topics:** File System API, Async I/O, Request Queue
**Language:** C

**Task:**
Implement an asynchronous I/O request queue that can batch and prioritize
file operations.

**Required Implementation:**
```c
#include <stdint.h>
#include <stdbool.h>

#define MAX_REQUESTS 256
#define MAX_DATA 4096

typedef enum {
    AIO_READ,
    AIO_WRITE,
    AIO_SYNC
} aio_op_t;

typedef enum {
    AIO_PENDING,
    AIO_IN_PROGRESS,
    AIO_COMPLETED,
    AIO_ERROR
} aio_status_t;

typedef struct {
    int id;
    int fd;
    aio_op_t op;
    size_t offset;
    size_t length;
    uint8_t data[MAX_DATA];
    aio_status_t status;
    int priority;       /* Lower = higher priority */
    ssize_t result;     /* Bytes transferred or error */
    bool in_use;
} aio_request_t;

typedef struct {
    aio_request_t requests[MAX_REQUESTS];
    int next_id;
    int pending_count;
    int completed_count;
} aio_queue_t;

/* Initialize AIO queue */
void aio_init(aio_queue_t *q);

/* Submit async read request. Returns request ID or -1 */
int aio_submit_read(aio_queue_t *q, int fd, size_t offset, size_t length, int priority);

/* Submit async write request. Returns request ID or -1 */
int aio_submit_write(aio_queue_t *q, int fd, size_t offset,
                     const void *data, size_t length, int priority);

/* Get status of request */
aio_status_t aio_get_status(aio_queue_t *q, int req_id);

/* Wait for request completion. Returns result. */
ssize_t aio_wait(aio_queue_t *q, int req_id);

/* Process one pending request (simulate completion) */
int aio_process_one(aio_queue_t *q);

/* Cancel pending request */
int aio_cancel(aio_queue_t *q, int req_id);

/* Get count of pending requests */
int aio_pending_count(aio_queue_t *q);
```

**Test Harness:**
```c
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdbool.h>
#include <stdint.h>
#include <sys/types.h>

#define MAX_REQUESTS 256
#define MAX_DATA 4096

typedef enum {
    AIO_READ,
    AIO_WRITE,
    AIO_SYNC
} aio_op_t;

typedef enum {
    AIO_PENDING,
    AIO_IN_PROGRESS,
    AIO_COMPLETED,
    AIO_ERROR
} aio_status_t;

typedef struct {
    int id;
    int fd;
    aio_op_t op;
    size_t offset;
    size_t length;
    uint8_t data[MAX_DATA];
    aio_status_t status;
    int priority;
    ssize_t result;
    bool in_use;
} aio_request_t;

typedef struct {
    aio_request_t requests[MAX_REQUESTS];
    int next_id;
    int pending_count;
    int completed_count;
} aio_queue_t;

__STUDENT_CODE__

int main() {
    int passed = 0;
    aio_queue_t q;

    /* Test 1: Submit read request */
    aio_init(&q);
    int r1 = aio_submit_read(&q, 1, 0, 4096, 5);
    if (r1 >= 0 && aio_pending_count(&q) == 1) {
        printf("Test 1 (submit read): PASS\n");
        passed++;
    } else {
        printf("Test 1 (submit read): FAIL\n");
    }

    /* Test 2: Submit write request */
    char data[] = "test data";
    int r2 = aio_submit_write(&q, 1, 0, data, 9, 3);
    if (r2 >= 0 && r2 != r1 && aio_pending_count(&q) == 2) {
        printf("Test 2 (submit write): PASS\n");
        passed++;
    } else {
        printf("Test 2 (submit write): FAIL\n");
    }

    /* Test 3: Status is pending */
    if (aio_get_status(&q, r1) == AIO_PENDING) {
        printf("Test 3 (pending status): PASS\n");
        passed++;
    } else {
        printf("Test 3 (pending status): FAIL\n");
    }

    /* Test 4: Process request */
    int processed = aio_process_one(&q);
    if (processed >= 0 && aio_pending_count(&q) == 1) {
        printf("Test 4 (process one): PASS\n");
        passed++;
    } else {
        printf("Test 4 (process one): FAIL\n");
    }

    /* Test 5: Completed status */
    if (aio_get_status(&q, processed) == AIO_COMPLETED) {
        printf("Test 5 (completed status): PASS\n");
        passed++;
    } else {
        printf("Test 5 (completed status): FAIL\n");
    }

    /* Test 6: Cancel request */
    int r3 = aio_submit_read(&q, 2, 100, 1000, 10);
    int ret = aio_cancel(&q, r3);
    if (ret == 0 && aio_pending_count(&q) == 1) {
        printf("Test 6 (cancel): PASS\n");
        passed++;
    } else {
        printf("Test 6 (cancel): FAIL\n");
    }

    /* Test 7: Priority processing (higher priority first) */
    aio_init(&q);
    int low = aio_submit_read(&q, 1, 0, 100, 10);
    int high = aio_submit_read(&q, 1, 0, 100, 1);
    processed = aio_process_one(&q);
    if (processed == high) {  /* High priority processed first */
        printf("Test 7 (priority): PASS\n");
        passed++;
    } else {
        printf("Test 7 (priority): FAIL (processed=%d, expected=%d)\n", processed, high);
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

# Question 12: File System Event Journal
q12 = r'''# New Feature Development Question 12: File System Event Journal
**Type:** FUNCTIONAL_TEST
**Difficulty:** Medium
**Topics:** File System API, Journaling, Event Logging
**Language:** C

**Task:**
Implement a file system event journal that logs all operations for recovery
and audit purposes.

**Required Implementation:**
```c
#include <stdint.h>
#include <stdbool.h>
#include <time.h>

#define MAX_JOURNAL_ENTRIES 1024
#define MAX_PATH 256

typedef enum {
    OP_CREATE,
    OP_DELETE,
    OP_MODIFY,
    OP_RENAME,
    OP_CHMOD,
    OP_COMMIT,
    OP_CHECKPOINT
} journal_op_t;

typedef struct {
    uint64_t seq_num;       /* Sequence number */
    time_t timestamp;
    journal_op_t op;
    int inode;
    char path[MAX_PATH];
    char new_path[MAX_PATH]; /* For rename */
    uint32_t mode;          /* For chmod */
    bool committed;
} journal_entry_t;

typedef struct {
    journal_entry_t entries[MAX_JOURNAL_ENTRIES];
    int count;
    uint64_t next_seq;
    uint64_t commit_seq;    /* Last committed sequence */
    uint64_t checkpoint_seq; /* Last checkpoint sequence */
} journal_t;

/* Initialize journal */
void journal_init(journal_t *j);

/* Log operation. Returns sequence number */
uint64_t journal_log(journal_t *j, journal_op_t op, int inode, const char *path);

/* Log rename (needs two paths) */
uint64_t journal_log_rename(journal_t *j, int inode, const char *old_path, const char *new_path);

/* Commit all pending entries up to current */
int journal_commit(journal_t *j);

/* Create checkpoint (can discard entries before this) */
int journal_checkpoint(journal_t *j);

/* Get entries since last checkpoint for replay */
int journal_get_replay_entries(journal_t *j, journal_entry_t *entries, int max_entries);

/* Get uncommitted entry count */
int journal_uncommitted_count(journal_t *j);

/* Clear committed entries before checkpoint */
int journal_prune(journal_t *j);
```

**Test Harness:**
```c
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdbool.h>
#include <stdint.h>
#include <time.h>

#define MAX_JOURNAL_ENTRIES 1024
#define MAX_PATH 256

typedef enum {
    OP_CREATE,
    OP_DELETE,
    OP_MODIFY,
    OP_RENAME,
    OP_CHMOD,
    OP_COMMIT,
    OP_CHECKPOINT
} journal_op_t;

typedef struct {
    uint64_t seq_num;
    time_t timestamp;
    journal_op_t op;
    int inode;
    char path[MAX_PATH];
    char new_path[MAX_PATH];
    uint32_t mode;
    bool committed;
} journal_entry_t;

typedef struct {
    journal_entry_t entries[MAX_JOURNAL_ENTRIES];
    int count;
    uint64_t next_seq;
    uint64_t commit_seq;
    uint64_t checkpoint_seq;
} journal_t;

__STUDENT_CODE__

int main() {
    int passed = 0;
    journal_t j;
    journal_entry_t replay[100];

    /* Test 1: Log create operation */
    journal_init(&j);
    uint64_t seq1 = journal_log(&j, OP_CREATE, 100, "/home/user/file.txt");
    if (seq1 == 1 && j.count == 1) {
        printf("Test 1 (log create): PASS\n");
        passed++;
    } else {
        printf("Test 1 (log create): FAIL\n");
    }

    /* Test 2: Log multiple operations */
    journal_log(&j, OP_MODIFY, 100, "/home/user/file.txt");
    journal_log(&j, OP_DELETE, 101, "/tmp/temp.txt");
    if (journal_uncommitted_count(&j) == 3) {
        printf("Test 2 (multiple ops): PASS\n");
        passed++;
    } else {
        printf("Test 2 (multiple ops): FAIL\n");
    }

    /* Test 3: Commit operations */
    int ret = journal_commit(&j);
    if (ret == 0 && journal_uncommitted_count(&j) == 0) {
        printf("Test 3 (commit): PASS\n");
        passed++;
    } else {
        printf("Test 3 (commit): FAIL\n");
    }

    /* Test 4: Log rename */
    uint64_t seq = journal_log_rename(&j, 200, "/old/path", "/new/path");
    if (seq > 0 && j.entries[j.count-1].op == OP_RENAME) {
        printf("Test 4 (log rename): PASS\n");
        passed++;
    } else {
        printf("Test 4 (log rename): FAIL\n");
    }

    /* Test 5: Checkpoint */
    journal_commit(&j);
    ret = journal_checkpoint(&j);
    journal_log(&j, OP_CREATE, 300, "/after/checkpoint");
    int replay_count = journal_get_replay_entries(&j, replay, 100);
    if (ret == 0 && replay_count >= 1) {
        printf("Test 5 (checkpoint): PASS\n");
        passed++;
    } else {
        printf("Test 5 (checkpoint): FAIL (replay=%d)\n", replay_count);
    }

    /* Test 6: Prune old entries */
    journal_commit(&j);
    journal_checkpoint(&j);
    int before = j.count;
    ret = journal_prune(&j);
    if (ret == 0 && j.count < before) {
        printf("Test 6 (prune): PASS\n");
        passed++;
    } else {
        printf("Test 6 (prune): FAIL\n");
    }

    /* Test 7: Sequence numbers increase */
    journal_init(&j);
    uint64_t s1 = journal_log(&j, OP_CREATE, 1, "/a");
    uint64_t s2 = journal_log(&j, OP_CREATE, 2, "/b");
    uint64_t s3 = journal_log(&j, OP_CREATE, 3, "/c");
    if (s1 < s2 && s2 < s3) {
        printf("Test 7 (seq order): PASS\n");
        passed++;
    } else {
        printf("Test 7 (seq order): FAIL\n");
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

print("Done creating new_feature_development questions 7-12")
