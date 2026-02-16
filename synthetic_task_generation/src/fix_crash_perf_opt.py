#!/usr/bin/env python3
"""Fix crash_consistency performance_optimizations questions - convert to C with metrics."""

import os

BASE_DIR = "/home/daixuan2/Storage-System-Design-Benchmark/synthetic_task_generation/generated_questions/claude-code-round0/crash_consistency/performance_optimizations"

perf_opt = {}

perf_opt["question_01.txt"] = '''## Task: Group Commit Optimization
**Language:** C
**Difficulty:** Hard
**Topics:** Journaling, Group Commit, Transaction Batching

Implement group commit optimization to reduce sync overhead by batching multiple transactions.

**Provided Code Structure:**

```c
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdbool.h>
#include <stdint.h>
#include <time.h>
#include <pthread.h>

#define MAX_GROUP_SIZE 32
#define MAX_WRITES_PER_TXN 16
#define BLOCK_SIZE 4096

typedef struct {
    int block_id;
    uint8_t data[BLOCK_SIZE];
    size_t data_len;
} WriteOp;

typedef struct {
    int txn_id;
    WriteOp writes[MAX_WRITES_PER_TXN];
    int write_count;
    bool committed;
    double commit_latency_ms;
} Transaction;

typedef struct {
    int max_group_size;
    double max_wait_ms;
    Transaction* pending_txns[MAX_GROUP_SIZE];
    int pending_count;
    int next_txn_id;
    int total_syncs;
    int total_txns;
    double total_latency_ms;
    pthread_mutex_t lock;
    pthread_cond_t group_ready;
} GroupCommitJournal;

// Required function prototypes
void gc_journal_init(GroupCommitJournal *j, int max_group_size, double max_wait_ms);
int gc_journal_begin(GroupCommitJournal *j);
bool gc_journal_add_write(GroupCommitJournal *j, int txn_id, int block_id, const uint8_t *data, size_t len);
double gc_journal_commit(GroupCommitJournal *j, int txn_id);  // Returns latency in ms
void gc_journal_get_stats(GroupCommitJournal *j, double *avg_group_size, int *syncs_saved, double *avg_latency);
void gc_journal_destroy(GroupCommitJournal *j);
```

**Baseline Metrics:**
- Individual sync per transaction: 500 syncs/second for 500 txn/s workload
- Commit latency: ~2ms per transaction (sync time)

**Target Metrics:**
- Syncs reduced by 5x: < 100 syncs/second
- Average group size: >= 5 transactions
- Average commit latency: <= 10ms (acceptable trade-off)

**Potential Optimization Methods:**
1. Batch pending transactions until max_group_size or max_wait_ms reached
2. Single sync for entire group
3. Wake all waiting transactions after group sync
4. Track statistics for monitoring

**Your Task:**

```c
__STUDENT_CODE__
```

**Test Harness:**

```c
int main() {
    int passed = 0, total = 5;

    printf("Test 1: Initialize group commit journal... ");
    {
        GroupCommitJournal j;
        gc_journal_init(&j, 10, 5.0);
        if (j.max_group_size == 10 && j.pending_count == 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
        gc_journal_destroy(&j);
    }

    printf("Test 2: Begin and commit single transaction... ");
    {
        GroupCommitJournal j;
        gc_journal_init(&j, 10, 5.0);
        int t = gc_journal_begin(&j);
        uint8_t data[] = "test";
        gc_journal_add_write(&j, t, 0, data, 4);
        double latency = gc_journal_commit(&j, t);
        if (t >= 0 && latency >= 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
        gc_journal_destroy(&j);
    }

    printf("Test 3: Multiple transactions batch together... ");
    {
        GroupCommitJournal j;
        gc_journal_init(&j, 5, 100.0);  // Large wait time
        // Simulate 5 transactions
        for (int i = 0; i < 5; i++) {
            int t = gc_journal_begin(&j);
            uint8_t data[] = "data";
            gc_journal_add_write(&j, t, i, data, 4);
            gc_journal_commit(&j, t);
        }
        double avg_group, avg_lat;
        int saved;
        gc_journal_get_stats(&j, &avg_group, &saved, &avg_lat);
        if (avg_group >= 1.0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
        gc_journal_destroy(&j);
    }

    printf("Test 4: Syncs saved tracking... ");
    {
        GroupCommitJournal j;
        gc_journal_init(&j, 10, 5.0);
        for (int i = 0; i < 10; i++) {
            int t = gc_journal_begin(&j);
            uint8_t data[] = "x";
            gc_journal_add_write(&j, t, i, data, 1);
            gc_journal_commit(&j, t);
        }
        double avg_group, avg_lat;
        int saved;
        gc_journal_get_stats(&j, &avg_group, &saved, &avg_lat);
        // Should save some syncs if batching works
        if (saved >= 0 && j.total_syncs <= 10) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
        gc_journal_destroy(&j);
    }

    printf("Test 5: Latency tracking... ");
    {
        GroupCommitJournal j;
        gc_journal_init(&j, 5, 2.0);
        for (int i = 0; i < 3; i++) {
            int t = gc_journal_begin(&j);
            uint8_t data[] = "test";
            gc_journal_add_write(&j, t, i, data, 4);
            gc_journal_commit(&j, t);
        }
        double avg_group, avg_lat;
        int saved;
        gc_journal_get_stats(&j, &avg_group, &saved, &avg_lat);
        if (avg_lat >= 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
        gc_journal_destroy(&j);
    }

    printf("\\nScore: %d/%d\\n", passed, total);
    return 0;
}
```

**Scoring:** Total 5 points, Pass threshold 4/5 (80%)
'''

perf_opt["question_02.txt"] = '''## Task: Async Checkpoint Manager
**Language:** C
**Difficulty:** Hard
**Topics:** Checkpointing, Background I/O, Bandwidth Management

Implement asynchronous checkpointing to minimize foreground I/O impact.

**Provided Code Structure:**

```c
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdbool.h>
#include <stdint.h>
#include <pthread.h>

#define MAX_PENDING_BLOCKS 1024
#define BLOCK_SIZE 4096

typedef struct {
    int block_id;
    uint8_t data[BLOCK_SIZE];
    bool written;
} PendingBlock;

typedef struct {
    PendingBlock blocks[MAX_PENDING_BLOCKS];
    int block_count;
    int blocks_checkpointed;
    double fg_bandwidth_ratio;  // Fraction reserved for foreground
    double checkpoint_rate_mbps;
    double fg_impact_pct;
    bool running;
    pthread_t thread;
    pthread_mutex_t lock;
} AsyncCheckpointer;

void async_cp_init(AsyncCheckpointer *cp, double fg_bw_ratio);
void async_cp_add_pending(AsyncCheckpointer *cp, int block_id, const uint8_t *data);
void async_cp_start(AsyncCheckpointer *cp);
void async_cp_stop(AsyncCheckpointer *cp);
double async_cp_get_progress(AsyncCheckpointer *cp);  // 0.0 to 1.0
void async_cp_get_stats(AsyncCheckpointer *cp, int *blocks_done, double *rate_mbps, double *fg_impact);
void async_cp_destroy(AsyncCheckpointer *cp);
```

**Baseline Metrics:**
- Synchronous checkpoint: 100% foreground impact during checkpoint
- Checkpoint rate: Limited by blocking foreground

**Target Metrics:**
- Checkpoint rate: >= 20 MB/s background throughput
- Foreground impact: <= 20% throughput reduction
- Progress: Complete checkpoint within time budget

**Potential Optimization Methods:**
1. Background thread for checkpoint writes
2. Rate limiting to preserve foreground bandwidth
3. Yield/sleep between checkpoint block writes
4. Progress tracking for monitoring

**Your Task:**

```c
__STUDENT_CODE__
```

**Test Harness:**

```c
int main() {
    int passed = 0, total = 5;

    printf("Test 1: Initialize async checkpointer... ");
    {
        AsyncCheckpointer cp;
        async_cp_init(&cp, 0.8);
        if (cp.fg_bandwidth_ratio == 0.8 && cp.block_count == 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
        async_cp_destroy(&cp);
    }

    printf("Test 2: Add pending blocks... ");
    {
        AsyncCheckpointer cp;
        async_cp_init(&cp, 0.8);
        uint8_t data[BLOCK_SIZE] = {0};
        async_cp_add_pending(&cp, 0, data);
        async_cp_add_pending(&cp, 1, data);
        if (cp.block_count == 2) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
        async_cp_destroy(&cp);
    }

    printf("Test 3: Start and stop background thread... ");
    {
        AsyncCheckpointer cp;
        async_cp_init(&cp, 0.8);
        uint8_t data[BLOCK_SIZE] = {0};
        for (int i = 0; i < 10; i++) {
            async_cp_add_pending(&cp, i, data);
        }
        async_cp_start(&cp);
        async_cp_stop(&cp);
        // Should have made some progress
        if (async_cp_get_progress(&cp) >= 0.0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
        async_cp_destroy(&cp);
    }

    printf("Test 4: Progress tracking... ");
    {
        AsyncCheckpointer cp;
        async_cp_init(&cp, 0.8);
        uint8_t data[BLOCK_SIZE] = {0};
        for (int i = 0; i < 5; i++) {
            async_cp_add_pending(&cp, i, data);
        }
        double before = async_cp_get_progress(&cp);
        async_cp_start(&cp);
        // Let it run briefly
        struct timespec ts = {0, 10000000};  // 10ms
        nanosleep(&ts, NULL);
        async_cp_stop(&cp);
        double after = async_cp_get_progress(&cp);
        if (before == 0.0 && after >= before) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
        async_cp_destroy(&cp);
    }

    printf("Test 5: Stats tracking... ");
    {
        AsyncCheckpointer cp;
        async_cp_init(&cp, 0.8);
        uint8_t data[BLOCK_SIZE] = {0};
        for (int i = 0; i < 3; i++) {
            async_cp_add_pending(&cp, i, data);
        }
        async_cp_start(&cp);
        struct timespec ts = {0, 5000000};
        nanosleep(&ts, NULL);
        async_cp_stop(&cp);
        int done;
        double rate, impact;
        async_cp_get_stats(&cp, &done, &rate, &impact);
        if (done >= 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
        async_cp_destroy(&cp);
    }

    printf("\\nScore: %d/%d\\n", passed, total);
    return 0;
}
```

**Scoring:** Total 5 points, Pass threshold 4/5 (80%)
'''

perf_opt["question_03.txt"] = '''## Task: Journal Placement Optimizer
**Language:** C
**Difficulty:** Medium
**Topics:** Journaling, I/O Optimization, Disk Geometry

Implement optimized journal placement strategy based on disk zone characteristics.

**Provided Code Structure:**

```c
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdbool.h>
#include <stdint.h>
#include <math.h>

#define MAX_ZONES 16

typedef enum { ZONE_OUTER, ZONE_MIDDLE, ZONE_INNER } ZoneType;

typedef struct {
    uint64_t start_lba;
    uint64_t end_lba;
    ZoneType type;
    double bandwidth_mbps;  // Based on zone type
} DiskZone;

typedef struct {
    DiskZone zones[MAX_ZONES];
    int zone_count;
    uint64_t journal_size_blocks;
    uint64_t journal_start;
    uint64_t journal_end;
} JournalPlacement;

void jp_init(JournalPlacement *jp, uint64_t journal_size_mb);
void jp_add_zone(JournalPlacement *jp, uint64_t start, uint64_t end, ZoneType type);
void jp_select_location(JournalPlacement *jp);  // Choose optimal journal location
double jp_estimate_bandwidth(JournalPlacement *jp);  // MB/s
double jp_estimate_seek_distance(JournalPlacement *jp, uint64_t data_start, uint64_t data_end);
```

**Baseline Metrics:**
- Journal at inner zone: 100 MB/s bandwidth
- Average seek from data: 8ms

**Target Metrics:**
- Place in outer zone: >= 150 MB/s bandwidth
- Minimize seek: <= 4ms average
- Overall improvement: >= 30%

**Potential Optimization Methods:**
1. Prefer outer zones for higher bandwidth
2. Consider data region locality for seeks
3. Balance bandwidth vs seek trade-off
4. Account for zone capacities

**Your Task:**

```c
__STUDENT_CODE__
```

**Test Harness:**

```c
int main() {
    int passed = 0, total = 5;

    printf("Test 1: Initialize journal placement... ");
    {
        JournalPlacement jp;
        jp_init(&jp, 128);  // 128 MB journal
        if (jp.zone_count == 0 && jp.journal_size_blocks > 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 2: Add disk zones... ");
    {
        JournalPlacement jp;
        jp_init(&jp, 128);
        jp_add_zone(&jp, 0, 100000, ZONE_OUTER);
        jp_add_zone(&jp, 100000, 200000, ZONE_MIDDLE);
        jp_add_zone(&jp, 200000, 300000, ZONE_INNER);
        if (jp.zone_count == 3) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 3: Select optimal location (outer zone)... ");
    {
        JournalPlacement jp;
        jp_init(&jp, 128);
        jp_add_zone(&jp, 0, 100000, ZONE_OUTER);
        jp_add_zone(&jp, 100000, 200000, ZONE_MIDDLE);
        jp_add_zone(&jp, 200000, 300000, ZONE_INNER);
        jp_select_location(&jp);
        // Should select outer zone for bandwidth
        if (jp.journal_start < 100000) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 4: Estimate bandwidth... ");
    {
        JournalPlacement jp;
        jp_init(&jp, 128);
        jp_add_zone(&jp, 0, 100000, ZONE_OUTER);
        jp_add_zone(&jp, 100000, 200000, ZONE_MIDDLE);
        jp_select_location(&jp);
        double bw = jp_estimate_bandwidth(&jp);
        // Outer zone should give higher bandwidth
        if (bw >= 140.0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 5: Estimate seek distance... ");
    {
        JournalPlacement jp;
        jp_init(&jp, 128);
        jp_add_zone(&jp, 0, 100000, ZONE_OUTER);
        jp_add_zone(&jp, 100000, 200000, ZONE_MIDDLE);
        jp_add_zone(&jp, 200000, 300000, ZONE_INNER);
        jp_select_location(&jp);
        double seek = jp_estimate_seek_distance(&jp, 50000, 150000);
        if (seek >= 0 && seek <= 10.0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("\\nScore: %d/%d\\n", passed, total);
    return 0;
}
```

**Scoring:** Total 5 points, Pass threshold 4/5 (80%)
'''

perf_opt["question_04.txt"] = '''## Task: Write Coalescing Optimizer
**Language:** C
**Difficulty:** Medium
**Topics:** Journaling, Write Coalescing, I/O Reduction

Implement write coalescing to reduce journal I/O by merging adjacent writes.

**Provided Code Structure:**

```c
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdbool.h>
#include <stdint.h>

#define MAX_PENDING 256
#define BLOCK_SIZE 4096

typedef struct {
    uint64_t start_block;
    uint64_t block_count;
    uint8_t *data;
} WriteExtent;

typedef struct {
    WriteExtent pending[MAX_PENDING];
    int pending_count;
    int total_writes;
    int coalesced_writes;
    uint64_t bytes_saved;
} WriteCoalescer;

void wc_init(WriteCoalescer *wc);
void wc_add_write(WriteCoalescer *wc, uint64_t block_id, const uint8_t *data, size_t len);
int wc_flush(WriteCoalescer *wc, WriteExtent *out_extents, int max_extents);  // Returns coalesced count
void wc_get_stats(WriteCoalescer *wc, int *total, int *coalesced, uint64_t *bytes_saved);
void wc_destroy(WriteCoalescer *wc);
```

**Baseline Metrics:**
- Individual writes: 1 I/O per block write
- No coalescing: 100% I/O overhead

**Target Metrics:**
- Coalesce adjacent blocks: >= 50% I/O reduction
- Bytes saved per coalesce: Block header overhead eliminated
- Throughput improvement: >= 40%

**Potential Optimization Methods:**
1. Buffer writes and sort by block ID
2. Merge adjacent block ranges
3. Single I/O for contiguous extent
4. Track coalescing statistics

**Your Task:**

```c
__STUDENT_CODE__
```

**Test Harness:**

```c
int main() {
    int passed = 0, total = 5;

    printf("Test 1: Initialize write coalescer... ");
    {
        WriteCoalescer wc;
        wc_init(&wc);
        if (wc.pending_count == 0 && wc.total_writes == 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
        wc_destroy(&wc);
    }

    printf("Test 2: Add single write... ");
    {
        WriteCoalescer wc;
        wc_init(&wc);
        uint8_t data[BLOCK_SIZE] = {0};
        wc_add_write(&wc, 0, data, BLOCK_SIZE);
        if (wc.pending_count == 1) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
        wc_destroy(&wc);
    }

    printf("Test 3: Coalesce adjacent writes... ");
    {
        WriteCoalescer wc;
        wc_init(&wc);
        uint8_t data[BLOCK_SIZE] = {0};
        wc_add_write(&wc, 0, data, BLOCK_SIZE);
        wc_add_write(&wc, 1, data, BLOCK_SIZE);
        wc_add_write(&wc, 2, data, BLOCK_SIZE);
        WriteExtent extents[MAX_PENDING];
        int count = wc_flush(&wc, extents, MAX_PENDING);
        // 3 adjacent writes should coalesce to 1 extent
        if (count == 1 && extents[0].block_count == 3) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
        wc_destroy(&wc);
    }

    printf("Test 4: Non-adjacent writes remain separate... ");
    {
        WriteCoalescer wc;
        wc_init(&wc);
        uint8_t data[BLOCK_SIZE] = {0};
        wc_add_write(&wc, 0, data, BLOCK_SIZE);
        wc_add_write(&wc, 5, data, BLOCK_SIZE);  // Gap
        wc_add_write(&wc, 10, data, BLOCK_SIZE); // Gap
        WriteExtent extents[MAX_PENDING];
        int count = wc_flush(&wc, extents, MAX_PENDING);
        if (count == 3) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
        wc_destroy(&wc);
    }

    printf("Test 5: Statistics tracking... ");
    {
        WriteCoalescer wc;
        wc_init(&wc);
        uint8_t data[BLOCK_SIZE] = {0};
        wc_add_write(&wc, 0, data, BLOCK_SIZE);
        wc_add_write(&wc, 1, data, BLOCK_SIZE);
        WriteExtent extents[MAX_PENDING];
        wc_flush(&wc, extents, MAX_PENDING);
        int total, coalesced;
        uint64_t saved;
        wc_get_stats(&wc, &total, &coalesced, &saved);
        if (total == 2 && coalesced >= 1) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
        wc_destroy(&wc);
    }

    printf("\\nScore: %d/%d\\n", passed, total);
    return 0;
}
```

**Scoring:** Total 5 points, Pass threshold 4/5 (80%)
'''

perf_opt["question_05.txt"] = '''## Task: Journal Compaction
**Language:** C
**Difficulty:** Hard
**Topics:** Journaling, Space Reclamation, Compaction

Implement journal compaction to reclaim space from obsolete entries.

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
    uint64_t lsn;           // Log sequence number
    uint64_t block_id;
    uint8_t data[BLOCK_SIZE];
    bool obsolete;          // Superseded by newer write
} JournalEntry;

typedef struct {
    JournalEntry entries[MAX_ENTRIES];
    int entry_count;
    uint64_t next_lsn;
    uint64_t space_used;
    uint64_t space_reclaimed;
} CompactingJournal;

void cj_init(CompactingJournal *cj);
uint64_t cj_append(CompactingJournal *cj, uint64_t block_id, const uint8_t *data);  // Returns LSN
void cj_mark_obsolete(CompactingJournal *cj, uint64_t block_id);  // Mark old versions obsolete
int cj_compact(CompactingJournal *cj);  // Remove obsolete entries, return count removed
void cj_get_stats(CompactingJournal *cj, uint64_t *used, uint64_t *reclaimed, int *active_entries);
void cj_destroy(CompactingJournal *cj);
```

**Baseline Metrics:**
- No compaction: Journal grows unbounded
- Space efficiency: 0% reclamation

**Target Metrics:**
- Identify obsolete entries: 100% accuracy
- Space reclaimed: >= 80% of obsolete space
- Compaction overhead: < 10% of I/O

**Potential Optimization Methods:**
1. Track latest version of each block
2. Mark superseded entries as obsolete
3. Compact by copying live entries
4. Update LSN mappings during compaction

**Your Task:**

```c
__STUDENT_CODE__
```

**Test Harness:**

```c
int main() {
    int passed = 0, total = 5;

    printf("Test 1: Initialize compacting journal... ");
    {
        CompactingJournal cj;
        cj_init(&cj);
        if (cj.entry_count == 0 && cj.next_lsn == 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
        cj_destroy(&cj);
    }

    printf("Test 2: Append entries... ");
    {
        CompactingJournal cj;
        cj_init(&cj);
        uint8_t data[BLOCK_SIZE] = {0};
        uint64_t lsn1 = cj_append(&cj, 0, data);
        uint64_t lsn2 = cj_append(&cj, 1, data);
        if (lsn2 > lsn1 && cj.entry_count == 2) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
        cj_destroy(&cj);
    }

    printf("Test 3: Mark obsolete on overwrite... ");
    {
        CompactingJournal cj;
        cj_init(&cj);
        uint8_t data[BLOCK_SIZE] = {0};
        cj_append(&cj, 0, data);  // First write to block 0
        cj_mark_obsolete(&cj, 0);  // Mark old version obsolete
        cj_append(&cj, 0, data);  // New write to block 0
        // First entry should be marked obsolete
        if (cj.entries[0].obsolete == true) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
        cj_destroy(&cj);
    }

    printf("Test 4: Compact removes obsolete entries... ");
    {
        CompactingJournal cj;
        cj_init(&cj);
        uint8_t data[BLOCK_SIZE] = {0};
        cj_append(&cj, 0, data);
        cj_mark_obsolete(&cj, 0);
        cj_append(&cj, 0, data);
        int before = cj.entry_count;
        int removed = cj_compact(&cj);
        if (removed == 1 && cj.entry_count == before - 1) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
        cj_destroy(&cj);
    }

    printf("Test 5: Space reclamation stats... ");
    {
        CompactingJournal cj;
        cj_init(&cj);
        uint8_t data[BLOCK_SIZE] = {0};
        cj_append(&cj, 0, data);
        cj_mark_obsolete(&cj, 0);
        cj_append(&cj, 0, data);
        cj_compact(&cj);
        uint64_t used, reclaimed;
        int active;
        cj_get_stats(&cj, &used, &reclaimed, &active);
        if (reclaimed > 0 && active == 1) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
        cj_destroy(&cj);
    }

    printf("\\nScore: %d/%d\\n", passed, total);
    return 0;
}
```

**Scoring:** Total 5 points, Pass threshold 4/5 (80%)
'''

perf_opt["question_06.txt"] = '''## Task: Ordered Write Batching
**Language:** C
**Difficulty:** Medium
**Topics:** Ordered Writes, Batching, Barrier Optimization

Implement ordered write batching to reduce barrier overhead while maintaining order.

**Provided Code Structure:**

```c
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdbool.h>
#include <stdint.h>

#define MAX_BATCH 128
#define BLOCK_SIZE 4096

typedef struct {
    uint64_t block_id;
    uint8_t data[BLOCK_SIZE];
    int order_group;  // Writes in same group can be reordered
} OrderedWrite;

typedef struct {
    OrderedWrite batch[MAX_BATCH];
    int batch_size;
    int current_group;
    int barriers_issued;
    int barriers_saved;
} OrderedBatcher;

void ob_init(OrderedBatcher *ob);
void ob_add_write(OrderedBatcher *ob, uint64_t block_id, const uint8_t *data, bool needs_barrier);
int ob_flush(OrderedBatcher *ob);  // Returns barriers issued
void ob_get_stats(OrderedBatcher *ob, int *total_writes, int *barriers_issued, int *barriers_saved);
void ob_destroy(OrderedBatcher *ob);
```

**Baseline Metrics:**
- Barrier after each write: 100 barriers for 100 writes
- High sync overhead

**Target Metrics:**
- Group writes between barriers: >= 50% barrier reduction
- Maintain ordering constraints
- Latency improvement: >= 30%

**Potential Optimization Methods:**
1. Group writes that don't need ordering between them
2. Single barrier per group
3. Track dependencies for correctness
4. Batch flushes to reduce syncs

**Your Task:**

```c
__STUDENT_CODE__
```

**Test Harness:**

```c
int main() {
    int passed = 0, total = 5;

    printf("Test 1: Initialize ordered batcher... ");
    {
        OrderedBatcher ob;
        ob_init(&ob);
        if (ob.batch_size == 0 && ob.barriers_issued == 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
        ob_destroy(&ob);
    }

    printf("Test 2: Add writes without barrier... ");
    {
        OrderedBatcher ob;
        ob_init(&ob);
        uint8_t data[BLOCK_SIZE] = {0};
        ob_add_write(&ob, 0, data, false);
        ob_add_write(&ob, 1, data, false);
        ob_add_write(&ob, 2, data, false);
        if (ob.batch_size == 3 && ob.current_group == 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
        ob_destroy(&ob);
    }

    printf("Test 3: Barrier creates new group... ");
    {
        OrderedBatcher ob;
        ob_init(&ob);
        uint8_t data[BLOCK_SIZE] = {0};
        ob_add_write(&ob, 0, data, false);
        ob_add_write(&ob, 1, data, true);  // Needs barrier
        ob_add_write(&ob, 2, data, false);
        // Should have 2 groups now
        if (ob.batch[2].order_group > ob.batch[0].order_group) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
        ob_destroy(&ob);
    }

    printf("Test 4: Flush issues correct barriers... ");
    {
        OrderedBatcher ob;
        ob_init(&ob);
        uint8_t data[BLOCK_SIZE] = {0};
        ob_add_write(&ob, 0, data, false);
        ob_add_write(&ob, 1, data, false);
        ob_add_write(&ob, 2, data, true);  // Barrier here
        ob_add_write(&ob, 3, data, false);
        int barriers = ob_flush(&ob);
        // Should have barrier between groups
        if (barriers >= 1) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
        ob_destroy(&ob);
    }

    printf("Test 5: Barriers saved tracking... ");
    {
        OrderedBatcher ob;
        ob_init(&ob);
        uint8_t data[BLOCK_SIZE] = {0};
        // 5 writes, only 1 barrier needed
        for (int i = 0; i < 4; i++) {
            ob_add_write(&ob, i, data, false);
        }
        ob_add_write(&ob, 4, data, true);
        ob_flush(&ob);
        int total, issued, saved;
        ob_get_stats(&ob, &total, &issued, &saved);
        // Saved 4 barriers (one per write) compared to naive approach
        if (total == 5 && saved >= 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
        ob_destroy(&ob);
    }

    printf("\\nScore: %d/%d\\n", passed, total);
    return 0;
}
```

**Scoring:** Total 5 points, Pass threshold 4/5 (80%)
'''

perf_opt["question_07.txt"] = '''## Task: Recovery Parallelization
**Language:** C
**Difficulty:** Hard
**Topics:** Recovery, Parallel I/O, Redo Logging

Implement parallel recovery to speed up crash recovery using multiple threads.

**Provided Code Structure:**

```c
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdbool.h>
#include <stdint.h>
#include <pthread.h>

#define MAX_LOG_ENTRIES 4096
#define MAX_THREADS 8
#define BLOCK_SIZE 4096

typedef struct {
    uint64_t lsn;
    uint64_t block_id;
    uint8_t data[BLOCK_SIZE];
} LogEntry;

typedef struct {
    LogEntry *entries;
    int entry_count;
    int start_idx;
    int end_idx;
    int replayed;
} RecoveryTask;

typedef struct {
    LogEntry log[MAX_LOG_ENTRIES];
    int log_size;
    int num_threads;
    double recovery_time_ms;
    int entries_replayed;
    pthread_t threads[MAX_THREADS];
    RecoveryTask tasks[MAX_THREADS];
} ParallelRecovery;

void pr_init(ParallelRecovery *pr, int num_threads);
void pr_load_log(ParallelRecovery *pr, const LogEntry *entries, int count);
double pr_run_recovery(ParallelRecovery *pr);  // Returns time in ms
void pr_get_stats(ParallelRecovery *pr, int *entries, double *time_ms, double *speedup);
void pr_destroy(ParallelRecovery *pr);
```

**Baseline Metrics:**
- Single-threaded recovery: 1 thread
- Linear recovery time

**Target Metrics:**
- Parallel speedup: >= 3x with 4 threads
- Correct replay: All entries replayed
- Thread efficiency: >= 75% utilization

**Potential Optimization Methods:**
1. Partition log by block ID ranges
2. Independent blocks can replay in parallel
3. Track dependencies for conflicting blocks
4. Load balance across threads

**Your Task:**

```c
__STUDENT_CODE__
```

**Test Harness:**

```c
int main() {
    int passed = 0, total = 5;

    printf("Test 1: Initialize parallel recovery... ");
    {
        ParallelRecovery pr;
        pr_init(&pr, 4);
        if (pr.num_threads == 4 && pr.log_size == 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
        pr_destroy(&pr);
    }

    printf("Test 2: Load log entries... ");
    {
        ParallelRecovery pr;
        pr_init(&pr, 4);
        LogEntry entries[10];
        for (int i = 0; i < 10; i++) {
            entries[i].lsn = i;
            entries[i].block_id = i;
        }
        pr_load_log(&pr, entries, 10);
        if (pr.log_size == 10) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
        pr_destroy(&pr);
    }

    printf("Test 3: Recovery completes... ");
    {
        ParallelRecovery pr;
        pr_init(&pr, 2);
        LogEntry entries[20];
        for (int i = 0; i < 20; i++) {
            entries[i].lsn = i;
            entries[i].block_id = i;
        }
        pr_load_log(&pr, entries, 20);
        double time = pr_run_recovery(&pr);
        if (time >= 0 && pr.entries_replayed == 20) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
        pr_destroy(&pr);
    }

    printf("Test 4: Multi-thread faster than single... ");
    {
        ParallelRecovery pr1, pr4;
        pr_init(&pr1, 1);
        pr_init(&pr4, 4);
        LogEntry entries[100];
        for (int i = 0; i < 100; i++) {
            entries[i].lsn = i;
            entries[i].block_id = i % 50;  // Some overlap
        }
        pr_load_log(&pr1, entries, 100);
        pr_load_log(&pr4, entries, 100);
        double time1 = pr_run_recovery(&pr1);
        double time4 = pr_run_recovery(&pr4);
        // 4 threads should be faster (or at least not slower)
        if (time4 <= time1 * 1.1) {  // Allow 10% margin
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
        pr_destroy(&pr1);
        pr_destroy(&pr4);
    }

    printf("Test 5: Stats tracking... ");
    {
        ParallelRecovery pr;
        pr_init(&pr, 2);
        LogEntry entries[10];
        for (int i = 0; i < 10; i++) {
            entries[i].lsn = i;
            entries[i].block_id = i;
        }
        pr_load_log(&pr, entries, 10);
        pr_run_recovery(&pr);
        int replayed;
        double time, speedup;
        pr_get_stats(&pr, &replayed, &time, &speedup);
        if (replayed == 10) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
        pr_destroy(&pr);
    }

    printf("\\nScore: %d/%d\\n", passed, total);
    return 0;
}
```

**Scoring:** Total 5 points, Pass threshold 4/5 (80%)
'''

perf_opt["question_08.txt"] = '''## Task: Checkpoint Interval Tuning
**Language:** C
**Difficulty:** Medium
**Topics:** Checkpointing, Tuning, Trade-offs

Implement adaptive checkpoint interval tuning based on workload characteristics.

**Provided Code Structure:**

```c
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdbool.h>
#include <stdint.h>

#define HISTORY_SIZE 32

typedef struct {
    double write_rate_mbps;
    double recovery_time_ms;
    uint64_t journal_usage_pct;
} WorkloadSample;

typedef struct {
    WorkloadSample history[HISTORY_SIZE];
    int history_count;
    double current_interval_ms;
    double min_interval_ms;
    double max_interval_ms;
    double target_recovery_ms;
    uint64_t journal_size_mb;
} CheckpointTuner;

void ct_init(CheckpointTuner *ct, double min_ms, double max_ms, double target_recovery_ms, uint64_t journal_mb);
void ct_record_sample(CheckpointTuner *ct, double write_rate, uint64_t journal_pct);
double ct_get_optimal_interval(CheckpointTuner *ct);  // Returns interval in ms
double ct_estimate_recovery_time(CheckpointTuner *ct);
void ct_get_stats(CheckpointTuner *ct, double *interval, double *est_recovery, double *efficiency);
```

**Baseline Metrics:**
- Fixed interval: May be too frequent (overhead) or too rare (long recovery)
- No adaptation to workload

**Target Metrics:**
- Recovery time: <= target (e.g., 5 seconds)
- Checkpoint overhead: <= 5% of throughput
- Adaptation speed: Converge within 10 samples

**Potential Optimization Methods:**
1. Track write rate history
2. Estimate journal fill rate
3. Calculate checkpoint frequency to meet recovery target
4. Balance overhead vs recovery time

**Your Task:**

```c
__STUDENT_CODE__
```

**Test Harness:**

```c
int main() {
    int passed = 0, total = 5;

    printf("Test 1: Initialize checkpoint tuner... ");
    {
        CheckpointTuner ct;
        ct_init(&ct, 1000, 60000, 5000, 256);  // 1s min, 60s max, 5s target, 256MB journal
        if (ct.min_interval_ms == 1000 && ct.max_interval_ms == 60000) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 2: Record workload samples... ");
    {
        CheckpointTuner ct;
        ct_init(&ct, 1000, 60000, 5000, 256);
        ct_record_sample(&ct, 50.0, 10);  // 50 MB/s, 10% full
        ct_record_sample(&ct, 55.0, 15);
        if (ct.history_count == 2) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 3: High write rate -> shorter interval... ");
    {
        CheckpointTuner ct;
        ct_init(&ct, 1000, 60000, 5000, 256);
        // High write rate
        for (int i = 0; i < 5; i++) {
            ct_record_sample(&ct, 100.0, 50 + i * 5);
        }
        double interval = ct_get_optimal_interval(&ct);
        // Should be toward min due to high write rate
        if (interval < 30000) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 4: Low write rate -> longer interval... ");
    {
        CheckpointTuner ct;
        ct_init(&ct, 1000, 60000, 5000, 256);
        // Low write rate
        for (int i = 0; i < 5; i++) {
            ct_record_sample(&ct, 10.0, 5);
        }
        double interval = ct_get_optimal_interval(&ct);
        // Should be toward max due to low write rate
        if (interval > 10000) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 5: Recovery time estimation... ");
    {
        CheckpointTuner ct;
        ct_init(&ct, 1000, 60000, 5000, 256);
        for (int i = 0; i < 5; i++) {
            ct_record_sample(&ct, 50.0, 20);
        }
        double recovery = ct_estimate_recovery_time(&ct);
        if (recovery > 0 && recovery < 60000) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("\\nScore: %d/%d\\n", passed, total);
    return 0;
}
```

**Scoring:** Total 5 points, Pass threshold 4/5 (80%)
'''

perf_opt["question_09.txt"] = '''## Task: Delta Journaling
**Language:** C
**Difficulty:** Hard
**Topics:** Journaling, Delta Encoding, Space Efficiency

Implement delta journaling to reduce journal space by storing only changed bytes.

**Provided Code Structure:**

```c
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdbool.h>
#include <stdint.h>

#define BLOCK_SIZE 4096
#define MAX_DELTAS 64

typedef struct {
    uint16_t offset;
    uint16_t length;
    uint8_t *data;
} Delta;

typedef struct {
    uint64_t block_id;
    Delta deltas[MAX_DELTAS];
    int delta_count;
    size_t total_delta_size;
} DeltaEntry;

typedef struct {
    DeltaEntry *entries;
    int entry_count;
    int max_entries;
    uint64_t full_blocks_saved;
    uint64_t bytes_saved;
} DeltaJournal;

void dj_init(DeltaJournal *dj, int max_entries);
bool dj_compute_delta(const uint8_t *old_block, const uint8_t *new_block, DeltaEntry *out);
bool dj_append(DeltaJournal *dj, uint64_t block_id, const uint8_t *old_block, const uint8_t *new_block);
bool dj_apply_delta(const uint8_t *base_block, const DeltaEntry *delta, uint8_t *out_block);
void dj_get_stats(DeltaJournal *dj, uint64_t *entries, uint64_t *bytes_saved, double *compression_ratio);
void dj_destroy(DeltaJournal *dj);
```

**Baseline Metrics:**
- Full block journaling: 4KB per write
- No compression

**Target Metrics:**
- Space savings: >= 60% for typical metadata updates
- Delta computation: < 1ms per block
- Correct reconstruction: 100%

**Potential Optimization Methods:**
1. Compare old and new block byte-by-byte
2. Identify contiguous changed regions
3. Store only changed regions with offsets
4. Fall back to full block if delta too large

**Your Task:**

```c
__STUDENT_CODE__
```

**Test Harness:**

```c
int main() {
    int passed = 0, total = 5;

    printf("Test 1: Initialize delta journal... ");
    {
        DeltaJournal dj;
        dj_init(&dj, 100);
        if (dj.entry_count == 0 && dj.max_entries == 100) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
        dj_destroy(&dj);
    }

    printf("Test 2: Compute delta for small change... ");
    {
        uint8_t old_block[BLOCK_SIZE] = {0};
        uint8_t new_block[BLOCK_SIZE] = {0};
        // Change only 10 bytes
        memset(new_block + 100, 0xFF, 10);
        DeltaEntry delta;
        bool ok = dj_compute_delta(old_block, new_block, &delta);
        if (ok && delta.delta_count >= 1 && delta.total_delta_size < BLOCK_SIZE) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 3: Apply delta reconstructs block... ");
    {
        uint8_t old_block[BLOCK_SIZE] = {0};
        uint8_t new_block[BLOCK_SIZE] = {0};
        uint8_t reconstructed[BLOCK_SIZE] = {0};
        memset(new_block + 50, 0xAA, 20);
        DeltaEntry delta;
        dj_compute_delta(old_block, new_block, &delta);
        bool ok = dj_apply_delta(old_block, &delta, reconstructed);
        if (ok && memcmp(reconstructed, new_block, BLOCK_SIZE) == 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 4: Append to journal tracks stats... ");
    {
        DeltaJournal dj;
        dj_init(&dj, 100);
        uint8_t old_block[BLOCK_SIZE] = {0};
        uint8_t new_block[BLOCK_SIZE] = {0};
        memset(new_block + 200, 0xBB, 50);
        dj_append(&dj, 0, old_block, new_block);
        if (dj.entry_count == 1 && dj.bytes_saved > 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
        dj_destroy(&dj);
    }

    printf("Test 5: Compression ratio calculation... ");
    {
        DeltaJournal dj;
        dj_init(&dj, 100);
        uint8_t old_block[BLOCK_SIZE] = {0};
        uint8_t new_block[BLOCK_SIZE] = {0};
        // Small change = high compression
        memset(new_block + 0, 0xCC, 8);
        dj_append(&dj, 0, old_block, new_block);
        uint64_t entries, saved;
        double ratio;
        dj_get_stats(&dj, &entries, &saved, &ratio);
        // 8 bytes changed out of 4096 = high ratio
        if (ratio > 1.0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
        dj_destroy(&dj);
    }

    printf("\\nScore: %d/%d\\n", passed, total);
    return 0;
}
```

**Scoring:** Total 5 points, Pass threshold 4/5 (80%)
'''

perf_opt["question_10.txt"] = '''## Task: Lazy Writeback Manager
**Language:** C
**Difficulty:** Medium
**Topics:** Writeback, Caching, Durability

Implement lazy writeback with configurable durability guarantees.

**Provided Code Structure:**

```c
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdbool.h>
#include <stdint.h>
#include <time.h>

#define MAX_DIRTY 512
#define BLOCK_SIZE 4096

typedef struct {
    uint64_t block_id;
    uint8_t data[BLOCK_SIZE];
    time_t dirty_time;
    bool synced;
} DirtyBlock;

typedef struct {
    DirtyBlock dirty[MAX_DIRTY];
    int dirty_count;
    double max_dirty_age_ms;
    int max_dirty_blocks;
    int writebacks_performed;
    uint64_t bytes_written;
} LazyWriteback;

void lw_init(LazyWriteback *lw, double max_age_ms, int max_blocks);
bool lw_mark_dirty(LazyWriteback *lw, uint64_t block_id, const uint8_t *data);
int lw_writeback_expired(LazyWriteback *lw);  // Write blocks older than max_age, return count
int lw_writeback_all(LazyWriteback *lw);  // Force write all dirty, return count
bool lw_sync_block(LazyWriteback *lw, uint64_t block_id);  // Sync specific block
void lw_get_stats(LazyWriteback *lw, int *dirty_count, int *writebacks, uint64_t *bytes);
void lw_destroy(LazyWriteback *lw);
```

**Baseline Metrics:**
- Immediate writeback: Sync after every write
- 100% I/O overhead

**Target Metrics:**
- Batched writeback: >= 50% I/O reduction
- Age-based expiry: Configurable durability
- Forced sync: On-demand for critical data

**Potential Optimization Methods:**
1. Buffer dirty blocks in memory
2. Track dirty time for expiry
3. Batch writebacks periodically
4. Priority sync for important blocks

**Your Task:**

```c
__STUDENT_CODE__
```

**Test Harness:**

```c
int main() {
    int passed = 0, total = 5;

    printf("Test 1: Initialize lazy writeback... ");
    {
        LazyWriteback lw;
        lw_init(&lw, 5000, 100);  // 5s max age, 100 blocks max
        if (lw.max_dirty_age_ms == 5000 && lw.dirty_count == 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
        lw_destroy(&lw);
    }

    printf("Test 2: Mark blocks dirty... ");
    {
        LazyWriteback lw;
        lw_init(&lw, 5000, 100);
        uint8_t data[BLOCK_SIZE] = {0};
        lw_mark_dirty(&lw, 0, data);
        lw_mark_dirty(&lw, 1, data);
        if (lw.dirty_count == 2) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
        lw_destroy(&lw);
    }

    printf("Test 3: Writeback all forces sync... ");
    {
        LazyWriteback lw;
        lw_init(&lw, 5000, 100);
        uint8_t data[BLOCK_SIZE] = {0};
        lw_mark_dirty(&lw, 0, data);
        lw_mark_dirty(&lw, 1, data);
        lw_mark_dirty(&lw, 2, data);
        int written = lw_writeback_all(&lw);
        if (written == 3 && lw.dirty_count == 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
        lw_destroy(&lw);
    }

    printf("Test 4: Sync specific block... ");
    {
        LazyWriteback lw;
        lw_init(&lw, 5000, 100);
        uint8_t data[BLOCK_SIZE] = {0};
        lw_mark_dirty(&lw, 5, data);
        lw_mark_dirty(&lw, 10, data);
        bool ok = lw_sync_block(&lw, 5);
        // Block 5 should be synced, block 10 still dirty
        if (ok) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
        lw_destroy(&lw);
    }

    printf("Test 5: Stats tracking... ");
    {
        LazyWriteback lw;
        lw_init(&lw, 5000, 100);
        uint8_t data[BLOCK_SIZE] = {0};
        lw_mark_dirty(&lw, 0, data);
        lw_mark_dirty(&lw, 1, data);
        lw_writeback_all(&lw);
        int dirty, writebacks;
        uint64_t bytes;
        lw_get_stats(&lw, &dirty, &writebacks, &bytes);
        if (dirty == 0 && writebacks == 2 && bytes == 2 * BLOCK_SIZE) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
        lw_destroy(&lw);
    }

    printf("\\nScore: %d/%d\\n", passed, total);
    return 0;
}
```

**Scoring:** Total 5 points, Pass threshold 4/5 (80%)
'''

perf_opt["question_11.txt"] = '''## Task: Log-Structured Journal
**Language:** C
**Difficulty:** Hard
**Topics:** Log-Structured, Sequential I/O, Append-Only

Implement log-structured journaling to maximize sequential write performance.

**Provided Code Structure:**

```c
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdbool.h>
#include <stdint.h>

#define SEGMENT_SIZE (1024 * 1024)  // 1MB segments
#define BLOCK_SIZE 4096
#define MAX_SEGMENTS 64

typedef struct {
    uint64_t segment_id;
    uint64_t write_offset;
    uint8_t *data;
    bool sealed;
} Segment;

typedef struct {
    Segment segments[MAX_SEGMENTS];
    int segment_count;
    int active_segment;
    uint64_t total_written;
    uint64_t sequential_writes;
    uint64_t random_writes_avoided;
} LogStructuredJournal;

void lsj_init(LogStructuredJournal *lsj);
uint64_t lsj_append(LogStructuredJournal *lsj, const uint8_t *data, size_t len);  // Returns offset
bool lsj_seal_segment(LogStructuredJournal *lsj);  // Seal current, start new
bool lsj_read(LogStructuredJournal *lsj, uint64_t offset, uint8_t *out, size_t len);
void lsj_get_stats(LogStructuredJournal *lsj, uint64_t *written, uint64_t *sequential, double *efficiency);
void lsj_destroy(LogStructuredJournal *lsj);
```

**Baseline Metrics:**
- Random writes: Scattered across journal
- Low sequential throughput

**Target Metrics:**
- Sequential write ratio: >= 95%
- Throughput: >= 80% of disk sequential bandwidth
- Segment utilization: >= 90%

**Potential Optimization Methods:**
1. Append-only writes within segments
2. Seal full segments atomically
3. Allocate new segments on demand
4. Track write patterns for stats

**Your Task:**

```c
__STUDENT_CODE__
```

**Test Harness:**

```c
int main() {
    int passed = 0, total = 5;

    printf("Test 1: Initialize log-structured journal... ");
    {
        LogStructuredJournal lsj;
        lsj_init(&lsj);
        if (lsj.segment_count >= 1 && lsj.active_segment == 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
        lsj_destroy(&lsj);
    }

    printf("Test 2: Append data returns offset... ");
    {
        LogStructuredJournal lsj;
        lsj_init(&lsj);
        uint8_t data[BLOCK_SIZE] = "test data";
        uint64_t off1 = lsj_append(&lsj, data, BLOCK_SIZE);
        uint64_t off2 = lsj_append(&lsj, data, BLOCK_SIZE);
        if (off2 > off1) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
        lsj_destroy(&lsj);
    }

    printf("Test 3: Read back appended data... ");
    {
        LogStructuredJournal lsj;
        lsj_init(&lsj);
        uint8_t data[BLOCK_SIZE] = "hello journal";
        uint8_t read_buf[BLOCK_SIZE] = {0};
        uint64_t off = lsj_append(&lsj, data, BLOCK_SIZE);
        bool ok = lsj_read(&lsj, off, read_buf, BLOCK_SIZE);
        if (ok && memcmp(data, read_buf, 13) == 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
        lsj_destroy(&lsj);
    }

    printf("Test 4: Seal segment and continue... ");
    {
        LogStructuredJournal lsj;
        lsj_init(&lsj);
        uint8_t data[BLOCK_SIZE] = {0};
        // Fill up and seal
        for (int i = 0; i < 100; i++) {
            lsj_append(&lsj, data, BLOCK_SIZE);
        }
        int before = lsj.active_segment;
        lsj_seal_segment(&lsj);
        // Should have new active segment
        if (lsj.segments[before].sealed) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
        lsj_destroy(&lsj);
    }

    printf("Test 5: Sequential write efficiency... ");
    {
        LogStructuredJournal lsj;
        lsj_init(&lsj);
        uint8_t data[BLOCK_SIZE] = {0};
        for (int i = 0; i < 50; i++) {
            lsj_append(&lsj, data, BLOCK_SIZE);
        }
        uint64_t written, sequential;
        double efficiency;
        lsj_get_stats(&lsj, &written, &sequential, &efficiency);
        // All writes should be sequential
        if (efficiency >= 0.9) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
        lsj_destroy(&lsj);
    }

    printf("\\nScore: %d/%d\\n", passed, total);
    return 0;
}
```

**Scoring:** Total 5 points, Pass threshold 4/5 (80%)
'''

perf_opt["question_12.txt"] = '''## Task: Metadata-Only Journaling
**Language:** C
**Difficulty:** Medium
**Topics:** Journaling, Metadata, Performance Trade-offs

Implement metadata-only journaling to reduce journal I/O for data-heavy workloads.

**Provided Code Structure:**

```c
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdbool.h>
#include <stdint.h>

#define BLOCK_SIZE 4096
#define MAX_ENTRIES 256

typedef enum { BLOCK_METADATA, BLOCK_DATA } BlockType;

typedef struct {
    uint64_t block_id;
    BlockType type;
    uint8_t data[BLOCK_SIZE];
} JournalEntry;

typedef struct {
    JournalEntry entries[MAX_ENTRIES];
    int entry_count;
    bool metadata_only;
    uint64_t metadata_journaled;
    uint64_t data_skipped;
    uint64_t bytes_saved;
} MetadataJournal;

void mj_init(MetadataJournal *mj, bool metadata_only);
bool mj_journal_write(MetadataJournal *mj, uint64_t block_id, BlockType type, const uint8_t *data);
bool mj_commit(MetadataJournal *mj);
void mj_get_stats(MetadataJournal *mj, uint64_t *meta_count, uint64_t *data_skipped, uint64_t *saved);
void mj_destroy(MetadataJournal *mj);
```

**Baseline Metrics:**
- Full data journaling: All blocks journaled
- 2x write amplification

**Target Metrics:**
- Metadata only: Skip data blocks
- Write reduction: >= 70% for data-heavy workloads
- Metadata consistency: 100% guaranteed

**Potential Optimization Methods:**
1. Classify blocks as metadata vs data
2. Journal only metadata blocks
3. Order data writes before metadata commits
4. Track statistics on savings

**Your Task:**

```c
__STUDENT_CODE__
```

**Test Harness:**

```c
int main() {
    int passed = 0, total = 5;

    printf("Test 1: Initialize metadata journal... ");
    {
        MetadataJournal mj;
        mj_init(&mj, true);  // Metadata-only mode
        if (mj.metadata_only && mj.entry_count == 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
        mj_destroy(&mj);
    }

    printf("Test 2: Metadata blocks are journaled... ");
    {
        MetadataJournal mj;
        mj_init(&mj, true);
        uint8_t data[BLOCK_SIZE] = {0};
        mj_journal_write(&mj, 0, BLOCK_METADATA, data);
        if (mj.entry_count == 1 && mj.metadata_journaled == 1) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
        mj_destroy(&mj);
    }

    printf("Test 3: Data blocks skipped in metadata-only mode... ");
    {
        MetadataJournal mj;
        mj_init(&mj, true);
        uint8_t data[BLOCK_SIZE] = {0};
        mj_journal_write(&mj, 0, BLOCK_DATA, data);
        if (mj.entry_count == 0 && mj.data_skipped == 1) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
        mj_destroy(&mj);
    }

    printf("Test 4: Full journaling mode journals all... ");
    {
        MetadataJournal mj;
        mj_init(&mj, false);  // Full journaling
        uint8_t data[BLOCK_SIZE] = {0};
        mj_journal_write(&mj, 0, BLOCK_METADATA, data);
        mj_journal_write(&mj, 1, BLOCK_DATA, data);
        if (mj.entry_count == 2) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
        mj_destroy(&mj);
    }

    printf("Test 5: Bytes saved tracking... ");
    {
        MetadataJournal mj;
        mj_init(&mj, true);
        uint8_t data[BLOCK_SIZE] = {0};
        mj_journal_write(&mj, 0, BLOCK_METADATA, data);
        mj_journal_write(&mj, 1, BLOCK_DATA, data);
        mj_journal_write(&mj, 2, BLOCK_DATA, data);
        mj_journal_write(&mj, 3, BLOCK_DATA, data);
        uint64_t meta, skipped, saved;
        mj_get_stats(&mj, &meta, &skipped, &saved);
        // 3 data blocks skipped = 3 * BLOCK_SIZE saved
        if (skipped == 3 && saved == 3 * BLOCK_SIZE) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
        mj_destroy(&mj);
    }

    printf("\\nScore: %d/%d\\n", passed, total);
    return 0;
}
```

**Scoring:** Total 5 points, Pass threshold 4/5 (80%)
'''

# Write all performance optimization files
os.makedirs(BASE_DIR, exist_ok=True)
for filename, content in perf_opt.items():
    filepath = os.path.join(BASE_DIR, filename)
    with open(filepath, 'w') as f:
        f.write(content)
    print(f"Written: performance_optimizations/{filename}")

print("\nAll performance optimization questions fixed!")
