#!/usr/bin/env python3
"""Script to fix all crash_consistency questions."""

import os

BASE = "/home/daixuan2/Storage-System-Design-Benchmark/synthetic_task_generation/generated_questions/claude-code-round0/crash_consistency"

# ============= BASIC IMPLEMENTATION =============

basic_impl = {}

basic_impl["question_02.txt"] = '''## Task: Journal Block Checksum Validation
**Language:** C
**Difficulty:** Easy
**Topics:** Data Integrity, Checksums, Crash Consistency

Implement checksum calculation and validation for journal blocks.

**Provided Code Structure:**

```c
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdbool.h>
#include <stdint.h>

#define BLOCK_SIZE 4096

typedef struct {
    uint8_t data[BLOCK_SIZE];
    size_t data_len;
    uint32_t stored_checksum;
} JournalBlock;

void journal_block_init(JournalBlock *block);
void journal_block_set_data(JournalBlock *block, const uint8_t *data, size_t len);
uint32_t journal_block_calculate_checksum(JournalBlock *block);
void journal_block_set_checksum(JournalBlock *block);
bool journal_block_verify_checksum(JournalBlock *block);
void journal_block_corrupt_byte(JournalBlock *block, size_t offset);
```

**Your Task:**

```c
__STUDENT_CODE__
```

**Test Harness:**

```c
int main() {
    int passed = 0, total = 3;
    printf("Test 1: Valid checksum verification... ");
    { JournalBlock b; journal_block_init(&b); uint8_t d[100]; memset(d, 'A', 100); journal_block_set_data(&b, d, 100); journal_block_set_checksum(&b); if (journal_block_verify_checksum(&b)) { printf("PASS\\n"); passed++; } else printf("FAIL\\n"); }
    printf("Test 2: Corruption detection... ");
    { JournalBlock b; journal_block_init(&b); uint8_t d[100]; memset(d, 'B', 100); journal_block_set_data(&b, d, 100); journal_block_set_checksum(&b); journal_block_corrupt_byte(&b, 50); if (!journal_block_verify_checksum(&b)) { printf("PASS\\n"); passed++; } else printf("FAIL\\n"); }
    printf("Test 3: Different data different checksums... ");
    { JournalBlock b; journal_block_init(&b); uint8_t d1[100], d2[100]; memset(d1, 'C', 100); memset(d2, 'D', 100); journal_block_set_data(&b, d1, 100); uint32_t c1 = journal_block_calculate_checksum(&b); journal_block_set_data(&b, d2, 100); uint32_t c2 = journal_block_calculate_checksum(&b); if (c1 != c2) { printf("PASS\\n"); passed++; } else printf("FAIL\\n"); }
    printf("\\nScore: %d/%d\\n", passed, total);
    return 0;
}
```

**Scoring:** Total 3 points, Pass threshold 3/3 (100%)
'''

basic_impl["question_03.txt"] = '''## Task: Circular Log Buffer Implementation
**Language:** C
**Difficulty:** Medium
**Topics:** Journaling, Circular Buffer, Crash Consistency

Implement a circular log buffer for journaling with checkpoint support.

**Provided Code Structure:**

```c
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdbool.h>
#include <stdint.h>

#define MAX_ENTRY_SIZE 256

typedef struct {
    uint8_t data[MAX_ENTRY_SIZE];
    size_t data_len;
    bool checkpointed;
} LogEntry;

typedef struct {
    int capacity;
    LogEntry *entries;
    int head, tail, count;
} CircularLog;

void circular_log_init(CircularLog *log, int capacity);
void circular_log_destroy(CircularLog *log);
int circular_log_append(CircularLog *log, const uint8_t *entry, size_t len);
bool circular_log_read(CircularLog *log, int position, uint8_t *out_data, size_t *out_len);
bool circular_log_checkpoint(CircularLog *log, int position);
int circular_log_get_active_count(CircularLog *log);
bool circular_log_is_full(CircularLog *log);
int circular_log_space_available(CircularLog *log);
```

**Your Task:**

```c
__STUDENT_CODE__
```

**Test Harness:**

```c
int main() {
    int passed = 0, total = 6;
    printf("Test 1: Basic append and read... ");
    { CircularLog log; circular_log_init(&log, 4); int p = circular_log_append(&log, (uint8_t*)"e1", 2); uint8_t buf[256]; size_t len; if (p >= 0 && circular_log_read(&log, p, buf, &len)) { printf("PASS\\n"); passed++; } else printf("FAIL\\n"); circular_log_destroy(&log); }
    printf("Test 2: Second entry... ");
    { CircularLog log; circular_log_init(&log, 4); circular_log_append(&log, (uint8_t*)"a", 1); int p = circular_log_append(&log, (uint8_t*)"b", 1); if (p >= 0) { printf("PASS\\n"); passed++; } else printf("FAIL\\n"); circular_log_destroy(&log); }
    printf("Test 3: Space tracking... ");
    { CircularLog log; circular_log_init(&log, 4); circular_log_append(&log, (uint8_t*)"a", 1); circular_log_append(&log, (uint8_t*)"b", 1); if (circular_log_space_available(&log) == 2) { printf("PASS\\n"); passed++; } else printf("FAIL\\n"); circular_log_destroy(&log); }
    printf("Test 4: Checkpoint frees space... ");
    { CircularLog log; circular_log_init(&log, 4); int p = circular_log_append(&log, (uint8_t*)"a", 1); circular_log_append(&log, (uint8_t*)"b", 1); circular_log_checkpoint(&log, p); if (circular_log_get_active_count(&log) == 1) { printf("PASS\\n"); passed++; } else printf("FAIL\\n"); circular_log_destroy(&log); }
    printf("Test 5: Full detection... ");
    { CircularLog log; circular_log_init(&log, 2); circular_log_append(&log, (uint8_t*)"a", 1); circular_log_append(&log, (uint8_t*)"b", 1); if (circular_log_is_full(&log)) { printf("PASS\\n"); passed++; } else printf("FAIL\\n"); circular_log_destroy(&log); }
    printf("Test 6: Wrap around... ");
    { CircularLog log; circular_log_init(&log, 2); int p = circular_log_append(&log, (uint8_t*)"x", 1); circular_log_append(&log, (uint8_t*)"y", 1); circular_log_checkpoint(&log, p+1); if (circular_log_append(&log, (uint8_t*)"w", 1) >= 0) { printf("PASS\\n"); passed++; } else printf("FAIL\\n"); circular_log_destroy(&log); }
    printf("\\nScore: %d/%d\\n", passed, total);
    return 0;
}
```

**Scoring:** Total 6 points, Pass threshold 5/6 (83%)
'''

basic_impl["question_04.txt"] = '''## Task: Recovery Manager Implementation
**Language:** C
**Difficulty:** Hard
**Topics:** Recovery, Redo Logging, Crash Consistency

Implement a recovery manager that replays committed transactions.

**Provided Code Structure:**

```c
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdbool.h>
#include <stdint.h>

#define MAX_LOG_RECORDS 256
#define MAX_DATA_SIZE 256

typedef enum { REC_BEGIN, REC_WRITE, REC_COMMIT, REC_ABORT } RecordType;

typedef struct {
    RecordType type;
    int txn_id;
    int block_id;
    uint8_t data[MAX_DATA_SIZE];
    size_t data_len;
} LogRecord;

typedef struct {
    int block_id;
    uint8_t data[MAX_DATA_SIZE];
    size_t data_len;
} ReplayWrite;

typedef struct {
    LogRecord records[MAX_LOG_RECORDS];
    int record_count;
    int committed_txns[64];
    int committed_count;
    int aborted_txns[64];
    int aborted_count;
} RecoveryManager;

void recovery_init(RecoveryManager *rm);
void recovery_add_record(RecoveryManager *rm, RecordType type, int txn_id, int block_id, const uint8_t *data, size_t len);
int recovery_recover(RecoveryManager *rm, ReplayWrite *out_writes, int max_writes);
bool recovery_is_committed(RecoveryManager *rm, int txn_id);
bool recovery_is_aborted(RecoveryManager *rm, int txn_id);
```

**Your Task:**

```c
__STUDENT_CODE__
```

**Test Harness:**

```c
int main() {
    int passed = 0, total = 5;
    printf("Test 1: Committed transaction replayed... ");
    { RecoveryManager rm; recovery_init(&rm); recovery_add_record(&rm, REC_BEGIN, 1, 0, NULL, 0); recovery_add_record(&rm, REC_WRITE, 1, 0, (uint8_t*)"c", 1); recovery_add_record(&rm, REC_COMMIT, 1, 0, NULL, 0); ReplayWrite w[10]; if (recovery_recover(&rm, w, 10) == 1) { printf("PASS\\n"); passed++; } else printf("FAIL\\n"); }
    printf("Test 2: Committed txn in set... ");
    { RecoveryManager rm; recovery_init(&rm); recovery_add_record(&rm, REC_BEGIN, 1, 0, NULL, 0); recovery_add_record(&rm, REC_COMMIT, 1, 0, NULL, 0); recovery_recover(&rm, NULL, 0); if (recovery_is_committed(&rm, 1)) { printf("PASS\\n"); passed++; } else printf("FAIL\\n"); }
    printf("Test 3: Aborted not replayed... ");
    { RecoveryManager rm; recovery_init(&rm); recovery_add_record(&rm, REC_BEGIN, 2, 0, NULL, 0); recovery_add_record(&rm, REC_WRITE, 2, 1, (uint8_t*)"a", 1); recovery_add_record(&rm, REC_ABORT, 2, 0, NULL, 0); if (recovery_recover(&rm, NULL, 0) == 0) { printf("PASS\\n"); passed++; } else printf("FAIL\\n"); }
    printf("Test 4: Aborted in set... ");
    { RecoveryManager rm; recovery_init(&rm); recovery_add_record(&rm, REC_BEGIN, 2, 0, NULL, 0); recovery_add_record(&rm, REC_ABORT, 2, 0, NULL, 0); recovery_recover(&rm, NULL, 0); if (recovery_is_aborted(&rm, 2)) { printf("PASS\\n"); passed++; } else printf("FAIL\\n"); }
    printf("Test 5: Uncommitted not replayed... ");
    { RecoveryManager rm; recovery_init(&rm); recovery_add_record(&rm, REC_BEGIN, 3, 0, NULL, 0); recovery_add_record(&rm, REC_WRITE, 3, 2, (uint8_t*)"u", 1); if (recovery_recover(&rm, NULL, 0) == 0) { printf("PASS\\n"); passed++; } else printf("FAIL\\n"); }
    printf("\\nScore: %d/%d\\n", passed, total);
    return 0;
}
```

**Scoring:** Total 5 points, Pass threshold 4/5 (80%)
'''

basic_impl["question_05.txt"] = '''## Task: FSCK Bitmap Checker Implementation
**Language:** C
**Difficulty:** Medium
**Topics:** fsck, Consistency Checking, Crash Consistency

Implement a bitmap consistency checker for file system checking.

**Provided Code Structure:**

```c
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdbool.h>
#include <stdint.h>

#define MAX_BLOCKS 1024
#define MAX_INODES 256

typedef struct {
    int total_blocks;
    bool bitmap[MAX_BLOCKS];
    int block_usage[MAX_BLOCKS];
    int leak_count;
    int orphan_count;
    int dup_count;
} BitmapChecker;

void bitmap_checker_init(BitmapChecker *bc, int total_blocks);
void bitmap_checker_set_bitmap(BitmapChecker *bc, int block_id, bool allocated);
void bitmap_checker_mark_in_use(BitmapChecker *bc, int block_id, int inode_id);
bool bitmap_checker_check(BitmapChecker *bc);
int bitmap_checker_fix(BitmapChecker *bc);
```

**Your Task:**

```c
__STUDENT_CODE__
```

**Test Harness:**

```c
int main() {
    int passed = 0, total = 4;
    printf("Test 1: Space leak detection... ");
    { BitmapChecker bc; bitmap_checker_init(&bc, 10); bitmap_checker_set_bitmap(&bc, 0, false); bitmap_checker_mark_in_use(&bc, 0, 1); bitmap_checker_check(&bc); if (bc.leak_count > 0) { printf("PASS\\n"); passed++; } else printf("FAIL\\n"); }
    printf("Test 2: Orphan allocation detection... ");
    { BitmapChecker bc; bitmap_checker_init(&bc, 10); bitmap_checker_set_bitmap(&bc, 0, true); bitmap_checker_check(&bc); if (bc.orphan_count > 0) { printf("PASS\\n"); passed++; } else printf("FAIL\\n"); }
    printf("Test 3: Duplicate reference detection... ");
    { BitmapChecker bc; bitmap_checker_init(&bc, 10); bitmap_checker_set_bitmap(&bc, 0, true); bitmap_checker_mark_in_use(&bc, 0, 1); bitmap_checker_mark_in_use(&bc, 0, 2); bitmap_checker_check(&bc); if (bc.dup_count > 0) { printf("PASS\\n"); passed++; } else printf("FAIL\\n"); }
    printf("Test 4: Consistent state... ");
    { BitmapChecker bc; bitmap_checker_init(&bc, 10); bitmap_checker_set_bitmap(&bc, 0, true); bitmap_checker_set_bitmap(&bc, 1, false); bitmap_checker_mark_in_use(&bc, 0, 1); if (bitmap_checker_check(&bc)) { printf("PASS\\n"); passed++; } else printf("FAIL\\n"); }
    printf("\\nScore: %d/%d\\n", passed, total);
    return 0;
}
```

**Scoring:** Total 4 points, Pass threshold 3/4 (75%)
'''

basic_impl["question_06.txt"] = '''## Task: Transaction Batching Implementation
**Language:** C
**Difficulty:** Medium
**Topics:** Journaling, Batching, Crash Consistency

Implement transaction batching to improve journal efficiency.

**Provided Code Structure:**

```c
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdbool.h>
#include <stdint.h>

#define MAX_BATCH_SIZE 16
#define MAX_BATCHES 32

typedef struct {
    int batch_id;
    int txn_ids[MAX_BATCH_SIZE];
    int txn_count;
    bool committed;
} Batch;

typedef struct {
    int max_batch_size;
    Batch batches[MAX_BATCHES];
    int batch_count;
    int current_batch;
} TransactionBatcher;

void batcher_init(TransactionBatcher *b, int max_batch_size, int max_wait_ms);
int batcher_add_transaction(TransactionBatcher *b, int txn_id, int block_id, const uint8_t *data, size_t len);
bool batcher_get_batch(TransactionBatcher *b, int batch_id, Batch *out_batch);
bool batcher_commit_batch(TransactionBatcher *b, int batch_id);
```

**Your Task:**

```c
__STUDENT_CODE__
```

**Test Harness:**

```c
int main() {
    int passed = 0, total = 5;
    printf("Test 1: Same batch... ");
    { TransactionBatcher b; batcher_init(&b, 3, 100); int b1 = batcher_add_transaction(&b, 1, 0, (uint8_t*)"a", 1); int b2 = batcher_add_transaction(&b, 2, 1, (uint8_t*)"b", 1); if (b1 == b2) { printf("PASS\\n"); passed++; } else printf("FAIL\\n"); }
    printf("Test 2: Batch contains both... ");
    { TransactionBatcher b; batcher_init(&b, 3, 100); int bid = batcher_add_transaction(&b, 1, 0, (uint8_t*)"a", 1); batcher_add_transaction(&b, 2, 1, (uint8_t*)"b", 1); Batch batch; batcher_get_batch(&b, bid, &batch); if (batch.txn_count >= 2) { printf("PASS\\n"); passed++; } else printf("FAIL\\n"); }
    printf("Test 3: Batch commit... ");
    { TransactionBatcher b; batcher_init(&b, 3, 100); int bid = batcher_add_transaction(&b, 1, 0, (uint8_t*)"a", 1); if (batcher_commit_batch(&b, bid)) { printf("PASS\\n"); passed++; } else printf("FAIL\\n"); }
    printf("Test 4: Committed flag... ");
    { TransactionBatcher b; batcher_init(&b, 3, 100); int bid = batcher_add_transaction(&b, 1, 0, (uint8_t*)"a", 1); batcher_commit_batch(&b, bid); Batch batch; batcher_get_batch(&b, bid, &batch); if (batch.committed) { printf("PASS\\n"); passed++; } else printf("FAIL\\n"); }
    printf("Test 5: New batch after full... ");
    { TransactionBatcher b; batcher_init(&b, 2, 100); batcher_add_transaction(&b, 1, 0, (uint8_t*)"a", 1); batcher_add_transaction(&b, 2, 1, (uint8_t*)"b", 1); int b3 = batcher_add_transaction(&b, 3, 2, (uint8_t*)"c", 1); if (b3 != 0) { printf("PASS\\n"); passed++; } else printf("FAIL\\n"); }
    printf("\\nScore: %d/%d\\n", passed, total);
    return 0;
}
```

**Scoring:** Total 5 points, Pass threshold 4/5 (80%)
'''

basic_impl["question_07.txt"] = '''## Task: Write-Ahead Log Writer Implementation
**Language:** C
**Difficulty:** Medium
**Topics:** Write-Ahead Logging, Durability, Crash Consistency

Implement a Write-Ahead Log (WAL) writer with proper ordering.

**Provided Code Structure:**

```c
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdbool.h>
#include <stdint.h>

#define MAX_RECORDS 256
#define MAX_DATA_SIZE 256

typedef struct {
    int lsn;
    char record_type[32];
    uint8_t data[MAX_DATA_SIZE];
    size_t data_len;
} WALRecord;

typedef struct {
    WALRecord records[MAX_RECORDS];
    int record_count;
    int last_lsn;
    int truncate_lsn;
} WALWriter;

void wal_init(WALWriter *wal, const char *log_path);
bool wal_write_record(WALWriter *wal, int lsn, const char *record_type, const uint8_t *data, size_t len);
bool wal_flush(WALWriter *wal);
int wal_get_last_lsn(WALWriter *wal);
int wal_read_from_lsn(WALWriter *wal, int start_lsn, WALRecord *out, int max);
bool wal_truncate_before(WALWriter *wal, int lsn);
```

**Your Task:**

```c
__STUDENT_CODE__
```

**Test Harness:**

```c
int main() {
    int passed = 0, total = 5;
    printf("Test 1: Write record... ");
    { WALWriter wal; wal_init(&wal, "/tmp/wal"); if (wal_write_record(&wal, 1, "WRITE", (uint8_t*)"d", 1)) { printf("PASS\\n"); passed++; } else printf("FAIL\\n"); }
    printf("Test 2: Second record... ");
    { WALWriter wal; wal_init(&wal, "/tmp/wal"); wal_write_record(&wal, 1, "WRITE", (uint8_t*)"d", 1); if (wal_write_record(&wal, 2, "COMMIT", NULL, 0)) { printf("PASS\\n"); passed++; } else printf("FAIL\\n"); }
    printf("Test 3: Get last LSN... ");
    { WALWriter wal; wal_init(&wal, "/tmp/wal"); wal_write_record(&wal, 1, "WRITE", (uint8_t*)"d", 1); wal_write_record(&wal, 2, "COMMIT", NULL, 0); if (wal_get_last_lsn(&wal) == 2) { printf("PASS\\n"); passed++; } else printf("FAIL\\n"); }
    printf("Test 4: Read records... ");
    { WALWriter wal; wal_init(&wal, "/tmp/wal"); wal_write_record(&wal, 1, "W", (uint8_t*)"a", 1); wal_write_record(&wal, 2, "C", NULL, 0); WALRecord r[10]; if (wal_read_from_lsn(&wal, 1, r, 10) == 2) { printf("PASS\\n"); passed++; } else printf("FAIL\\n"); }
    printf("Test 5: Truncation... ");
    { WALWriter wal; wal_init(&wal, "/tmp/wal"); wal_write_record(&wal, 1, "W", (uint8_t*)"a", 1); wal_write_record(&wal, 2, "C", NULL, 0); wal_truncate_before(&wal, 2); WALRecord r[10]; if (wal_read_from_lsn(&wal, 1, r, 10) == 1) { printf("PASS\\n"); passed++; } else printf("FAIL\\n"); }
    printf("\\nScore: %d/%d\\n", passed, total);
    return 0;
}
```

**Scoring:** Total 5 points, Pass threshold 4/5 (80%)
'''

basic_impl["question_08.txt"] = '''## Task: Soft Updates Dependency Tracker
**Language:** C
**Difficulty:** Hard
**Topics:** Soft Updates, Dependency Tracking, Crash Consistency

Implement a dependency tracker for soft updates ordering.

**Provided Code Structure:**

```c
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdbool.h>
#include <stdint.h>

#define MAX_BLOCKS 256
#define MAX_DEPS 64

typedef struct {
    int deps[MAX_BLOCKS][MAX_DEPS];
    int dep_count[MAX_BLOCKS];
    bool written[MAX_BLOCKS];
} SoftUpdatesTracker;

void soft_updates_init(SoftUpdatesTracker *t);
void soft_updates_add_dependency(SoftUpdatesTracker *t, int block_a, int block_b);
bool soft_updates_can_write(SoftUpdatesTracker *t, int block_id);
void soft_updates_mark_written(SoftUpdatesTracker *t, int block_id);
int soft_updates_get_write_order(SoftUpdatesTracker *t, int *out_order, int max);
bool soft_updates_has_cycle(SoftUpdatesTracker *t);
```

**Your Task:**

```c
__STUDENT_CODE__
```

**Test Harness:**

```c
int main() {
    int passed = 0, total = 5;
    printf("Test 1: Valid write order... ");
    { SoftUpdatesTracker t; soft_updates_init(&t); soft_updates_add_dependency(&t, 1, 2); soft_updates_add_dependency(&t, 2, 3); int order[10]; int c = soft_updates_get_write_order(&t, order, 10); if (c >= 3) { printf("PASS\\n"); passed++; } else printf("FAIL\\n"); }
    printf("Test 2: Cannot write before dep... ");
    { SoftUpdatesTracker t; soft_updates_init(&t); soft_updates_add_dependency(&t, 1, 2); if (!soft_updates_can_write(&t, 2)) { printf("PASS\\n"); passed++; } else printf("FAIL\\n"); }
    printf("Test 3: Can write after dep... ");
    { SoftUpdatesTracker t; soft_updates_init(&t); soft_updates_add_dependency(&t, 1, 2); soft_updates_mark_written(&t, 1); if (soft_updates_can_write(&t, 2)) { printf("PASS\\n"); passed++; } else printf("FAIL\\n"); }
    printf("Test 4: Cycle detection... ");
    { SoftUpdatesTracker t; soft_updates_init(&t); soft_updates_add_dependency(&t, 1, 2); soft_updates_add_dependency(&t, 2, 3); soft_updates_add_dependency(&t, 3, 1); if (soft_updates_has_cycle(&t)) { printf("PASS\\n"); passed++; } else printf("FAIL\\n"); }
    printf("Test 5: No order with cycle... ");
    { SoftUpdatesTracker t; soft_updates_init(&t); soft_updates_add_dependency(&t, 1, 2); soft_updates_add_dependency(&t, 2, 1); int order[10]; if (soft_updates_get_write_order(&t, order, 10) == 0) { printf("PASS\\n"); passed++; } else printf("FAIL\\n"); }
    printf("\\nScore: %d/%d\\n", passed, total);
    return 0;
}
```

**Scoring:** Total 5 points, Pass threshold 4/5 (80%)
'''

basic_impl["question_09.txt"] = '''## Task: Copy-on-Write Block Manager
**Language:** C
**Difficulty:** Hard
**Topics:** Copy-on-Write, Atomic Updates, Crash Consistency

Implement a Copy-on-Write block manager for atomic updates.

**Provided Code Structure:**

```c
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdbool.h>
#include <stdint.h>

#define BLOCK_SIZE 4096
#define MAX_BLOCKS 256

typedef struct {
    uint8_t blocks[MAX_BLOCKS][BLOCK_SIZE];
    int logical_to_physical[MAX_BLOCKS];
    int pending_phys[MAX_BLOCKS];
    bool has_pending[MAX_BLOCKS];
    int total_blocks;
    int free_count;
} COWBlockManager;

void cow_init(COWBlockManager *mgr, int total_blocks);
bool cow_read_block(COWBlockManager *mgr, int block_id, uint8_t *out);
int cow_write_block(COWBlockManager *mgr, int block_id, const uint8_t *data);
bool cow_commit(COWBlockManager *mgr);
bool cow_abort(COWBlockManager *mgr);
int cow_get_block_mapping(COWBlockManager *mgr, int logical);
int cow_get_free_count(COWBlockManager *mgr);
```

**Your Task:**

```c
__STUDENT_CODE__
```

**Test Harness:**

```c
int main() {
    int passed = 0, total = 4;
    printf("Test 1: COW allocates new block... ");
    { COWBlockManager m; cow_init(&m, 100); int old = cow_get_block_mapping(&m, 0); uint8_t d[BLOCK_SIZE]; int new = cow_write_block(&m, 0, d); if (new != old && new >= 0) { printf("PASS\\n"); passed++; } else printf("FAIL\\n"); }
    printf("Test 2: Commit updates mapping... ");
    { COWBlockManager m; cow_init(&m, 100); uint8_t d[BLOCK_SIZE]; int new = cow_write_block(&m, 0, d); cow_commit(&m); if (cow_get_block_mapping(&m, 0) == new) { printf("PASS\\n"); passed++; } else printf("FAIL\\n"); }
    printf("Test 3: Read after commit... ");
    { COWBlockManager m; cow_init(&m, 100); uint8_t wd[BLOCK_SIZE], rd[BLOCK_SIZE]; memset(wd, 'X', BLOCK_SIZE); cow_write_block(&m, 0, wd); cow_commit(&m); cow_read_block(&m, 0, rd); if (memcmp(wd, rd, BLOCK_SIZE) == 0) { printf("PASS\\n"); passed++; } else printf("FAIL\\n"); }
    printf("Test 4: Abort restores free... ");
    { COWBlockManager m; cow_init(&m, 100); int fb = cow_get_free_count(&m); uint8_t d[BLOCK_SIZE]; cow_write_block(&m, 0, d); cow_abort(&m); if (cow_get_free_count(&m) == fb) { printf("PASS\\n"); passed++; } else printf("FAIL\\n"); }
    printf("\\nScore: %d/%d\\n", passed, total);
    return 0;
}
```

**Scoring:** Total 4 points, Pass threshold 3/4 (75%)
'''

basic_impl["question_10.txt"] = '''## Task: Revoke Record Manager
**Language:** C
**Difficulty:** Hard
**Topics:** Journaling, Revoke Records, Crash Consistency

Implement a revoke record manager for safe journal replay.

**Provided Code Structure:**

```c
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdbool.h>
#include <stdint.h>

#define MAX_REVOKES 256

typedef struct {
    int block_id;
    int txn_id;
} RevokeRecord;

typedef struct {
    RevokeRecord revokes[MAX_REVOKES];
    int revoke_count;
} RevokeManager;

void revoke_init(RevokeManager *rm);
void revoke_add(RevokeManager *rm, int block_id, int txn_id);
bool revoke_should_replay(RevokeManager *rm, int block_id, int from_txn_id);
bool revoke_is_block_revoked(RevokeManager *rm, int block_id);
int revoke_clear_before(RevokeManager *rm, int txn_id);
```

**Your Task:**

```c
__STUDENT_CODE__
```

**Test Harness:**

```c
int main() {
    int passed = 0, total = 5;
    printf("Test 1: Revoke prevents older replay... ");
    { RevokeManager rm; revoke_init(&rm); revoke_add(&rm, 5, 100); if (!revoke_should_replay(&rm, 5, 50)) { printf("PASS\\n"); passed++; } else printf("FAIL\\n"); }
    printf("Test 2: Newer still replays... ");
    { RevokeManager rm; revoke_init(&rm); revoke_add(&rm, 5, 100); if (revoke_should_replay(&rm, 5, 150)) { printf("PASS\\n"); passed++; } else printf("FAIL\\n"); }
    printf("Test 3: Non-revoked replays... ");
    { RevokeManager rm; revoke_init(&rm); revoke_add(&rm, 5, 100); if (revoke_should_replay(&rm, 6, 50)) { printf("PASS\\n"); passed++; } else printf("FAIL\\n"); }
    printf("Test 4: Block is revoked... ");
    { RevokeManager rm; revoke_init(&rm); revoke_add(&rm, 5, 100); if (revoke_is_block_revoked(&rm, 5)) { printf("PASS\\n"); passed++; } else printf("FAIL\\n"); }
    printf("Test 5: Multiple revokes... ");
    { RevokeManager rm; revoke_init(&rm); revoke_add(&rm, 5, 100); revoke_add(&rm, 5, 200); if (!revoke_should_replay(&rm, 5, 150)) { printf("PASS\\n"); passed++; } else printf("FAIL\\n"); }
    printf("\\nScore: %d/%d\\n", passed, total);
    return 0;
}
```

**Scoring:** Total 5 points, Pass threshold 4/5 (80%)
'''

basic_impl["question_11.txt"] = '''## Task: Checkpoint Manager Implementation
**Language:** C
**Difficulty:** Medium
**Topics:** Journaling, Checkpointing, Crash Consistency

Implement a checkpoint manager for journal cleanup.

**Provided Code Structure:**

```c
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdbool.h>
#include <stdint.h>

#define MAX_PENDING 256

typedef struct {
    int txn_id;
    int journal_pos;
    int dest_block;
    bool checkpointed;
} PendingWrite;

typedef struct {
    int journal_size;
    PendingWrite pending[MAX_PENDING];
    int pending_count;
    int checkpoint_id;
} CheckpointManager;

void checkpoint_init(CheckpointManager *cm, int journal_size);
void checkpoint_add_pending(CheckpointManager *cm, int txn_id, int journal_pos, int dest_block, const uint8_t *data, size_t len);
int checkpoint_start(CheckpointManager *cm);
bool checkpoint_write(CheckpointManager *cm, int txn_id, int dest_block);
int checkpoint_complete(CheckpointManager *cm, int checkpoint_id);
int checkpoint_get_pending_count(CheckpointManager *cm);
```

**Your Task:**

```c
__STUDENT_CODE__
```

**Test Harness:**

```c
int main() {
    int passed = 0, total = 5;
    printf("Test 1: Track pending... ");
    { CheckpointManager cm; checkpoint_init(&cm, 1000); checkpoint_add_pending(&cm, 1, 0, 100, (uint8_t*)"t", 1); if (checkpoint_get_pending_count(&cm) == 1) { printf("PASS\\n"); passed++; } else printf("FAIL\\n"); }
    printf("Test 2: Start checkpoint... ");
    { CheckpointManager cm; checkpoint_init(&cm, 1000); checkpoint_add_pending(&cm, 1, 0, 100, (uint8_t*)"t", 1); if (checkpoint_start(&cm) >= 0) { printf("PASS\\n"); passed++; } else printf("FAIL\\n"); }
    printf("Test 3: Checkpoint write... ");
    { CheckpointManager cm; checkpoint_init(&cm, 1000); checkpoint_add_pending(&cm, 1, 0, 100, (uint8_t*)"t", 1); checkpoint_start(&cm); if (checkpoint_write(&cm, 1, 100)) { printf("PASS\\n"); passed++; } else printf("FAIL\\n"); }
    printf("Test 4: Complete clears pending... ");
    { CheckpointManager cm; checkpoint_init(&cm, 1000); checkpoint_add_pending(&cm, 1, 0, 100, (uint8_t*)"t", 1); int cp = checkpoint_start(&cm); checkpoint_write(&cm, 1, 100); checkpoint_complete(&cm, cp); if (checkpoint_get_pending_count(&cm) == 0) { printf("PASS\\n"); passed++; } else printf("FAIL\\n"); }
    printf("Test 5: Multiple pending... ");
    { CheckpointManager cm; checkpoint_init(&cm, 1000); checkpoint_add_pending(&cm, 1, 0, 100, (uint8_t*)"a", 1); checkpoint_add_pending(&cm, 1, 10, 101, (uint8_t*)"b", 1); checkpoint_add_pending(&cm, 2, 20, 102, (uint8_t*)"c", 1); if (checkpoint_get_pending_count(&cm) == 3) { printf("PASS\\n"); passed++; } else printf("FAIL\\n"); }
    printf("\\nScore: %d/%d\\n", passed, total);
    return 0;
}
```

**Scoring:** Total 5 points, Pass threshold 4/5 (80%)
'''

basic_impl["question_12.txt"] = '''## Task: Crash Injection Tester
**Language:** C
**Difficulty:** Medium
**Topics:** Testing, Crash Simulation, Crash Consistency

Implement a crash injection framework for testing crash consistency.

**Provided Code Structure:**

```c
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdbool.h>
#include <stdint.h>

#define MAX_BLOCKS 256
#define BLOCK_SIZE 256

typedef enum { OP_WRITE, OP_SYNC, OP_READ } OpType;

typedef struct {
    uint8_t blocks[MAX_BLOCKS][BLOCK_SIZE];
    bool valid[MAX_BLOCKS];
} MockStorage;

typedef struct {
    MockStorage *storage;
    OpType crash_op;
    int crash_count;
    int op_counters[3];
    bool crashed;
    uint8_t pending[MAX_BLOCKS][BLOCK_SIZE];
    bool has_pending[MAX_BLOCKS];
} CrashInjector;

void crash_injector_init(CrashInjector *ci, MockStorage *storage);
void crash_injector_set_crash_point(CrashInjector *ci, OpType op, int count);
bool crash_injector_write(CrashInjector *ci, int block_id, const uint8_t *data);
bool crash_injector_sync(CrashInjector *ci);
bool crash_injector_has_crashed(CrashInjector *ci);
bool crash_injector_get_persisted(CrashInjector *ci, int block_id, uint8_t *out);
void crash_injector_reset(CrashInjector *ci);
```

**Your Task:**

```c
__STUDENT_CODE__
```

**Test Harness:**

```c
int main() {
    int passed = 0, total = 4;
    printf("Test 1: Crash after N writes... ");
    { MockStorage s = {0}; CrashInjector ci; crash_injector_init(&ci, &s); crash_injector_set_crash_point(&ci, OP_WRITE, 2); crash_injector_write(&ci, 0, (uint8_t*)"a"); crash_injector_write(&ci, 1, (uint8_t*)"b"); if (crash_injector_has_crashed(&ci)) { printf("PASS\\n"); passed++; } else printf("FAIL\\n"); }
    printf("Test 2: Check persisted... ");
    { MockStorage s = {0}; CrashInjector ci; crash_injector_init(&ci, &s); crash_injector_set_crash_point(&ci, OP_WRITE, 3); uint8_t d[BLOCK_SIZE] = "a"; crash_injector_write(&ci, 0, d); crash_injector_sync(&ci); uint8_t buf[BLOCK_SIZE]; if (crash_injector_get_persisted(&ci, 0, buf) && buf[0] == 'a') { printf("PASS\\n"); passed++; } else printf("FAIL\\n"); }
    printf("Test 3: Reset... ");
    { MockStorage s = {0}; CrashInjector ci; crash_injector_init(&ci, &s); crash_injector_set_crash_point(&ci, OP_WRITE, 1); crash_injector_write(&ci, 0, (uint8_t*)"x"); crash_injector_reset(&ci); if (!crash_injector_has_crashed(&ci)) { printf("PASS\\n"); passed++; } else printf("FAIL\\n"); }
    printf("Test 4: Crash on sync... ");
    { MockStorage s = {0}; CrashInjector ci; crash_injector_init(&ci, &s); crash_injector_set_crash_point(&ci, OP_SYNC, 1); crash_injector_write(&ci, 0, (uint8_t*)"t"); crash_injector_sync(&ci); if (crash_injector_has_crashed(&ci)) { printf("PASS\\n"); passed++; } else printf("FAIL\\n"); }
    printf("\\nScore: %d/%d\\n", passed, total);
    return 0;
}
```

**Scoring:** Total 4 points, Pass threshold 3/4 (75%)
'''

# Write all basic_implementation files
for name, content in basic_impl.items():
    path = os.path.join(BASE, "basic_implementation", name)
    with open(path, 'w') as f:
        f.write(content)
    print(f"Written: {name}")

print("\nAll basic_implementation questions fixed!")
