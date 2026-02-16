#!/usr/bin/env python3
"""
Script to fix log_structured_fs new_feature_development questions:
- Convert to C language with test harness
- Include __STUDENT_CODE__ placeholder
- Add proper LFS structures
"""

import os

BASE_DIR = "/home/daixuan2/Storage-System-Design-Benchmark/synthetic_task_generation/generated_questions/claude-code-round0/log_structured_fs"

NEW_FEATURE_QUESTIONS = {
    "question_01.txt": '''# New Feature Development Question 1: Snapshot Support
**Type:** FUNCTIONAL_TEST
**Difficulty:** Hard
**Topics:** LFS, Snapshots, Copy-on-Write
**Language:** C

**Task:**
Implement snapshot support for LFS leveraging its never-overwrite property. Snapshots can be created by protecting segments from garbage collection.

**Required Implementation:**
```c
#include <stdint.h>
#include <stdbool.h>
#include <string.h>

#define MAX_SNAPSHOTS 8
#define MAX_FILES 32
#define MAX_SEGMENTS 16
#define MAX_NAME_LEN 31

typedef struct {
    char name[MAX_NAME_LEN + 1];
    int32_t segment;
    int32_t version;
    bool valid;
} FileEntry;

typedef struct {
    char name[MAX_NAME_LEN + 1];
    FileEntry files[MAX_FILES];
    uint32_t protected_segments;  /* Bitmask of protected segments */
    bool valid;
} Snapshot;

typedef struct {
    FileEntry current_files[MAX_FILES];
    Snapshot snapshots[MAX_SNAPSHOTS];
    int num_snapshots;
    int current_segment;
} LFSSnapshot;

/* Initialize LFS with snapshot support */
void lfs_snap_init(LFSSnapshot *lfs);

/* Write file (returns segment written to) */
int lfs_snap_write(LFSSnapshot *lfs, const char *filename, int32_t version);

/* Read file version. snapshot=NULL for current. Returns -1 if not found */
int32_t lfs_snap_read(LFSSnapshot *lfs, const char *filename, const char *snapshot);

/* Create snapshot. Returns true if successful */
bool lfs_snap_create(LFSSnapshot *lfs, const char *name);

/* Delete snapshot. Returns true if successful */
bool lfs_snap_delete(LFSSnapshot *lfs, const char *name);

/* Get protected segments bitmask (all snapshots combined) */
uint32_t lfs_snap_get_protected(LFSSnapshot *lfs);

/* Count number of snapshots */
int lfs_snap_count(LFSSnapshot *lfs);
```

**Test Harness:**
```c
#include <stdio.h>
#include <stdint.h>
#include <stdbool.h>
#include <string.h>

#define MAX_SNAPSHOTS 8
#define MAX_FILES 32
#define MAX_SEGMENTS 16
#define MAX_NAME_LEN 31

typedef struct {
    char name[MAX_NAME_LEN + 1];
    int32_t segment;
    int32_t version;
    bool valid;
} FileEntry;

typedef struct {
    char name[MAX_NAME_LEN + 1];
    FileEntry files[MAX_FILES];
    uint32_t protected_segments;
    bool valid;
} Snapshot;

typedef struct {
    FileEntry current_files[MAX_FILES];
    Snapshot snapshots[MAX_SNAPSHOTS];
    int num_snapshots;
    int current_segment;
} LFSSnapshot;

/* Student's implementation */
__STUDENT_CODE__

int main() {
    int passed = 0;
    LFSSnapshot lfs;

    /* Test 1: Create snapshot and read old version */
    lfs_snap_init(&lfs);
    lfs_snap_write(&lfs, "file1.txt", 100);
    lfs_snap_create(&lfs, "snap1");
    lfs_snap_write(&lfs, "file1.txt", 200);
    if (lfs_snap_read(&lfs, "file1.txt", NULL) == 200 &&
        lfs_snap_read(&lfs, "file1.txt", "snap1") == 100) {
        printf("Test 1 (snapshot read): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (snapshot read): FAIL\\n");
    }

    /* Test 2: Multiple snapshots */
    lfs_snap_init(&lfs);
    lfs_snap_write(&lfs, "doc.txt", 1);
    lfs_snap_create(&lfs, "v1");
    lfs_snap_write(&lfs, "doc.txt", 2);
    lfs_snap_create(&lfs, "v2");
    lfs_snap_write(&lfs, "doc.txt", 3);
    if (lfs_snap_read(&lfs, "doc.txt", "v1") == 1 &&
        lfs_snap_read(&lfs, "doc.txt", "v2") == 2 &&
        lfs_snap_read(&lfs, "doc.txt", NULL) == 3) {
        printf("Test 2 (multiple snapshots): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (multiple snapshots): FAIL\\n");
    }

    /* Test 3: Duplicate snapshot name rejected */
    lfs_snap_init(&lfs);
    if (lfs_snap_create(&lfs, "dup") == true &&
        lfs_snap_create(&lfs, "dup") == false) {
        printf("Test 3 (duplicate rejected): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (duplicate rejected): FAIL\\n");
    }

    /* Test 4: Delete snapshot */
    lfs_snap_init(&lfs);
    lfs_snap_create(&lfs, "temp");
    if (lfs_snap_count(&lfs) == 1 &&
        lfs_snap_delete(&lfs, "temp") == true &&
        lfs_snap_count(&lfs) == 0) {
        printf("Test 4 (delete snapshot): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (delete snapshot): FAIL\\n");
    }

    /* Test 5: Protected segments tracking */
    lfs_snap_init(&lfs);
    int seg = lfs_snap_write(&lfs, "data.txt", 42);
    lfs_snap_create(&lfs, "snap");
    uint32_t prot = lfs_snap_get_protected(&lfs);
    if (prot & (1 << seg)) {
        printf("Test 5 (protected segments): PASS\\n");
        passed++;
    } else {
        printf("Test 5 (protected segments): FAIL\\n");
    }

    /* Test 6: Non-existent snapshot read */
    if (lfs_snap_read(&lfs, "data.txt", "nonexistent") == -1) {
        printf("Test 6 (nonexistent snapshot): PASS\\n");
        passed++;
    } else {
        printf("Test 6 (nonexistent snapshot): FAIL\\n");
    }

    printf("Score: %d/6\\n", passed);
    return passed == 6 ? 0 : 1;
}
```

**Evaluation Script:**
```python
def evaluate(submission_code: str) -> dict:
    result = compile_and_run_c(submission_code, test_harness)
    return {"score": result.passed / 6, "passed": result.passed, "total": 6}
```

**Scoring:**
- Each test case: 1 point
- Total: 6 points
- Pass threshold: 5/6 (83%)
''',

    "question_02.txt": '''# New Feature Development Question 2: Incremental Checkpoint
**Type:** FUNCTIONAL_TEST
**Difficulty:** Medium
**Topics:** LFS, Checkpoint Region, Incremental Updates
**Language:** C

**Task:**
Implement incremental checkpoint updates that only write changed imap pieces to reduce checkpoint overhead.

**Required Implementation:**
```c
#include <stdint.h>
#include <stdbool.h>
#include <string.h>

#define MAX_IMAP_PIECES 16
#define INODES_PER_PIECE 64

typedef struct {
    int32_t addrs[INODES_PER_PIECE];
    bool dirty;
} ImapPiece;

typedef struct {
    ImapPiece pieces[MAX_IMAP_PIECES];
    int32_t piece_disk_addrs[MAX_IMAP_PIECES];
    uint32_t last_checkpoint_time;
    uint32_t current_time;
    int dirty_count;
    int checkpoint_count;
} IncrementalCP;

/* Initialize incremental checkpoint */
void icp_init(IncrementalCP *icp);

/* Update inode address (marks piece as dirty) */
void icp_update_inode(IncrementalCP *icp, int inode_num, int32_t disk_addr);

/* Create incremental checkpoint. Returns pieces written */
int icp_checkpoint(IncrementalCP *icp, int32_t next_disk_addr);

/* Get count of dirty pieces */
int icp_get_dirty_count(IncrementalCP *icp);

/* Get checkpoint count */
int icp_get_checkpoint_count(IncrementalCP *icp);

/* Advance time */
void icp_tick(IncrementalCP *icp);
```

**Test Harness:**
```c
#include <stdio.h>
#include <stdint.h>
#include <stdbool.h>
#include <string.h>

#define MAX_IMAP_PIECES 16
#define INODES_PER_PIECE 64

typedef struct {
    int32_t addrs[INODES_PER_PIECE];
    bool dirty;
} ImapPiece;

typedef struct {
    ImapPiece pieces[MAX_IMAP_PIECES];
    int32_t piece_disk_addrs[MAX_IMAP_PIECES];
    uint32_t last_checkpoint_time;
    uint32_t current_time;
    int dirty_count;
    int checkpoint_count;
} IncrementalCP;

/* Student's implementation */
__STUDENT_CODE__

int main() {
    int passed = 0;
    IncrementalCP icp;

    /* Test 1: Update marks piece dirty */
    icp_init(&icp);
    icp_update_inode(&icp, 0, 100);
    if (icp_get_dirty_count(&icp) == 1) {
        printf("Test 1 (dirty marking): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (dirty marking): FAIL\\n");
    }

    /* Test 2: Multiple updates to same piece */
    icp_update_inode(&icp, 1, 101);  /* Same piece as inode 0 */
    if (icp_get_dirty_count(&icp) == 1) {
        printf("Test 2 (same piece): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (same piece): FAIL\\n");
    }

    /* Test 3: Updates to different pieces */
    icp_update_inode(&icp, 64, 200);  /* Different piece */
    if (icp_get_dirty_count(&icp) == 2) {
        printf("Test 3 (diff pieces): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (diff pieces): FAIL\\n");
    }

    /* Test 4: Checkpoint clears dirty flags */
    int written = icp_checkpoint(&icp, 1000);
    if (written == 2 && icp_get_dirty_count(&icp) == 0) {
        printf("Test 4 (checkpoint clears): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (checkpoint clears): FAIL\\n");
    }

    /* Test 5: Incremental - only dirty pieces written */
    icp_update_inode(&icp, 0, 300);
    written = icp_checkpoint(&icp, 1100);
    if (written == 1) {
        printf("Test 5 (incremental): PASS\\n");
        passed++;
    } else {
        printf("Test 5 (incremental): FAIL (wrote %d)\\n", written);
    }

    /* Test 6: Checkpoint count */
    if (icp_get_checkpoint_count(&icp) == 2) {
        printf("Test 6 (checkpoint count): PASS\\n");
        passed++;
    } else {
        printf("Test 6 (checkpoint count): FAIL\\n");
    }

    printf("Score: %d/6\\n", passed);
    return passed == 6 ? 0 : 1;
}
```

**Evaluation Script:**
```python
def evaluate(submission_code: str) -> dict:
    result = compile_and_run_c(submission_code, test_harness)
    return {"score": result.passed / 6, "passed": result.passed, "total": 6}
```

**Scoring:**
- Each test case: 1 point
- Total: 6 points
- Pass threshold: 5/6 (83%)
''',

    "question_03.txt": '''# New Feature Development Question 3: Threaded Garbage Collection
**Type:** FUNCTIONAL_TEST
**Difficulty:** Hard
**Topics:** LFS, Garbage Collection, Concurrent Cleaning
**Language:** C

**Task:**
Implement GC state machine for background cleaning that doesn't block foreground writes.

**Required Implementation:**
```c
#include <stdint.h>
#include <stdbool.h>

#define MAX_SEGMENTS 32

typedef enum {
    GC_IDLE,
    GC_SELECTING,
    GC_COPYING_LIVE,
    GC_UPDATING_IMAP,
    GC_FREEING
} GCState;

typedef struct {
    GCState state;
    int target_segment;
    int live_blocks_remaining;
    int blocks_copied;
    int segments_cleaned;
    bool foreground_waiting;
} GCContext;

/* Initialize GC context */
void gc_init(GCContext *gc);

/* Start GC on a segment */
bool gc_start(GCContext *gc, int segment, int live_blocks);

/* Process one step of GC. Returns true if more work to do */
bool gc_step(GCContext *gc);

/* Check if GC is active */
bool gc_is_active(GCContext *gc);

/* Get current state */
GCState gc_get_state(GCContext *gc);

/* Yield to foreground (pause GC) */
void gc_yield(GCContext *gc);

/* Resume GC */
void gc_resume(GCContext *gc);

/* Get segments cleaned count */
int gc_get_cleaned(GCContext *gc);
```

**Test Harness:**
```c
#include <stdio.h>
#include <stdint.h>
#include <stdbool.h>

#define MAX_SEGMENTS 32

typedef enum {
    GC_IDLE,
    GC_SELECTING,
    GC_COPYING_LIVE,
    GC_UPDATING_IMAP,
    GC_FREEING
} GCState;

typedef struct {
    GCState state;
    int target_segment;
    int live_blocks_remaining;
    int blocks_copied;
    int segments_cleaned;
    bool foreground_waiting;
} GCContext;

/* Student's implementation */
__STUDENT_CODE__

int main() {
    int passed = 0;
    GCContext gc;

    /* Test 1: Initial state */
    gc_init(&gc);
    if (gc_get_state(&gc) == GC_IDLE && !gc_is_active(&gc)) {
        printf("Test 1 (initial state): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (initial state): FAIL\\n");
    }

    /* Test 2: Start GC */
    if (gc_start(&gc, 5, 10) && gc_is_active(&gc)) {
        printf("Test 2 (start GC): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (start GC): FAIL\\n");
    }

    /* Test 3: Step through states */
    gc_init(&gc);
    gc_start(&gc, 3, 2);
    bool progressed = false;
    for (int i = 0; i < 10 && gc_is_active(&gc); i++) {
        if (gc_step(&gc)) progressed = true;
    }
    if (!gc_is_active(&gc) && gc_get_cleaned(&gc) == 1) {
        printf("Test 3 (complete GC): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (complete GC): FAIL\\n");
    }

    /* Test 4: Yield and resume */
    gc_init(&gc);
    gc_start(&gc, 1, 5);
    gc_step(&gc);
    GCState state_before = gc_get_state(&gc);
    gc_yield(&gc);
    if (gc.foreground_waiting) {
        gc_resume(&gc);
        if (!gc.foreground_waiting && gc_get_state(&gc) == state_before) {
            printf("Test 4 (yield/resume): PASS\\n");
            passed++;
        } else {
            printf("Test 4 (yield/resume): FAIL\\n");
        }
    } else {
        printf("Test 4 (yield/resume): FAIL\\n");
    }

    /* Test 5: Multiple cleans */
    gc_init(&gc);
    for (int i = 0; i < 3; i++) {
        gc_start(&gc, i, 1);
        while (gc_is_active(&gc)) gc_step(&gc);
    }
    if (gc_get_cleaned(&gc) == 3) {
        printf("Test 5 (multiple cleans): PASS\\n");
        passed++;
    } else {
        printf("Test 5 (multiple cleans): FAIL\\n");
    }

    printf("Score: %d/5\\n", passed);
    return passed == 5 ? 0 : 1;
}
```

**Evaluation Script:**
```python
def evaluate(submission_code: str) -> dict:
    result = compile_and_run_c(submission_code, test_harness)
    return {"score": result.passed / 5, "passed": result.passed, "total": 5}
```

**Scoring:**
- Each test case: 1 point
- Total: 5 points
- Pass threshold: 4/5 (80%)
''',

    "question_04.txt": '''# New Feature Development Question 4: Extent-Based Block Tracking
**Type:** FUNCTIONAL_TEST
**Difficulty:** Medium
**Topics:** LFS, Extent Mapping, Space Efficiency
**Language:** C

**Task:**
Implement extent-based block tracking to reduce inode size for files with contiguous blocks.

**Required Implementation:**
```c
#include <stdint.h>
#include <stdbool.h>

#define MAX_EXTENTS 8

typedef struct {
    int32_t start_block;
    int32_t length;
} Extent;

typedef struct {
    Extent extents[MAX_EXTENTS];
    int num_extents;
    uint32_t total_blocks;
} ExtentMap;

/* Initialize extent map */
void extent_init(ExtentMap *em);

/* Add blocks to map (may create new extent or extend existing) */
bool extent_add_blocks(ExtentMap *em, int32_t start, int32_t count);

/* Get disk address for logical block number. Returns -1 if not mapped */
int32_t extent_get_block(ExtentMap *em, int32_t logical_block);

/* Get total blocks mapped */
uint32_t extent_get_total(ExtentMap *em);

/* Get number of extents used */
int extent_get_count(ExtentMap *em);

/* Check if blocks are contiguous with last extent */
bool extent_is_contiguous(ExtentMap *em, int32_t start);
```

**Test Harness:**
```c
#include <stdio.h>
#include <stdint.h>
#include <stdbool.h>

#define MAX_EXTENTS 8

typedef struct {
    int32_t start_block;
    int32_t length;
} Extent;

typedef struct {
    Extent extents[MAX_EXTENTS];
    int num_extents;
    uint32_t total_blocks;
} ExtentMap;

/* Student's implementation */
__STUDENT_CODE__

int main() {
    int passed = 0;
    ExtentMap em;

    /* Test 1: Single extent */
    extent_init(&em);
    extent_add_blocks(&em, 100, 10);
    if (extent_get_count(&em) == 1 && extent_get_total(&em) == 10) {
        printf("Test 1 (single extent): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (single extent): FAIL\\n");
    }

    /* Test 2: Contiguous blocks extend existing */
    extent_add_blocks(&em, 110, 5);  /* Contiguous with first */
    if (extent_get_count(&em) == 1 && extent_get_total(&em) == 15) {
        printf("Test 2 (contiguous): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (contiguous): FAIL\\n");
    }

    /* Test 3: Non-contiguous creates new extent */
    extent_add_blocks(&em, 200, 3);  /* Not contiguous */
    if (extent_get_count(&em) == 2 && extent_get_total(&em) == 18) {
        printf("Test 3 (new extent): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (new extent): FAIL\\n");
    }

    /* Test 4: Block lookup in first extent */
    int32_t addr = extent_get_block(&em, 5);  /* 6th logical block */
    if (addr == 105) {
        printf("Test 4 (lookup first): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (lookup first): FAIL (got %d)\\n", addr);
    }

    /* Test 5: Block lookup in second extent */
    addr = extent_get_block(&em, 16);  /* In second extent */
    if (addr == 201) {
        printf("Test 5 (lookup second): PASS\\n");
        passed++;
    } else {
        printf("Test 5 (lookup second): FAIL (got %d)\\n", addr);
    }

    /* Test 6: Out of range lookup */
    if (extent_get_block(&em, 100) == -1) {
        printf("Test 6 (out of range): PASS\\n");
        passed++;
    } else {
        printf("Test 6 (out of range): FAIL\\n");
    }

    printf("Score: %d/6\\n", passed);
    return passed == 6 ? 0 : 1;
}
```

**Evaluation Script:**
```python
def evaluate(submission_code: str) -> dict:
    result = compile_and_run_c(submission_code, test_harness)
    return {"score": result.passed / 6, "passed": result.passed, "total": 6}
```

**Scoring:**
- Each test case: 1 point
- Total: 6 points
- Pass threshold: 5/6 (83%)
''',

    "question_05.txt": '''# New Feature Development Question 5: Segment Usage Statistics
**Type:** FUNCTIONAL_TEST
**Difficulty:** Easy
**Topics:** LFS, Segment Tracking, Statistics
**Language:** C

**Task:**
Implement segment usage statistics tracking for monitoring and debugging.

**Required Implementation:**
```c
#include <stdint.h>
#include <stdbool.h>

#define MAX_SEGMENTS 32

typedef struct {
    uint32_t writes;
    uint32_t invalidations;
    uint32_t cleans;
    uint32_t live_blocks;
    uint32_t total_blocks;
} SegmentStats;

typedef struct {
    SegmentStats stats[MAX_SEGMENTS];
    int num_segments;
    uint32_t total_writes;
    uint32_t total_cleans;
} StatsTracker;

/* Initialize stats tracker */
void stats_init(StatsTracker *st, int num_segments, int blocks_per_seg);

/* Record write to segment */
void stats_record_write(StatsTracker *st, int segment);

/* Record block invalidation */
void stats_record_invalidation(StatsTracker *st, int segment);

/* Record segment clean */
void stats_record_clean(StatsTracker *st, int segment);

/* Get segment utilization */
double stats_get_utilization(StatsTracker *st, int segment);

/* Get overall write amplification */
double stats_get_write_amp(StatsTracker *st);

/* Get most written segment */
int stats_get_hottest(StatsTracker *st);
```

**Test Harness:**
```c
#include <stdio.h>
#include <stdint.h>
#include <stdbool.h>
#include <math.h>

#define MAX_SEGMENTS 32

typedef struct {
    uint32_t writes;
    uint32_t invalidations;
    uint32_t cleans;
    uint32_t live_blocks;
    uint32_t total_blocks;
} SegmentStats;

typedef struct {
    SegmentStats stats[MAX_SEGMENTS];
    int num_segments;
    uint32_t total_writes;
    uint32_t total_cleans;
} StatsTracker;

/* Student's implementation */
__STUDENT_CODE__

int main() {
    int passed = 0;
    StatsTracker st;

    /* Test 1: Record writes */
    stats_init(&st, 10, 100);
    for (int i = 0; i < 50; i++) stats_record_write(&st, 0);
    if (st.stats[0].writes == 50 && st.stats[0].live_blocks == 50) {
        printf("Test 1 (record writes): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (record writes): FAIL\\n");
    }

    /* Test 2: Record invalidations */
    for (int i = 0; i < 20; i++) stats_record_invalidation(&st, 0);
    if (st.stats[0].live_blocks == 30) {
        printf("Test 2 (invalidations): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (invalidations): FAIL\\n");
    }

    /* Test 3: Utilization */
    double util = stats_get_utilization(&st, 0);
    if (fabs(util - 0.3) < 0.01) {
        printf("Test 3 (utilization): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (utilization): FAIL (got %.2f)\\n", util);
    }

    /* Test 4: Hottest segment */
    stats_init(&st, 5, 100);
    for (int i = 0; i < 10; i++) stats_record_write(&st, 0);
    for (int i = 0; i < 50; i++) stats_record_write(&st, 2);
    for (int i = 0; i < 20; i++) stats_record_write(&st, 4);
    if (stats_get_hottest(&st) == 2) {
        printf("Test 4 (hottest): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (hottest): FAIL\\n");
    }

    /* Test 5: Clean resets live blocks */
    stats_init(&st, 5, 100);
    for (int i = 0; i < 80; i++) stats_record_write(&st, 1);
    stats_record_clean(&st, 1);
    if (st.stats[1].cleans == 1 && st.stats[1].live_blocks == 0) {
        printf("Test 5 (clean reset): PASS\\n");
        passed++;
    } else {
        printf("Test 5 (clean reset): FAIL\\n");
    }

    printf("Score: %d/5\\n", passed);
    return passed == 5 ? 0 : 1;
}
```

**Evaluation Script:**
```python
def evaluate(submission_code: str) -> dict:
    result = compile_and_run_c(submission_code, test_harness, "-lm")
    return {"score": result.passed / 5, "passed": result.passed, "total": 5}
```

**Scoring:**
- Each test case: 1 point
- Total: 5 points
- Pass threshold: 4/5 (80%)
''',

    "question_06.txt": '''# New Feature Development Question 6: Segment Age Tracking
**Type:** FUNCTIONAL_TEST
**Difficulty:** Easy
**Topics:** LFS, Segment Age, GC Policy
**Language:** C

**Task:**
Implement segment age tracking for cost-benefit garbage collection.

**Required Implementation:**
```c
#include <stdint.h>
#include <stdbool.h>

#define MAX_SEGMENTS 32

typedef struct {
    uint32_t age[MAX_SEGMENTS];
    uint32_t last_write[MAX_SEGMENTS];
    uint32_t current_time;
    int num_segments;
} AgeTracker;

/* Initialize age tracker */
void age_init(AgeTracker *at, int num_segments);

/* Record write to segment (resets age) */
void age_record_write(AgeTracker *at, int segment);

/* Advance time by ticks */
void age_tick(AgeTracker *at, uint32_t ticks);

/* Get current age of segment */
uint32_t age_get_age(AgeTracker *at, int segment);

/* Get oldest segment */
int age_get_oldest(AgeTracker *at);

/* Get segments older than threshold */
int age_count_older_than(AgeTracker *at, uint32_t threshold);
```

**Test Harness:**
```c
#include <stdio.h>
#include <stdint.h>
#include <stdbool.h>

#define MAX_SEGMENTS 32

typedef struct {
    uint32_t age[MAX_SEGMENTS];
    uint32_t last_write[MAX_SEGMENTS];
    uint32_t current_time;
    int num_segments;
} AgeTracker;

/* Student's implementation */
__STUDENT_CODE__

int main() {
    int passed = 0;
    AgeTracker at;

    /* Test 1: Initial age is 0 */
    age_init(&at, 10);
    if (age_get_age(&at, 0) == 0) {
        printf("Test 1 (initial age): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (initial age): FAIL\\n");
    }

    /* Test 2: Time advances age */
    age_tick(&at, 100);
    if (age_get_age(&at, 0) == 100) {
        printf("Test 2 (age advances): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (age advances): FAIL\\n");
    }

    /* Test 3: Write resets age */
    age_record_write(&at, 0);
    if (age_get_age(&at, 0) == 0) {
        printf("Test 3 (write resets): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (write resets): FAIL\\n");
    }

    /* Test 4: Find oldest segment */
    age_init(&at, 5);
    age_tick(&at, 50);
    age_record_write(&at, 0);  /* Age 0 */
    age_record_write(&at, 1);  /* Age 0 */
    age_tick(&at, 20);
    age_record_write(&at, 1);  /* Age 0 */
    /* Segments 2,3,4 have age 70, 0 has age 20, 1 has age 0 */
    int oldest = age_get_oldest(&at);
    if (oldest >= 2 && oldest <= 4) {
        printf("Test 4 (oldest): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (oldest): FAIL (got %d)\\n", oldest);
    }

    /* Test 5: Count old segments */
    int old_count = age_count_older_than(&at, 50);
    if (old_count == 3) {  /* Segments 2,3,4 */
        printf("Test 5 (count old): PASS\\n");
        passed++;
    } else {
        printf("Test 5 (count old): FAIL (got %d)\\n", old_count);
    }

    printf("Score: %d/5\\n", passed);
    return passed == 5 ? 0 : 1;
}
```

**Evaluation Script:**
```python
def evaluate(submission_code: str) -> dict:
    result = compile_and_run_c(submission_code, test_harness)
    return {"score": result.passed / 5, "passed": result.passed, "total": 5}
```

**Scoring:**
- Each test case: 1 point
- Total: 5 points
- Pass threshold: 4/5 (80%)
''',

    "question_07.txt": '''# New Feature Development Question 7: File Versioning
**Type:** FUNCTIONAL_TEST
**Difficulty:** Medium
**Topics:** LFS, Versioning, History Tracking
**Language:** C

**Task:**
Implement automatic file versioning that keeps track of file modification history.

**Required Implementation:**
```c
#include <stdint.h>
#include <stdbool.h>
#include <string.h>

#define MAX_FILES 16
#define MAX_VERSIONS 8
#define MAX_NAME_LEN 31

typedef struct {
    int32_t segment;
    uint32_t timestamp;
} VersionInfo;

typedef struct {
    char name[MAX_NAME_LEN + 1];
    VersionInfo versions[MAX_VERSIONS];
    int version_count;
    bool valid;
} VersionedFile;

typedef struct {
    VersionedFile files[MAX_FILES];
    uint32_t current_time;
} VersionTracker;

/* Initialize version tracker */
void ver_init(VersionTracker *vt);

/* Record new version of file */
bool ver_record_write(VersionTracker *vt, const char *filename, int32_t segment);

/* Get version count for file */
int ver_get_count(VersionTracker *vt, const char *filename);

/* Get segment for specific version (0=current, 1=previous, etc) */
int32_t ver_get_version(VersionTracker *vt, const char *filename, int version_back);

/* Advance time */
void ver_tick(VersionTracker *vt);

/* Get all version timestamps for file */
int ver_get_history(VersionTracker *vt, const char *filename, uint32_t *timestamps, int max);
```

**Test Harness:**
```c
#include <stdio.h>
#include <stdint.h>
#include <stdbool.h>
#include <string.h>

#define MAX_FILES 16
#define MAX_VERSIONS 8
#define MAX_NAME_LEN 31

typedef struct {
    int32_t segment;
    uint32_t timestamp;
} VersionInfo;

typedef struct {
    char name[MAX_NAME_LEN + 1];
    VersionInfo versions[MAX_VERSIONS];
    int version_count;
    bool valid;
} VersionedFile;

typedef struct {
    VersionedFile files[MAX_FILES];
    uint32_t current_time;
} VersionTracker;

/* Student's implementation */
__STUDENT_CODE__

int main() {
    int passed = 0;
    VersionTracker vt;

    /* Test 1: First write creates version 1 */
    ver_init(&vt);
    ver_record_write(&vt, "doc.txt", 100);
    if (ver_get_count(&vt, "doc.txt") == 1) {
        printf("Test 1 (first version): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (first version): FAIL\\n");
    }

    /* Test 2: Multiple writes create versions */
    ver_tick(&vt);
    ver_record_write(&vt, "doc.txt", 200);
    ver_tick(&vt);
    ver_record_write(&vt, "doc.txt", 300);
    if (ver_get_count(&vt, "doc.txt") == 3) {
        printf("Test 2 (multiple versions): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (multiple versions): FAIL\\n");
    }

    /* Test 3: Get current version */
    if (ver_get_version(&vt, "doc.txt", 0) == 300) {
        printf("Test 3 (current version): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (current version): FAIL\\n");
    }

    /* Test 4: Get previous version */
    if (ver_get_version(&vt, "doc.txt", 1) == 200) {
        printf("Test 4 (previous version): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (previous version): FAIL\\n");
    }

    /* Test 5: Version limit (oldest dropped) */
    ver_init(&vt);
    for (int i = 0; i < 10; i++) {
        ver_record_write(&vt, "big.txt", i * 10);
        ver_tick(&vt);
    }
    if (ver_get_count(&vt, "big.txt") == MAX_VERSIONS) {
        printf("Test 5 (version limit): PASS\\n");
        passed++;
    } else {
        printf("Test 5 (version limit): FAIL\\n");
    }

    /* Test 6: Non-existent file */
    if (ver_get_count(&vt, "none.txt") == 0 &&
        ver_get_version(&vt, "none.txt", 0) == -1) {
        printf("Test 6 (non-existent): PASS\\n");
        passed++;
    } else {
        printf("Test 6 (non-existent): FAIL\\n");
    }

    printf("Score: %d/6\\n", passed);
    return passed == 6 ? 0 : 1;
}
```

**Evaluation Script:**
```python
def evaluate(submission_code: str) -> dict:
    result = compile_and_run_c(submission_code, test_harness)
    return {"score": result.passed / 6, "passed": result.passed, "total": 6}
```

**Scoring:**
- Each test case: 1 point
- Total: 6 points
- Pass threshold: 5/6 (83%)
''',

    "question_08.txt": '''# New Feature Development Question 8: Segment Reservation
**Type:** FUNCTIONAL_TEST
**Difficulty:** Medium
**Topics:** LFS, Segment Allocation, Reservation
**Language:** C

**Task:**
Implement segment reservation to ensure minimum free space for cleaning.

**Required Implementation:**
```c
#include <stdint.h>
#include <stdbool.h>

#define MAX_SEGMENTS 32

typedef struct {
    bool is_free[MAX_SEGMENTS];
    bool is_reserved[MAX_SEGMENTS];
    int num_segments;
    int reserved_count;
    int free_count;
    int min_reserved;
} SegmentReserve;

/* Initialize segment reservation */
void reserve_init(SegmentReserve *sr, int num_segments, int min_reserved);

/* Allocate segment for writing (not from reserved pool) */
int reserve_alloc(SegmentReserve *sr);

/* Allocate from reserved pool (for cleaning only) */
int reserve_alloc_reserved(SegmentReserve *sr);

/* Free segment (goes to normal pool) */
void reserve_free(SegmentReserve *sr, int segment);

/* Move segment to reserved pool */
bool reserve_to_reserved(SegmentReserve *sr, int segment);

/* Get free segment count (excluding reserved) */
int reserve_get_free(SegmentReserve *sr);

/* Check if cleaning is needed (no unreserved free) */
bool reserve_needs_cleaning(SegmentReserve *sr);
```

**Test Harness:**
```c
#include <stdio.h>
#include <stdint.h>
#include <stdbool.h>

#define MAX_SEGMENTS 32

typedef struct {
    bool is_free[MAX_SEGMENTS];
    bool is_reserved[MAX_SEGMENTS];
    int num_segments;
    int reserved_count;
    int free_count;
    int min_reserved;
} SegmentReserve;

/* Student's implementation */
__STUDENT_CODE__

int main() {
    int passed = 0;
    SegmentReserve sr;

    /* Test 1: Initial free count */
    reserve_init(&sr, 10, 2);  /* 10 segments, 2 reserved minimum */
    if (reserve_get_free(&sr) == 8) {  /* 10 - 2 reserved */
        printf("Test 1 (initial free): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (initial free): FAIL\\n");
    }

    /* Test 2: Allocation reduces free */
    int seg = reserve_alloc(&sr);
    if (seg >= 0 && reserve_get_free(&sr) == 7) {
        printf("Test 2 (alloc reduces): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (alloc reduces): FAIL\\n");
    }

    /* Test 3: Cannot alloc from reserved via normal alloc */
    reserve_init(&sr, 5, 3);  /* 5 segments, 3 reserved */
    reserve_alloc(&sr);
    reserve_alloc(&sr);  /* Use both non-reserved */
    if (reserve_alloc(&sr) == -1 && reserve_needs_cleaning(&sr)) {
        printf("Test 3 (reserve protected): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (reserve protected): FAIL\\n");
    }

    /* Test 4: Can alloc from reserved pool */
    int reserved_seg = reserve_alloc_reserved(&sr);
    if (reserved_seg >= 0) {
        printf("Test 4 (alloc reserved): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (alloc reserved): FAIL\\n");
    }

    /* Test 5: Free returns to normal pool */
    reserve_init(&sr, 5, 2);
    int s = reserve_alloc(&sr);
    reserve_free(&sr, s);
    if (reserve_get_free(&sr) == 3) {
        printf("Test 5 (free returns): PASS\\n");
        passed++;
    } else {
        printf("Test 5 (free returns): FAIL\\n");
    }

    printf("Score: %d/5\\n", passed);
    return passed == 5 ? 0 : 1;
}
```

**Evaluation Script:**
```python
def evaluate(submission_code: str) -> dict:
    result = compile_and_run_c(submission_code, test_harness)
    return {"score": result.passed / 5, "passed": result.passed, "total": 5}
```

**Scoring:**
- Each test case: 1 point
- Total: 5 points
- Pass threshold: 4/5 (80%)
''',

    "question_09.txt": '''# New Feature Development Question 9: Segment Summary Compression
**Type:** FUNCTIONAL_TEST
**Difficulty:** Medium
**Topics:** LFS, Segment Summary, Compression
**Language:** C

**Task:**
Implement run-length encoding for segment summary to reduce metadata overhead.

**Required Implementation:**
```c
#include <stdint.h>
#include <stdbool.h>

#define MAX_BLOCKS 64

typedef struct {
    int32_t inode;
    int32_t start_offset;
    int32_t count;  /* Run length */
} SummaryRun;

typedef struct {
    SummaryRun runs[MAX_BLOCKS];
    int num_runs;
    int total_blocks;
} CompressedSummary;

/* Initialize compressed summary */
void csum_init(CompressedSummary *cs);

/* Add block entry (may extend run or create new) */
bool csum_add_block(CompressedSummary *cs, int32_t inode, int32_t offset);

/* Get inode for block at index. Returns -1 if not found */
int32_t csum_get_inode(CompressedSummary *cs, int block_index);

/* Get compression ratio (blocks / runs) */
double csum_get_ratio(CompressedSummary *cs);

/* Get total blocks */
int csum_get_total(CompressedSummary *cs);

/* Get run count */
int csum_get_runs(CompressedSummary *cs);
```

**Test Harness:**
```c
#include <stdio.h>
#include <stdint.h>
#include <stdbool.h>
#include <math.h>

#define MAX_BLOCKS 64

typedef struct {
    int32_t inode;
    int32_t start_offset;
    int32_t count;
} SummaryRun;

typedef struct {
    SummaryRun runs[MAX_BLOCKS];
    int num_runs;
    int total_blocks;
} CompressedSummary;

/* Student's implementation */
__STUDENT_CODE__

int main() {
    int passed = 0;
    CompressedSummary cs;

    /* Test 1: Sequential blocks from same inode = 1 run */
    csum_init(&cs);
    for (int i = 0; i < 10; i++) {
        csum_add_block(&cs, 1, i);
    }
    if (csum_get_runs(&cs) == 1 && csum_get_total(&cs) == 10) {
        printf("Test 1 (single run): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (single run): FAIL\\n");
    }

    /* Test 2: Different inode = new run */
    csum_add_block(&cs, 2, 0);
    if (csum_get_runs(&cs) == 2) {
        printf("Test 2 (new run): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (new run): FAIL\\n");
    }

    /* Test 3: Get inode by index */
    if (csum_get_inode(&cs, 5) == 1 && csum_get_inode(&cs, 10) == 2) {
        printf("Test 3 (get inode): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (get inode): FAIL\\n");
    }

    /* Test 4: Compression ratio */
    double ratio = csum_get_ratio(&cs);
    if (fabs(ratio - 5.5) < 0.1) {  /* 11 blocks / 2 runs */
        printf("Test 4 (ratio %.1f): PASS\\n", ratio);
        passed++;
    } else {
        printf("Test 4 (ratio %.1f): FAIL\\n", ratio);
    }

    /* Test 5: Out of range lookup */
    if (csum_get_inode(&cs, 100) == -1) {
        printf("Test 5 (out of range): PASS\\n");
        passed++;
    } else {
        printf("Test 5 (out of range): FAIL\\n");
    }

    printf("Score: %d/5\\n", passed);
    return passed == 5 ? 0 : 1;
}
```

**Evaluation Script:**
```python
def evaluate(submission_code: str) -> dict:
    result = compile_and_run_c(submission_code, test_harness, "-lm")
    return {"score": result.passed / 5, "passed": result.passed, "total": 5}
```

**Scoring:**
- Each test case: 1 point
- Total: 5 points
- Pass threshold: 4/5 (80%)
''',

    "question_10.txt": '''# New Feature Development Question 10: Write Throttling
**Type:** FUNCTIONAL_TEST
**Difficulty:** Easy
**Topics:** LFS, Write Control, Rate Limiting
**Language:** C

**Task:**
Implement write throttling when free space is low.

**Required Implementation:**
```c
#include <stdint.h>
#include <stdbool.h>

typedef struct {
    int free_segments;
    int total_segments;
    int high_water_mark;  /* Start throttling */
    int low_water_mark;   /* Stop throttling */
    bool is_throttled;
    int throttle_level;   /* 0-100, 0=no throttle, 100=blocked */
} WriteThrottle;

/* Initialize throttle */
void throttle_init(WriteThrottle *wt, int total, int high_mark, int low_mark);

/* Update free segment count */
void throttle_update_free(WriteThrottle *wt, int free_count);

/* Check if write should be delayed */
bool throttle_should_delay(WriteThrottle *wt);

/* Get delay in microseconds */
int throttle_get_delay(WriteThrottle *wt);

/* Check if writes are blocked */
bool throttle_is_blocked(WriteThrottle *wt);

/* Get throttle level (0-100) */
int throttle_get_level(WriteThrottle *wt);
```

**Test Harness:**
```c
#include <stdio.h>
#include <stdint.h>
#include <stdbool.h>

typedef struct {
    int free_segments;
    int total_segments;
    int high_water_mark;
    int low_water_mark;
    bool is_throttled;
    int throttle_level;
} WriteThrottle;

/* Student's implementation */
__STUDENT_CODE__

int main() {
    int passed = 0;
    WriteThrottle wt;

    /* Test 1: No throttling when plenty of free space */
    throttle_init(&wt, 100, 20, 10);  /* High=20, Low=10 */
    throttle_update_free(&wt, 50);
    if (!throttle_should_delay(&wt) && throttle_get_level(&wt) == 0) {
        printf("Test 1 (no throttle): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (no throttle): FAIL\\n");
    }

    /* Test 2: Throttle when below high mark */
    throttle_update_free(&wt, 15);
    if (throttle_should_delay(&wt) && throttle_get_level(&wt) > 0) {
        printf("Test 2 (throttle active): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (throttle active): FAIL\\n");
    }

    /* Test 3: Block when critically low */
    throttle_update_free(&wt, 2);
    if (throttle_is_blocked(&wt)) {
        printf("Test 3 (blocked): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (blocked): FAIL\\n");
    }

    /* Test 4: Release throttle at low water mark */
    throttle_update_free(&wt, 5);
    /* Still throttled until reaching low water */
    bool still = throttle_should_delay(&wt);
    throttle_update_free(&wt, 25);  /* Above high mark */
    bool released = !throttle_should_delay(&wt);
    if (released) {
        printf("Test 4 (release): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (release): FAIL\\n");
    }

    /* Test 5: Delay increases as space decreases */
    throttle_init(&wt, 100, 20, 5);
    throttle_update_free(&wt, 15);
    int delay1 = throttle_get_delay(&wt);
    throttle_update_free(&wt, 8);
    int delay2 = throttle_get_delay(&wt);
    if (delay2 > delay1) {
        printf("Test 5 (delay scales): PASS\\n");
        passed++;
    } else {
        printf("Test 5 (delay scales): FAIL\\n");
    }

    printf("Score: %d/5\\n", passed);
    return passed == 5 ? 0 : 1;
}
```

**Evaluation Script:**
```python
def evaluate(submission_code: str) -> dict:
    result = compile_and_run_c(submission_code, test_harness)
    return {"score": result.passed / 5, "passed": result.passed, "total": 5}
```

**Scoring:**
- Each test case: 1 point
- Total: 5 points
- Pass threshold: 4/5 (80%)
''',

    "question_11.txt": '''# New Feature Development Question 11: Cleaning Policy Selection
**Type:** FUNCTIONAL_TEST
**Difficulty:** Medium
**Topics:** LFS, Garbage Collection, Policy
**Language:** C

**Task:**
Implement configurable cleaning policy selection.

**Required Implementation:**
```c
#include <stdint.h>
#include <stdbool.h>

#define MAX_SEGMENTS 32

typedef enum {
    POLICY_GREEDY,      /* Lowest utilization first */
    POLICY_COST_BENEFIT, /* (1-u)*age/(1+u) */
    POLICY_FIFO         /* Oldest segment first */
} CleanPolicy;

typedef struct {
    double utilization;
    uint32_t age;
    uint32_t creation_time;
} SegmentMeta;

typedef struct {
    SegmentMeta segments[MAX_SEGMENTS];
    CleanPolicy policy;
    int num_segments;
} PolicySelector;

/* Initialize policy selector */
void policy_init(PolicySelector *ps, int num_segments, CleanPolicy policy);

/* Set segment metadata */
void policy_set_segment(PolicySelector *ps, int seg, double util, uint32_t age, uint32_t create);

/* Select segment to clean based on current policy */
int policy_select(PolicySelector *ps);

/* Change policy */
void policy_set_policy(PolicySelector *ps, CleanPolicy policy);

/* Get current policy */
CleanPolicy policy_get_policy(PolicySelector *ps);

/* Calculate score for segment under current policy */
double policy_calc_score(PolicySelector *ps, int seg);
```

**Test Harness:**
```c
#include <stdio.h>
#include <stdint.h>
#include <stdbool.h>
#include <math.h>

#define MAX_SEGMENTS 32

typedef enum {
    POLICY_GREEDY,
    POLICY_COST_BENEFIT,
    POLICY_FIFO
} CleanPolicy;

typedef struct {
    double utilization;
    uint32_t age;
    uint32_t creation_time;
} SegmentMeta;

typedef struct {
    SegmentMeta segments[MAX_SEGMENTS];
    CleanPolicy policy;
    int num_segments;
} PolicySelector;

/* Student's implementation */
__STUDENT_CODE__

int main() {
    int passed = 0;
    PolicySelector ps;

    /* Setup test segments */
    policy_init(&ps, 5, POLICY_GREEDY);
    policy_set_segment(&ps, 0, 0.5, 100, 0);
    policy_set_segment(&ps, 1, 0.2, 50, 10);
    policy_set_segment(&ps, 2, 0.8, 200, 5);
    policy_set_segment(&ps, 3, 0.3, 150, 20);
    policy_set_segment(&ps, 4, 0.9, 10, 15);

    /* Test 1: Greedy selects lowest utilization */
    if (policy_select(&ps) == 1) {  /* 0.2 utilization */
        printf("Test 1 (greedy): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (greedy): FAIL\\n");
    }

    /* Test 2: Cost-benefit calculation */
    policy_set_policy(&ps, POLICY_COST_BENEFIT);
    double score = policy_calc_score(&ps, 1);  /* (1-0.2)*50/(1+0.2) = 33.3 */
    if (fabs(score - 33.3) < 1.0) {
        printf("Test 2 (cost-benefit score): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (cost-benefit score): FAIL (got %.1f)\\n", score);
    }

    /* Test 3: Cost-benefit selects best score */
    int cb_choice = policy_select(&ps);
    /* Segment 3: (1-0.3)*150/(1+0.3) = 80.8 should be highest */
    if (cb_choice == 3) {
        printf("Test 3 (cost-benefit select): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (cost-benefit select): FAIL (got %d)\\n", cb_choice);
    }

    /* Test 4: FIFO selects oldest creation */
    policy_set_policy(&ps, POLICY_FIFO);
    if (policy_select(&ps) == 0) {  /* creation_time 0 */
        printf("Test 4 (FIFO): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (FIFO): FAIL\\n");
    }

    /* Test 5: Policy getter */
    if (policy_get_policy(&ps) == POLICY_FIFO) {
        printf("Test 5 (get policy): PASS\\n");
        passed++;
    } else {
        printf("Test 5 (get policy): FAIL\\n");
    }

    printf("Score: %d/5\\n", passed);
    return passed == 5 ? 0 : 1;
}
```

**Evaluation Script:**
```python
def evaluate(submission_code: str) -> dict:
    result = compile_and_run_c(submission_code, test_harness, "-lm")
    return {"score": result.passed / 5, "passed": result.passed, "total": 5}
```

**Scoring:**
- Each test case: 1 point
- Total: 5 points
- Pass threshold: 4/5 (80%)
''',

    "question_12.txt": '''# New Feature Development Question 12: Segment Defragmentation
**Type:** FUNCTIONAL_TEST
**Difficulty:** Hard
**Topics:** LFS, Defragmentation, Data Reorg
**Language:** C

**Task:**
Implement segment defragmentation to improve read performance for fragmented files.

**Required Implementation:**
```c
#include <stdint.h>
#include <stdbool.h>

#define MAX_BLOCKS 32
#define MAX_FILES 8

typedef struct {
    int32_t blocks[MAX_BLOCKS];
    int block_count;
} FileLayout;

typedef struct {
    FileLayout files[MAX_FILES];
    int num_files;
    int32_t next_block;
} DefragContext;

/* Initialize defrag context */
void defrag_init(DefragContext *dc);

/* Add file with its block locations */
bool defrag_add_file(DefragContext *dc, int file_id, int32_t *blocks, int count);

/* Calculate fragmentation score for file (0=contiguous, 100=max fragmented) */
int defrag_get_fragmentation(DefragContext *dc, int file_id);

/* Defragment a file (make blocks contiguous). Returns new first block */
int32_t defrag_file(DefragContext *dc, int file_id);

/* Check if file is contiguous */
bool defrag_is_contiguous(DefragContext *dc, int file_id);

/* Get average fragmentation across all files */
int defrag_get_avg_fragmentation(DefragContext *dc);
```

**Test Harness:**
```c
#include <stdio.h>
#include <stdint.h>
#include <stdbool.h>

#define MAX_BLOCKS 32
#define MAX_FILES 8

typedef struct {
    int32_t blocks[MAX_BLOCKS];
    int block_count;
} FileLayout;

typedef struct {
    FileLayout files[MAX_FILES];
    int num_files;
    int32_t next_block;
} DefragContext;

/* Student's implementation */
__STUDENT_CODE__

int main() {
    int passed = 0;
    DefragContext dc;

    /* Test 1: Contiguous file has 0 fragmentation */
    defrag_init(&dc);
    int32_t blocks1[] = {0, 1, 2, 3, 4};
    defrag_add_file(&dc, 0, blocks1, 5);
    if (defrag_get_fragmentation(&dc, 0) == 0) {
        printf("Test 1 (contiguous): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (contiguous): FAIL\\n");
    }

    /* Test 2: Fragmented file has high score */
    int32_t blocks2[] = {10, 20, 30, 40};  /* Non-contiguous */
    defrag_add_file(&dc, 1, blocks2, 4);
    if (defrag_get_fragmentation(&dc, 1) > 50) {
        printf("Test 2 (fragmented): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (fragmented): FAIL\\n");
    }

    /* Test 3: Is contiguous check */
    if (defrag_is_contiguous(&dc, 0) && !defrag_is_contiguous(&dc, 1)) {
        printf("Test 3 (is contiguous): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (is contiguous): FAIL\\n");
    }

    /* Test 4: Defragment makes file contiguous */
    defrag_file(&dc, 1);
    if (defrag_is_contiguous(&dc, 1)) {
        printf("Test 4 (defrag): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (defrag): FAIL\\n");
    }

    /* Test 5: Average fragmentation */
    defrag_init(&dc);
    int32_t c1[] = {0, 1, 2};
    int32_t f1[] = {10, 20, 30};
    defrag_add_file(&dc, 0, c1, 3);
    defrag_add_file(&dc, 1, f1, 3);
    int avg = defrag_get_avg_fragmentation(&dc);
    if (avg > 0 && avg < 100) {
        printf("Test 5 (avg frag): PASS\\n");
        passed++;
    } else {
        printf("Test 5 (avg frag): FAIL\\n");
    }

    printf("Score: %d/5\\n", passed);
    return passed == 5 ? 0 : 1;
}
```

**Evaluation Script:**
```python
def evaluate(submission_code: str) -> dict:
    result = compile_and_run_c(submission_code, test_harness)
    return {"score": result.passed / 5, "passed": result.passed, "total": 5}
```

**Scoring:**
- Each test case: 1 point
- Total: 5 points
- Pass threshold: 4/5 (80%)
'''
}

def write_files(directory, questions_dict):
    """Write question files to directory"""
    os.makedirs(directory, exist_ok=True)
    for filename, content in questions_dict.items():
        filepath = os.path.join(directory, filename)
        with open(filepath, 'w') as f:
            f.write(content)
        print(f"Written: {filepath}")

if __name__ == "__main__":
    newfeature_dir = os.path.join(BASE_DIR, "new_feature_development")
    write_files(newfeature_dir, NEW_FEATURE_QUESTIONS)
    print(f"\nCompleted writing {len(NEW_FEATURE_QUESTIONS)} new_feature_development questions")
