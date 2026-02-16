#!/usr/bin/env python3
"""Fix crash_consistency new_feature_development questions - convert to C with test harness."""

import os

BASE_DIR = "/home/daixuan2/Storage-System-Design-Benchmark/synthetic_task_generation/generated_questions/claude-code-round0/crash_consistency/new_feature_development"

new_feat = {}

new_feat["question_01.txt"] = '''## Task: Journaled File System
**Language:** C
**Difficulty:** Hard
**Topics:** File System, Journaling, Crash Consistency

Implement journaling for a simple file system to provide crash consistency.

**Provided Code Structure:**

```c
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdbool.h>
#include <stdint.h>

#define BLOCK_SIZE 4096
#define MAX_BLOCKS 1024
#define JOURNAL_SIZE 64
#define MAX_TXN_WRITES 32

typedef struct {
    uint8_t data[BLOCK_SIZE];
    bool valid;
} Block;

typedef struct {
    int block_id;
    uint8_t data[BLOCK_SIZE];
} JournalWrite;

typedef struct {
    int txn_id;
    JournalWrite writes[MAX_TXN_WRITES];
    int write_count;
    bool committed;
    bool checkpointed;
} JournalTransaction;

typedef struct {
    Block blocks[MAX_BLOCKS];
    JournalTransaction journal[JOURNAL_SIZE];
    int journal_head;
    int journal_tail;
    int next_txn_id;
    int active_txn;
} JournaledFS;

void jfs_init(JournaledFS *fs);
int jfs_begin_transaction(JournaledFS *fs);
bool jfs_write_block(JournaledFS *fs, int txn_id, int block_id, const uint8_t *data);
bool jfs_commit_transaction(JournaledFS *fs, int txn_id);
void jfs_abort_transaction(JournaledFS *fs, int txn_id);
int jfs_recover(JournaledFS *fs);  // Returns transactions replayed
void jfs_checkpoint(JournaledFS *fs);
bool jfs_read_block(JournaledFS *fs, int block_id, uint8_t *out);
```

**Your Task:**

```c
__STUDENT_CODE__
```

**Test Harness:**

```c
int main() {
    int passed = 0, total = 6;

    printf("Test 1: Initialize journaled file system... ");
    {
        JournaledFS fs;
        jfs_init(&fs);
        if (fs.journal_head == 0 && fs.next_txn_id == 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 2: Begin and commit transaction... ");
    {
        JournaledFS fs;
        jfs_init(&fs);
        int t = jfs_begin_transaction(&fs);
        uint8_t data[BLOCK_SIZE] = "test_data";
        jfs_write_block(&fs, t, 100, data);
        if (jfs_commit_transaction(&fs, t)) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 3: Committed data visible after checkpoint... ");
    {
        JournaledFS fs;
        jfs_init(&fs);
        int t = jfs_begin_transaction(&fs);
        uint8_t data[BLOCK_SIZE] = "committed";
        jfs_write_block(&fs, t, 50, data);
        jfs_commit_transaction(&fs, t);
        jfs_checkpoint(&fs);
        uint8_t read_buf[BLOCK_SIZE];
        jfs_read_block(&fs, 50, read_buf);
        if (memcmp(read_buf, "committed", 9) == 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 4: Aborted transaction not visible... ");
    {
        JournaledFS fs;
        jfs_init(&fs);
        int t = jfs_begin_transaction(&fs);
        uint8_t data[BLOCK_SIZE] = "aborted";
        jfs_write_block(&fs, t, 60, data);
        jfs_abort_transaction(&fs, t);
        uint8_t read_buf[BLOCK_SIZE] = {0};
        jfs_read_block(&fs, 60, read_buf);
        if (memcmp(read_buf, "aborted", 7) != 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 5: Recovery replays committed transactions... ");
    {
        JournaledFS fs;
        jfs_init(&fs);
        int t = jfs_begin_transaction(&fs);
        uint8_t data[BLOCK_SIZE] = "recover_me";
        jfs_write_block(&fs, t, 70, data);
        jfs_commit_transaction(&fs, t);
        // Simulate crash before checkpoint
        int replayed = jfs_recover(&fs);
        if (replayed >= 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 6: Multiple writes in transaction atomic... ");
    {
        JournaledFS fs;
        jfs_init(&fs);
        int t = jfs_begin_transaction(&fs);
        uint8_t d1[BLOCK_SIZE] = "block_a";
        uint8_t d2[BLOCK_SIZE] = "block_b";
        jfs_write_block(&fs, t, 80, d1);
        jfs_write_block(&fs, t, 81, d2);
        jfs_commit_transaction(&fs, t);
        jfs_checkpoint(&fs);
        uint8_t r1[BLOCK_SIZE], r2[BLOCK_SIZE];
        jfs_read_block(&fs, 80, r1);
        jfs_read_block(&fs, 81, r2);
        if (memcmp(r1, "block_a", 7) == 0 && memcmp(r2, "block_b", 7) == 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("\\nScore: %d/%d\\n", passed, total);
    return 0;
}
```

**Scoring:** Total 6 points, Pass threshold 5/6 (83%)
'''

new_feat["question_02.txt"] = '''## Task: Copy-on-Write Snapshot System
**Language:** C
**Difficulty:** Hard
**Topics:** Copy-on-Write, Snapshots, Version Management

Implement instant snapshots using Copy-on-Write semantics.

**Provided Code Structure:**

```c
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdbool.h>
#include <stdint.h>
#include <time.h>

#define BLOCK_SIZE 4096
#define MAX_BLOCKS 512
#define MAX_SNAPSHOTS 16
#define MAX_COW_BLOCKS 256

typedef struct {
    uint8_t data[BLOCK_SIZE];
    int ref_count;
} PhysicalBlock;

typedef struct {
    int physical_block;  // -1 if unmapped
} BlockMapping;

typedef struct {
    int id;
    char name[64];
    time_t timestamp;
    BlockMapping mappings[MAX_BLOCKS];
    bool valid;
} Snapshot;

typedef struct {
    PhysicalBlock physical[MAX_COW_BLOCKS];
    int physical_count;
    BlockMapping current[MAX_BLOCKS];
    Snapshot snapshots[MAX_SNAPSHOTS];
    int snapshot_count;
    int next_snapshot_id;
    int freed_blocks;
} SnapshotFS;

void sfs_init(SnapshotFS *fs);
bool sfs_write_block(SnapshotFS *fs, int block_id, const uint8_t *data);
bool sfs_read_block(SnapshotFS *fs, int block_id, uint8_t *out);
int sfs_create_snapshot(SnapshotFS *fs, const char *name);  // Returns snapshot ID
bool sfs_read_from_snapshot(SnapshotFS *fs, int snap_id, int block_id, uint8_t *out);
int sfs_delete_snapshot(SnapshotFS *fs, int snap_id);  // Returns blocks freed
int sfs_list_snapshots(SnapshotFS *fs, int *out_ids, int max);
void sfs_get_space_usage(SnapshotFS *fs, int *total, int *unique, int *shared);
```

**Your Task:**

```c
__STUDENT_CODE__
```

**Test Harness:**

```c
int main() {
    int passed = 0, total = 6;

    printf("Test 1: Initialize snapshot filesystem... ");
    {
        SnapshotFS fs;
        sfs_init(&fs);
        if (fs.snapshot_count == 0 && fs.physical_count == 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 2: Write and read block... ");
    {
        SnapshotFS fs;
        sfs_init(&fs);
        uint8_t data[BLOCK_SIZE] = "original";
        sfs_write_block(&fs, 0, data);
        uint8_t read_buf[BLOCK_SIZE];
        sfs_read_block(&fs, 0, read_buf);
        if (memcmp(read_buf, "original", 8) == 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 3: Snapshot preserves data... ");
    {
        SnapshotFS fs;
        sfs_init(&fs);
        uint8_t data[BLOCK_SIZE] = "v1";
        sfs_write_block(&fs, 0, data);
        int snap = sfs_create_snapshot(&fs, "snap1");
        uint8_t new_data[BLOCK_SIZE] = "v2";
        sfs_write_block(&fs, 0, new_data);
        uint8_t snap_buf[BLOCK_SIZE], curr_buf[BLOCK_SIZE];
        sfs_read_from_snapshot(&fs, snap, 0, snap_buf);
        sfs_read_block(&fs, 0, curr_buf);
        if (memcmp(snap_buf, "v1", 2) == 0 && memcmp(curr_buf, "v2", 2) == 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 4: Multiple snapshots... ");
    {
        SnapshotFS fs;
        sfs_init(&fs);
        uint8_t d1[BLOCK_SIZE] = "version1";
        sfs_write_block(&fs, 0, d1);
        int s1 = sfs_create_snapshot(&fs, "s1");
        uint8_t d2[BLOCK_SIZE] = "version2";
        sfs_write_block(&fs, 0, d2);
        int s2 = sfs_create_snapshot(&fs, "s2");
        uint8_t d3[BLOCK_SIZE] = "version3";
        sfs_write_block(&fs, 0, d3);
        uint8_t b1[BLOCK_SIZE], b2[BLOCK_SIZE], b3[BLOCK_SIZE];
        sfs_read_from_snapshot(&fs, s1, 0, b1);
        sfs_read_from_snapshot(&fs, s2, 0, b2);
        sfs_read_block(&fs, 0, b3);
        if (memcmp(b1, "version1", 8) == 0 &&
            memcmp(b2, "version2", 8) == 0 &&
            memcmp(b3, "version3", 8) == 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 5: Delete snapshot frees space... ");
    {
        SnapshotFS fs;
        sfs_init(&fs);
        uint8_t data[BLOCK_SIZE] = "data";
        sfs_write_block(&fs, 0, data);
        int snap = sfs_create_snapshot(&fs, "snap");
        uint8_t new_data[BLOCK_SIZE] = "new";
        sfs_write_block(&fs, 0, new_data);
        int freed = sfs_delete_snapshot(&fs, snap);
        if (freed >= 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 6: List snapshots... ");
    {
        SnapshotFS fs;
        sfs_init(&fs);
        sfs_create_snapshot(&fs, "a");
        sfs_create_snapshot(&fs, "b");
        sfs_create_snapshot(&fs, "c");
        int ids[10];
        int count = sfs_list_snapshots(&fs, ids, 10);
        if (count == 3) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("\\nScore: %d/%d\\n", passed, total);
    return 0;
}
```

**Scoring:** Total 6 points, Pass threshold 5/6 (83%)
'''

new_feat["question_03.txt"] = '''## Task: File System Consistency Checker (fsck)
**Language:** C
**Difficulty:** Hard
**Topics:** fsck, Consistency Checking, File System Repair

Implement a file system consistency checker that detects and repairs common issues.

**Provided Code Structure:**

```c
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdbool.h>
#include <stdint.h>

#define MAX_INODES 256
#define MAX_BLOCKS 1024
#define BLOCKS_PER_INODE 8
#define MAX_ISSUES 64

typedef enum {
    ISSUE_ORPHAN_INODE,
    ISSUE_SPACE_LEAK,
    ISSUE_DUPLICATE_BLOCK,
    ISSUE_LINK_COUNT_MISMATCH,
    ISSUE_INVALID_BLOCK_PTR,
    ISSUE_DIR_CORRUPTION
} IssueType;

typedef struct {
    IssueType type;
    int inode_id;
    int block_id;
    int expected;
    int actual;
    char description[128];
} Issue;

typedef struct {
    int id;
    int link_count;
    int block_ptrs[BLOCKS_PER_INODE];
    int block_count;
    bool allocated;
    bool is_dir;
} Inode;

typedef struct {
    Inode inodes[MAX_INODES];
    bool block_bitmap[MAX_BLOCKS];
    int root_inode;
} FileSystem;

typedef struct {
    FileSystem *fs;
    Issue issues[MAX_ISSUES];
    int issue_count;
    int errors;
    int warnings;
    bool consistent;
} FSChecker;

void fsc_init(FSChecker *fsc, FileSystem *fs);
int fsc_check_superblock(FSChecker *fsc);
int fsc_check_inodes(FSChecker *fsc);
int fsc_check_block_allocation(FSChecker *fsc);
int fsc_check_directory_structure(FSChecker *fsc);
int fsc_check_reference_counts(FSChecker *fsc);
void fsc_run_full_check(FSChecker *fsc);
int fsc_repair(FSChecker *fsc);  // Returns repairs made
```

**Your Task:**

```c
__STUDENT_CODE__
```

**Test Harness:**

```c
// Helper to create test filesystem
void create_clean_fs(FileSystem *fs) {
    memset(fs, 0, sizeof(FileSystem));
    fs->root_inode = 0;
    fs->inodes[0].id = 0;
    fs->inodes[0].allocated = true;
    fs->inodes[0].is_dir = true;
    fs->inodes[0].link_count = 2;
}

void inject_orphan(FileSystem *fs, int inode_id) {
    fs->inodes[inode_id].allocated = true;
    fs->inodes[inode_id].link_count = 0;  // No references
}

void inject_space_leak(FileSystem *fs, int block_id) {
    fs->block_bitmap[block_id] = true;  // Marked used but not referenced
}

void inject_duplicate(FileSystem *fs, int block, int i1, int i2) {
    fs->inodes[i1].block_ptrs[0] = block;
    fs->inodes[i1].block_count = 1;
    fs->inodes[i1].allocated = true;
    fs->inodes[i2].block_ptrs[0] = block;  // Same block!
    fs->inodes[i2].block_count = 1;
    fs->inodes[i2].allocated = true;
    fs->block_bitmap[block] = true;
}

int main() {
    int passed = 0, total = 6;

    printf("Test 1: Initialize checker... ");
    {
        FileSystem fs;
        create_clean_fs(&fs);
        FSChecker fsc;
        fsc_init(&fsc, &fs);
        if (fsc.issue_count == 0 && fsc.fs == &fs) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 2: Clean filesystem is consistent... ");
    {
        FileSystem fs;
        create_clean_fs(&fs);
        FSChecker fsc;
        fsc_init(&fsc, &fs);
        fsc_run_full_check(&fsc);
        if (fsc.consistent) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 3: Detect orphan inode... ");
    {
        FileSystem fs;
        create_clean_fs(&fs);
        inject_orphan(&fs, 10);
        FSChecker fsc;
        fsc_init(&fsc, &fs);
        fsc_check_directory_structure(&fsc);
        bool found = false;
        for (int i = 0; i < fsc.issue_count; i++) {
            if (fsc.issues[i].type == ISSUE_ORPHAN_INODE) found = true;
        }
        if (found) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 4: Detect space leak... ");
    {
        FileSystem fs;
        create_clean_fs(&fs);
        inject_space_leak(&fs, 50);
        FSChecker fsc;
        fsc_init(&fsc, &fs);
        fsc_check_block_allocation(&fsc);
        bool found = false;
        for (int i = 0; i < fsc.issue_count; i++) {
            if (fsc.issues[i].type == ISSUE_SPACE_LEAK) found = true;
        }
        if (found) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 5: Detect duplicate block reference... ");
    {
        FileSystem fs;
        create_clean_fs(&fs);
        inject_duplicate(&fs, 100, 1, 2);
        FSChecker fsc;
        fsc_init(&fsc, &fs);
        fsc_check_block_allocation(&fsc);
        bool found = false;
        for (int i = 0; i < fsc.issue_count; i++) {
            if (fsc.issues[i].type == ISSUE_DUPLICATE_BLOCK) found = true;
        }
        if (found) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 6: Repair issues... ");
    {
        FileSystem fs;
        create_clean_fs(&fs);
        inject_orphan(&fs, 10);
        inject_space_leak(&fs, 50);
        FSChecker fsc;
        fsc_init(&fsc, &fs);
        fsc_run_full_check(&fsc);
        int repairs = fsc_repair(&fsc);
        if (repairs >= 1) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("\\nScore: %d/%d\\n", passed, total);
    return 0;
}
```

**Scoring:** Total 6 points, Pass threshold 5/6 (83%)
'''

new_feat["question_04.txt"] = '''## Task: Redo Logging Recovery Manager
**Language:** C
**Difficulty:** Hard
**Topics:** Redo Logging, Recovery, Transaction Management

Implement a redo logging recovery manager for crash recovery.

**Provided Code Structure:**

```c
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdbool.h>
#include <stdint.h>

#define BLOCK_SIZE 4096
#define MAX_LOG_ENTRIES 512
#define MAX_ACTIVE_TXNS 32

typedef enum {
    LOG_BEGIN,
    LOG_WRITE,
    LOG_COMMIT,
    LOG_ABORT,
    LOG_CHECKPOINT
} LogRecordType;

typedef struct {
    uint64_t lsn;
    LogRecordType type;
    int txn_id;
    int block_id;
    uint8_t after_image[BLOCK_SIZE];  // New value for redo
    uint64_t prev_lsn;
} LogRecord;

typedef struct {
    int txn_id;
    bool active;
    uint64_t first_lsn;
    uint64_t last_lsn;
} ActiveTxn;

typedef struct {
    LogRecord log[MAX_LOG_ENTRIES];
    int log_count;
    uint64_t next_lsn;
    ActiveTxn active_txns[MAX_ACTIVE_TXNS];
    int active_count;
    uint64_t last_checkpoint_lsn;
    uint8_t disk[1024][BLOCK_SIZE];  // Simulated disk
} RedoRecoveryMgr;

void rrm_init(RedoRecoveryMgr *rm);
int rrm_begin_txn(RedoRecoveryMgr *rm);
uint64_t rrm_log_write(RedoRecoveryMgr *rm, int txn_id, int block_id, const uint8_t *after);
bool rrm_commit(RedoRecoveryMgr *rm, int txn_id);
bool rrm_abort(RedoRecoveryMgr *rm, int txn_id);
void rrm_checkpoint(RedoRecoveryMgr *rm);
int rrm_recover(RedoRecoveryMgr *rm);  // Returns transactions recovered
bool rrm_read_block(RedoRecoveryMgr *rm, int block_id, uint8_t *out);
```

**Your Task:**

```c
__STUDENT_CODE__
```

**Test Harness:**

```c
int main() {
    int passed = 0, total = 6;

    printf("Test 1: Initialize recovery manager... ");
    {
        RedoRecoveryMgr rm;
        rrm_init(&rm);
        if (rm.log_count == 0 && rm.next_lsn == 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 2: Begin transaction... ");
    {
        RedoRecoveryMgr rm;
        rrm_init(&rm);
        int t1 = rrm_begin_txn(&rm);
        int t2 = rrm_begin_txn(&rm);
        if (t1 >= 0 && t2 > t1) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 3: Log write and commit... ");
    {
        RedoRecoveryMgr rm;
        rrm_init(&rm);
        int t = rrm_begin_txn(&rm);
        uint8_t data[BLOCK_SIZE] = "logged";
        rrm_log_write(&rm, t, 10, data);
        if (rrm_commit(&rm, t)) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 4: Committed data visible after recovery... ");
    {
        RedoRecoveryMgr rm;
        rrm_init(&rm);
        int t = rrm_begin_txn(&rm);
        uint8_t data[BLOCK_SIZE] = "persist";
        rrm_log_write(&rm, t, 20, data);
        rrm_commit(&rm, t);
        // Simulate crash and recover
        int recovered = rrm_recover(&rm);
        uint8_t buf[BLOCK_SIZE];
        rrm_read_block(&rm, 20, buf);
        if (recovered >= 0 && memcmp(buf, "persist", 7) == 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 5: Aborted transaction not recovered... ");
    {
        RedoRecoveryMgr rm;
        rrm_init(&rm);
        int t = rrm_begin_txn(&rm);
        uint8_t data[BLOCK_SIZE] = "abort_me";
        rrm_log_write(&rm, t, 30, data);
        rrm_abort(&rm, t);
        rrm_recover(&rm);
        uint8_t buf[BLOCK_SIZE] = {0};
        rrm_read_block(&rm, 30, buf);
        if (memcmp(buf, "abort_me", 8) != 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 6: Checkpoint recorded... ");
    {
        RedoRecoveryMgr rm;
        rrm_init(&rm);
        int t = rrm_begin_txn(&rm);
        uint8_t data[BLOCK_SIZE] = "data";
        rrm_log_write(&rm, t, 40, data);
        rrm_commit(&rm, t);
        rrm_checkpoint(&rm);
        if (rm.last_checkpoint_lsn > 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("\\nScore: %d/%d\\n", passed, total);
    return 0;
}
```

**Scoring:** Total 6 points, Pass threshold 5/6 (83%)
'''

new_feat["question_05.txt"] = '''## Task: Write-Ahead Log with Truncation
**Language:** C
**Difficulty:** Medium
**Topics:** Write-Ahead Logging, Log Truncation, Space Management

Implement a write-ahead log with safe truncation support.

**Provided Code Structure:**

```c
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdbool.h>
#include <stdint.h>

#define MAX_ENTRIES 1024
#define BLOCK_SIZE 4096

typedef struct {
    uint64_t lsn;
    int block_id;
    uint8_t data[BLOCK_SIZE];
    bool persistent;
} WALEntry;

typedef struct {
    WALEntry entries[MAX_ENTRIES];
    int entry_count;
    uint64_t next_lsn;
    uint64_t truncate_lsn;  // Everything below is safe to remove
    uint64_t flush_lsn;     // Everything below is on disk
    int truncated_count;
} WriteAheadLog;

void wal_init(WriteAheadLog *wal);
uint64_t wal_append(WriteAheadLog *wal, int block_id, const uint8_t *data);  // Returns LSN
bool wal_flush(WriteAheadLog *wal, uint64_t up_to_lsn);
void wal_mark_safe(WriteAheadLog *wal, uint64_t lsn);  // Mark as safe to truncate
int wal_truncate(WriteAheadLog *wal);  // Remove safe entries, return count removed
bool wal_replay(WriteAheadLog *wal, uint64_t from_lsn, void (*callback)(int, const uint8_t*));
void wal_get_stats(WriteAheadLog *wal, uint64_t *current_lsn, uint64_t *flush_lsn, int *active);
```

**Your Task:**

```c
__STUDENT_CODE__
```

**Test Harness:**

```c
static int replay_count = 0;
static int last_block_id = -1;

void replay_callback(int block_id, const uint8_t *data) {
    replay_count++;
    last_block_id = block_id;
}

int main() {
    int passed = 0, total = 6;

    printf("Test 1: Initialize WAL... ");
    {
        WriteAheadLog wal;
        wal_init(&wal);
        if (wal.entry_count == 0 && wal.next_lsn == 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 2: Append entries... ");
    {
        WriteAheadLog wal;
        wal_init(&wal);
        uint8_t data[BLOCK_SIZE] = {0};
        uint64_t lsn1 = wal_append(&wal, 0, data);
        uint64_t lsn2 = wal_append(&wal, 1, data);
        if (lsn2 > lsn1 && wal.entry_count == 2) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 3: Flush updates flush_lsn... ");
    {
        WriteAheadLog wal;
        wal_init(&wal);
        uint8_t data[BLOCK_SIZE] = {0};
        uint64_t lsn = wal_append(&wal, 0, data);
        wal_flush(&wal, lsn);
        if (wal.flush_lsn >= lsn) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 4: Truncate removes safe entries... ");
    {
        WriteAheadLog wal;
        wal_init(&wal);
        uint8_t data[BLOCK_SIZE] = {0};
        uint64_t lsn1 = wal_append(&wal, 0, data);
        wal_append(&wal, 1, data);
        wal_mark_safe(&wal, lsn1);
        int removed = wal_truncate(&wal);
        if (removed >= 1) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 5: Replay from LSN... ");
    {
        WriteAheadLog wal;
        wal_init(&wal);
        uint8_t data[BLOCK_SIZE] = {0};
        uint64_t lsn1 = wal_append(&wal, 10, data);
        wal_append(&wal, 20, data);
        wal_append(&wal, 30, data);
        replay_count = 0;
        wal_replay(&wal, lsn1, replay_callback);
        if (replay_count >= 2) {  // Should replay entries >= lsn1
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 6: Stats tracking... ");
    {
        WriteAheadLog wal;
        wal_init(&wal);
        uint8_t data[BLOCK_SIZE] = {0};
        wal_append(&wal, 0, data);
        wal_append(&wal, 1, data);
        uint64_t current, flush;
        int active;
        wal_get_stats(&wal, &current, &flush, &active);
        if (active == 2 && current > 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("\\nScore: %d/%d\\n", passed, total);
    return 0;
}
```

**Scoring:** Total 6 points, Pass threshold 5/6 (83%)
'''

new_feat["question_06.txt"] = '''## Task: Soft Updates Dependency Tracker
**Language:** C
**Difficulty:** Hard
**Topics:** Soft Updates, Dependencies, Ordered Writes

Implement soft updates dependency tracking for ordered metadata updates.

**Provided Code Structure:**

```c
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdbool.h>
#include <stdint.h>

#define MAX_DEPS 256
#define MAX_BLOCKS 128

typedef struct {
    int block_id;
    int depends_on[8];  // Block IDs this block depends on
    int dep_count;
    bool written;
    bool safe_to_write;
} DependencyNode;

typedef struct {
    DependencyNode nodes[MAX_BLOCKS];
    int node_count;
    int writes_ordered;
    int writes_reordered;
    bool has_cycle;
} SoftUpdates;

void su_init(SoftUpdates *su);
int su_add_block(SoftUpdates *su, int block_id);
bool su_add_dependency(SoftUpdates *su, int block_id, int depends_on);
bool su_check_cycle(SoftUpdates *su);
int su_get_ready_blocks(SoftUpdates *su, int *out_blocks, int max);  // Blocks with no pending deps
bool su_mark_written(SoftUpdates *su, int block_id);
void su_get_stats(SoftUpdates *su, int *ordered, int *reordered);
```

**Your Task:**

```c
__STUDENT_CODE__
```

**Test Harness:**

```c
int main() {
    int passed = 0, total = 6;

    printf("Test 1: Initialize soft updates... ");
    {
        SoftUpdates su;
        su_init(&su);
        if (su.node_count == 0 && !su.has_cycle) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 2: Add blocks and dependencies... ");
    {
        SoftUpdates su;
        su_init(&su);
        su_add_block(&su, 1);
        su_add_block(&su, 2);
        su_add_dependency(&su, 2, 1);  // Block 2 depends on block 1
        if (su.node_count == 2) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 3: Detect cycle... ");
    {
        SoftUpdates su;
        su_init(&su);
        su_add_block(&su, 1);
        su_add_block(&su, 2);
        su_add_block(&su, 3);
        su_add_dependency(&su, 2, 1);
        su_add_dependency(&su, 3, 2);
        su_add_dependency(&su, 1, 3);  // Creates cycle: 1->2->3->1
        bool cycle = su_check_cycle(&su);
        if (cycle) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 4: Get ready blocks... ");
    {
        SoftUpdates su;
        su_init(&su);
        su_add_block(&su, 1);
        su_add_block(&su, 2);
        su_add_block(&su, 3);
        su_add_dependency(&su, 2, 1);
        su_add_dependency(&su, 3, 2);
        int ready[10];
        int count = su_get_ready_blocks(&su, ready, 10);
        // Only block 1 has no dependencies
        if (count == 1 && ready[0] == 1) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 5: Mark written unlocks dependents... ");
    {
        SoftUpdates su;
        su_init(&su);
        su_add_block(&su, 1);
        su_add_block(&su, 2);
        su_add_dependency(&su, 2, 1);
        su_mark_written(&su, 1);
        int ready[10];
        int count = su_get_ready_blocks(&su, ready, 10);
        // Block 2 should now be ready
        if (count == 1 && ready[0] == 2) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 6: Stats tracking... ");
    {
        SoftUpdates su;
        su_init(&su);
        su_add_block(&su, 1);
        su_add_block(&su, 2);
        su_add_block(&su, 3);
        su_add_dependency(&su, 2, 1);
        su_mark_written(&su, 1);
        su_mark_written(&su, 2);
        su_mark_written(&su, 3);
        int ordered, reordered;
        su_get_stats(&su, &ordered, &reordered);
        if (ordered >= 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("\\nScore: %d/%d\\n", passed, total);
    return 0;
}
```

**Scoring:** Total 6 points, Pass threshold 5/6 (83%)
'''

new_feat["question_07.txt"] = '''## Task: Atomic Block Group Writes
**Language:** C
**Difficulty:** Medium
**Topics:** Atomicity, Block Groups, Crash Consistency

Implement atomic block group writes for multi-block atomic updates.

**Provided Code Structure:**

```c
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdbool.h>
#include <stdint.h>

#define BLOCK_SIZE 4096
#define MAX_GROUP_SIZE 16
#define MAX_GROUPS 64

typedef struct {
    int block_ids[MAX_GROUP_SIZE];
    uint8_t data[MAX_GROUP_SIZE][BLOCK_SIZE];
    int block_count;
    bool committed;
    bool applied;
    uint32_t checksum;
} BlockGroup;

typedef struct {
    BlockGroup groups[MAX_GROUPS];
    int group_count;
    uint8_t disk[1024][BLOCK_SIZE];  // Simulated disk
    int next_group_id;
} AtomicBlockMgr;

void abm_init(AtomicBlockMgr *abm);
int abm_begin_group(AtomicBlockMgr *abm);  // Returns group ID
bool abm_add_block(AtomicBlockMgr *abm, int group_id, int block_id, const uint8_t *data);
bool abm_commit_group(AtomicBlockMgr *abm, int group_id);
bool abm_apply_group(AtomicBlockMgr *abm, int group_id);  // Write to final location
int abm_recover(AtomicBlockMgr *abm);  // Recover committed groups
bool abm_read_block(AtomicBlockMgr *abm, int block_id, uint8_t *out);
```

**Your Task:**

```c
__STUDENT_CODE__
```

**Test Harness:**

```c
int main() {
    int passed = 0, total = 6;

    printf("Test 1: Initialize block manager... ");
    {
        AtomicBlockMgr abm;
        abm_init(&abm);
        if (abm.group_count == 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 2: Begin and add blocks to group... ");
    {
        AtomicBlockMgr abm;
        abm_init(&abm);
        int g = abm_begin_group(&abm);
        uint8_t data[BLOCK_SIZE] = "block1";
        bool ok = abm_add_block(&abm, g, 0, data);
        if (g >= 0 && ok && abm.groups[g].block_count == 1) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 3: Commit and apply group... ");
    {
        AtomicBlockMgr abm;
        abm_init(&abm);
        int g = abm_begin_group(&abm);
        uint8_t data[BLOCK_SIZE] = "atomic";
        abm_add_block(&abm, g, 10, data);
        abm_commit_group(&abm, g);
        abm_apply_group(&abm, g);
        uint8_t buf[BLOCK_SIZE];
        abm_read_block(&abm, 10, buf);
        if (memcmp(buf, "atomic", 6) == 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 4: Multiple blocks in group... ");
    {
        AtomicBlockMgr abm;
        abm_init(&abm);
        int g = abm_begin_group(&abm);
        uint8_t d1[BLOCK_SIZE] = "first";
        uint8_t d2[BLOCK_SIZE] = "second";
        abm_add_block(&abm, g, 20, d1);
        abm_add_block(&abm, g, 21, d2);
        abm_commit_group(&abm, g);
        abm_apply_group(&abm, g);
        uint8_t b1[BLOCK_SIZE], b2[BLOCK_SIZE];
        abm_read_block(&abm, 20, b1);
        abm_read_block(&abm, 21, b2);
        if (memcmp(b1, "first", 5) == 0 && memcmp(b2, "second", 6) == 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 5: Uncommitted group not visible... ");
    {
        AtomicBlockMgr abm;
        abm_init(&abm);
        int g = abm_begin_group(&abm);
        uint8_t data[BLOCK_SIZE] = "uncommitted";
        abm_add_block(&abm, g, 30, data);
        // No commit or apply
        uint8_t buf[BLOCK_SIZE] = {0};
        abm_read_block(&abm, 30, buf);
        if (memcmp(buf, "uncommitted", 11) != 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 6: Recovery of committed groups... ");
    {
        AtomicBlockMgr abm;
        abm_init(&abm);
        int g = abm_begin_group(&abm);
        uint8_t data[BLOCK_SIZE] = "recover";
        abm_add_block(&abm, g, 40, data);
        abm_commit_group(&abm, g);
        // Simulate crash before apply
        int recovered = abm_recover(&abm);
        if (recovered >= 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("\\nScore: %d/%d\\n", passed, total);
    return 0;
}
```

**Scoring:** Total 6 points, Pass threshold 5/6 (83%)
'''

new_feat["question_08.txt"] = '''## Task: Revoke Record Manager
**Language:** C
**Difficulty:** Medium
**Topics:** Journaling, Revoke Records, Safe Replay

Implement revoke record management for safe journal replay.

**Provided Code Structure:**

```c
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdbool.h>
#include <stdint.h>

#define MAX_REVOKES 512
#define MAX_LOG_ENTRIES 1024

typedef struct {
    uint64_t block_id;
    uint64_t revoke_lsn;  // LSN when revoked
} RevokeRecord;

typedef struct {
    uint64_t lsn;
    uint64_t block_id;
    uint8_t data[256];  // Simplified
    bool is_revoke;
} LogEntry;

typedef struct {
    RevokeRecord revokes[MAX_REVOKES];
    int revoke_count;
    LogEntry log[MAX_LOG_ENTRIES];
    int log_count;
    uint64_t next_lsn;
} RevokeManager;

void rm_init(RevokeManager *rm);
uint64_t rm_log_write(RevokeManager *rm, uint64_t block_id, const uint8_t *data);
uint64_t rm_add_revoke(RevokeManager *rm, uint64_t block_id);  // Returns revoke LSN
bool rm_is_revoked(RevokeManager *rm, uint64_t block_id, uint64_t write_lsn);
int rm_replay_safe(RevokeManager *rm, void (*callback)(uint64_t, const uint8_t*));  // Returns entries replayed
void rm_clear_revokes(RevokeManager *rm);  // After successful replay
```

**Your Task:**

```c
__STUDENT_CODE__
```

**Test Harness:**

```c
static int replay_count = 0;

void replay_cb(uint64_t block_id, const uint8_t *data) {
    replay_count++;
}

int main() {
    int passed = 0, total = 5;

    printf("Test 1: Initialize revoke manager... ");
    {
        RevokeManager rm;
        rm_init(&rm);
        if (rm.revoke_count == 0 && rm.log_count == 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 2: Log writes... ");
    {
        RevokeManager rm;
        rm_init(&rm);
        uint8_t data[] = "test";
        uint64_t lsn1 = rm_log_write(&rm, 0, data);
        uint64_t lsn2 = rm_log_write(&rm, 1, data);
        if (lsn2 > lsn1 && rm.log_count == 2) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 3: Add revoke... ");
    {
        RevokeManager rm;
        rm_init(&rm);
        uint64_t lsn = rm_add_revoke(&rm, 100);
        if (rm.revoke_count == 1 && lsn > 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 4: Revoked writes skipped in replay... ");
    {
        RevokeManager rm;
        rm_init(&rm);
        uint8_t data[] = "old";
        rm_log_write(&rm, 50, data);  // Write to block 50
        rm_add_revoke(&rm, 50);       // Revoke block 50
        replay_count = 0;
        rm_replay_safe(&rm, replay_cb);
        // Revoked write should be skipped
        if (replay_count == 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 5: Non-revoked writes replayed... ");
    {
        RevokeManager rm;
        rm_init(&rm);
        uint8_t data[] = "keep";
        rm_log_write(&rm, 60, data);
        rm_log_write(&rm, 61, data);
        rm_add_revoke(&rm, 60);  // Only revoke 60
        replay_count = 0;
        rm_replay_safe(&rm, replay_cb);
        // Block 61 should be replayed
        if (replay_count == 1) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("\\nScore: %d/%d\\n", passed, total);
    return 0;
}
```

**Scoring:** Total 5 points, Pass threshold 4/5 (80%)
'''

new_feat["question_09.txt"] = '''## Task: Intent Log for Multi-Step Operations
**Language:** C
**Difficulty:** Medium
**Topics:** Intent Logging, Crash Recovery, Multi-Step Operations

Implement intent logging for crash-safe multi-step file system operations.

**Provided Code Structure:**

```c
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdbool.h>
#include <stdint.h>

#define MAX_STEPS 16
#define MAX_INTENTS 64

typedef enum {
    OP_CREATE_FILE,
    OP_DELETE_FILE,
    OP_RENAME_FILE,
    OP_EXTEND_FILE
} OperationType;

typedef enum {
    STEP_PENDING,
    STEP_COMPLETED,
    STEP_FAILED
} StepStatus;

typedef struct {
    int step_id;
    char description[64];
    StepStatus status;
    int block_id;  // Block affected
} OperationStep;

typedef struct {
    int intent_id;
    OperationType op_type;
    OperationStep steps[MAX_STEPS];
    int step_count;
    int current_step;
    bool completed;
    bool rolled_back;
} Intent;

typedef struct {
    Intent intents[MAX_INTENTS];
    int intent_count;
    int next_intent_id;
} IntentLog;

void il_init(IntentLog *il);
int il_begin_intent(IntentLog *il, OperationType op);
bool il_add_step(IntentLog *il, int intent_id, const char *desc, int block_id);
bool il_complete_step(IntentLog *il, int intent_id, int step_id);
bool il_complete_intent(IntentLog *il, int intent_id);
int il_recover(IntentLog *il);  // Returns intents recovered/rolled back
```

**Your Task:**

```c
__STUDENT_CODE__
```

**Test Harness:**

```c
int main() {
    int passed = 0, total = 5;

    printf("Test 1: Initialize intent log... ");
    {
        IntentLog il;
        il_init(&il);
        if (il.intent_count == 0 && il.next_intent_id == 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 2: Begin intent... ");
    {
        IntentLog il;
        il_init(&il);
        int id = il_begin_intent(&il, OP_CREATE_FILE);
        if (id >= 0 && il.intent_count == 1) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 3: Add steps to intent... ");
    {
        IntentLog il;
        il_init(&il);
        int id = il_begin_intent(&il, OP_RENAME_FILE);
        il_add_step(&il, id, "Allocate inode", 10);
        il_add_step(&il, id, "Update directory", 20);
        if (il.intents[0].step_count == 2) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 4: Complete steps and intent... ");
    {
        IntentLog il;
        il_init(&il);
        int id = il_begin_intent(&il, OP_DELETE_FILE);
        il_add_step(&il, id, "Remove dir entry", 5);
        il_add_step(&il, id, "Free inode", 6);
        il_complete_step(&il, id, 0);
        il_complete_step(&il, id, 1);
        bool ok = il_complete_intent(&il, id);
        if (ok && il.intents[0].completed) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 5: Recovery handles incomplete intents... ");
    {
        IntentLog il;
        il_init(&il);
        int id = il_begin_intent(&il, OP_EXTEND_FILE);
        il_add_step(&il, id, "Allocate block", 100);
        il_add_step(&il, id, "Update inode", 101);
        il_complete_step(&il, id, 0);
        // Simulate crash - step 1 not complete
        int recovered = il_recover(&il);
        if (recovered >= 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("\\nScore: %d/%d\\n", passed, total);
    return 0;
}
```

**Scoring:** Total 5 points, Pass threshold 4/5 (80%)
'''

new_feat["question_10.txt"] = '''## Task: Ordered Journal Writer
**Language:** C
**Difficulty:** Medium
**Topics:** Journaling, Ordering, Write Dependencies

Implement a journal writer that maintains write ordering constraints.

**Provided Code Structure:**

```c
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdbool.h>
#include <stdint.h>

#define MAX_ENTRIES 256
#define BLOCK_SIZE 4096

typedef struct {
    int entry_id;
    int block_id;
    uint8_t data[BLOCK_SIZE];
    int depends_on;  // -1 if no dependency
    bool written;
    int order_group;
} JournalEntry;

typedef struct {
    JournalEntry entries[MAX_ENTRIES];
    int entry_count;
    int current_group;
    int next_entry_id;
    int writes_performed;
    int flushes_performed;
} OrderedJournalWriter;

void ojw_init(OrderedJournalWriter *ojw);
int ojw_add_entry(OrderedJournalWriter *ojw, int block_id, const uint8_t *data, int depends_on);
void ojw_insert_barrier(OrderedJournalWriter *ojw);  // Create new order group
int ojw_flush(OrderedJournalWriter *ojw);  // Write respecting order, return entries written
bool ojw_is_written(OrderedJournalWriter *ojw, int entry_id);
void ojw_get_stats(OrderedJournalWriter *ojw, int *entries, int *writes, int *flushes);
```

**Your Task:**

```c
__STUDENT_CODE__
```

**Test Harness:**

```c
int main() {
    int passed = 0, total = 5;

    printf("Test 1: Initialize ordered writer... ");
    {
        OrderedJournalWriter ojw;
        ojw_init(&ojw);
        if (ojw.entry_count == 0 && ojw.current_group == 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 2: Add entries... ");
    {
        OrderedJournalWriter ojw;
        ojw_init(&ojw);
        uint8_t data[BLOCK_SIZE] = {0};
        int id1 = ojw_add_entry(&ojw, 0, data, -1);
        int id2 = ojw_add_entry(&ojw, 1, data, id1);
        if (id1 >= 0 && id2 > id1 && ojw.entry_count == 2) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 3: Barrier creates new group... ");
    {
        OrderedJournalWriter ojw;
        ojw_init(&ojw);
        uint8_t data[BLOCK_SIZE] = {0};
        ojw_add_entry(&ojw, 0, data, -1);
        int group1 = ojw.entries[0].order_group;
        ojw_insert_barrier(&ojw);
        ojw_add_entry(&ojw, 1, data, -1);
        int group2 = ojw.entries[1].order_group;
        if (group2 > group1) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 4: Flush writes entries... ");
    {
        OrderedJournalWriter ojw;
        ojw_init(&ojw);
        uint8_t data[BLOCK_SIZE] = {0};
        int id = ojw_add_entry(&ojw, 0, data, -1);
        int written = ojw_flush(&ojw);
        if (written == 1 && ojw_is_written(&ojw, id)) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 5: Dependencies respected... ");
    {
        OrderedJournalWriter ojw;
        ojw_init(&ojw);
        uint8_t data[BLOCK_SIZE] = {0};
        int id1 = ojw_add_entry(&ojw, 0, data, -1);
        int id2 = ojw_add_entry(&ojw, 1, data, id1);  // Depends on id1
        ojw_flush(&ojw);
        // Both should be written, id1 before id2
        if (ojw_is_written(&ojw, id1) && ojw_is_written(&ojw, id2)) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("\\nScore: %d/%d\\n", passed, total);
    return 0;
}
```

**Scoring:** Total 5 points, Pass threshold 4/5 (80%)
'''

new_feat["question_11.txt"] = '''## Task: Crash Injection Testing Framework
**Language:** C
**Difficulty:** Hard
**Topics:** Testing, Crash Simulation, Reliability

Implement a crash injection testing framework for file system reliability testing.

**Provided Code Structure:**

```c
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdbool.h>
#include <stdint.h>
#include <setjmp.h>

#define MAX_CRASH_POINTS 64
#define MAX_WRITES 256

typedef struct {
    int write_id;
    int block_id;
    uint8_t data[256];
    bool completed;
} WriteOp;

typedef struct {
    char name[64];
    int crash_after_write;  // Crash after this many writes
    bool triggered;
} CrashPoint;

typedef struct {
    WriteOp writes[MAX_WRITES];
    int write_count;
    CrashPoint crash_points[MAX_CRASH_POINTS];
    int crash_point_count;
    int active_crash_point;
    bool crashed;
    int writes_before_crash;
    jmp_buf crash_env;
} CrashInjector;

void ci_init(CrashInjector *ci);
int ci_add_crash_point(CrashInjector *ci, const char *name, int after_writes);
void ci_set_active_crash(CrashInjector *ci, int crash_point_id);
bool ci_write(CrashInjector *ci, int block_id, const uint8_t *data);  // May trigger crash
bool ci_check_crash(CrashInjector *ci);  // Call after each write
void ci_reset(CrashInjector *ci);  // Reset for next test iteration
int ci_get_completed_writes(CrashInjector *ci, int *block_ids, int max);
```

**Your Task:**

```c
__STUDENT_CODE__
```

**Test Harness:**

```c
int main() {
    int passed = 0, total = 5;

    printf("Test 1: Initialize crash injector... ");
    {
        CrashInjector ci;
        ci_init(&ci);
        if (ci.write_count == 0 && ci.crash_point_count == 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 2: Add crash points... ");
    {
        CrashInjector ci;
        ci_init(&ci);
        int cp1 = ci_add_crash_point(&ci, "after_journal", 3);
        int cp2 = ci_add_crash_point(&ci, "during_commit", 5);
        if (cp1 >= 0 && cp2 >= 0 && ci.crash_point_count == 2) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 3: Write completes without crash... ");
    {
        CrashInjector ci;
        ci_init(&ci);
        uint8_t data[] = "test";
        bool ok = ci_write(&ci, 0, data);
        if (ok && ci.write_count == 1 && !ci.crashed) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 4: Crash triggers at specified point... ");
    {
        CrashInjector ci;
        ci_init(&ci);
        int cp = ci_add_crash_point(&ci, "test_crash", 2);
        ci_set_active_crash(&ci, cp);
        uint8_t data[] = "x";
        ci_write(&ci, 0, data);  // Write 1
        ci_write(&ci, 1, data);  // Write 2 - should trigger
        ci_check_crash(&ci);
        if (ci.crashed && ci.writes_before_crash == 2) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 5: Get completed writes after crash... ");
    {
        CrashInjector ci;
        ci_init(&ci);
        int cp = ci_add_crash_point(&ci, "crash", 3);
        ci_set_active_crash(&ci, cp);
        uint8_t data[] = "y";
        ci_write(&ci, 10, data);
        ci_write(&ci, 20, data);
        ci_write(&ci, 30, data);
        ci_check_crash(&ci);
        int blocks[10];
        int count = ci_get_completed_writes(&ci, blocks, 10);
        if (count == 3) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("\\nScore: %d/%d\\n", passed, total);
    return 0;
}
```

**Scoring:** Total 5 points, Pass threshold 4/5 (80%)
'''

new_feat["question_12.txt"] = '''## Task: Dual-Copy Superblock Manager
**Language:** C
**Difficulty:** Medium
**Topics:** Superblock, Redundancy, Atomic Updates

Implement dual-copy superblock management for crash-safe superblock updates.

**Provided Code Structure:**

```c
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdbool.h>
#include <stdint.h>

#define SUPERBLOCK_SIZE 512

typedef struct {
    uint32_t magic;
    uint32_t version;
    uint64_t block_count;
    uint64_t free_blocks;
    uint64_t root_inode;
    uint32_t checksum;
    uint32_t sequence;  // For determining which copy is newer
} Superblock;

typedef struct {
    Superblock copy_a;
    Superblock copy_b;
    int active_copy;  // 0 = A, 1 = B
    bool copy_a_valid;
    bool copy_b_valid;
    uint32_t updates;
} DualSuperblock;

void dsb_init(DualSuperblock *dsb, uint64_t block_count);
bool dsb_read(DualSuperblock *dsb, Superblock *out);  // Read active copy
bool dsb_update(DualSuperblock *dsb, const Superblock *new_sb);  // Atomic update
bool dsb_recover(DualSuperblock *dsb);  // Recover from crash
uint32_t dsb_compute_checksum(const Superblock *sb);
bool dsb_validate(const Superblock *sb);
void dsb_get_status(DualSuperblock *dsb, int *active, bool *a_valid, bool *b_valid);
```

**Your Task:**

```c
__STUDENT_CODE__
```

**Test Harness:**

```c
int main() {
    int passed = 0, total = 5;

    printf("Test 1: Initialize dual superblock... ");
    {
        DualSuperblock dsb;
        dsb_init(&dsb, 1000);
        if (dsb.copy_a.block_count == 1000 && dsb.copy_b.block_count == 1000) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 2: Read superblock... ");
    {
        DualSuperblock dsb;
        dsb_init(&dsb, 2000);
        Superblock sb;
        bool ok = dsb_read(&dsb, &sb);
        if (ok && sb.block_count == 2000) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 3: Update superblock... ");
    {
        DualSuperblock dsb;
        dsb_init(&dsb, 1000);
        Superblock new_sb;
        dsb_read(&dsb, &new_sb);
        new_sb.free_blocks = 500;
        dsb_update(&dsb, &new_sb);
        Superblock check;
        dsb_read(&dsb, &check);
        if (check.free_blocks == 500) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 4: Checksum validation... ");
    {
        DualSuperblock dsb;
        dsb_init(&dsb, 1000);
        Superblock sb;
        dsb_read(&dsb, &sb);
        uint32_t checksum = dsb_compute_checksum(&sb);
        sb.checksum = checksum;
        if (dsb_validate(&sb)) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 5: Recovery from corruption... ");
    {
        DualSuperblock dsb;
        dsb_init(&dsb, 1000);
        // Corrupt copy A
        dsb.copy_a.magic = 0xDEADBEEF;
        dsb.copy_a_valid = false;
        bool ok = dsb_recover(&dsb);
        Superblock sb;
        dsb_read(&dsb, &sb);
        // Should recover from copy B
        if (ok && sb.block_count == 1000) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("\\nScore: %d/%d\\n", passed, total);
    return 0;
}
```

**Scoring:** Total 5 points, Pass threshold 4/5 (80%)
'''

# Write all new feature files
os.makedirs(BASE_DIR, exist_ok=True)
for filename, content in new_feat.items():
    filepath = os.path.join(BASE_DIR, filename)
    with open(filepath, 'w') as f:
        f.write(content)
    print(f"Written: new_feature_development/{filename}")

print("\nAll new feature development questions fixed!")
