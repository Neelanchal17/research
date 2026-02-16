#!/usr/bin/env python3
"""
Script to fix log_structured_fs performance_optimizations questions:
- Add metrics, baseline, target, potential methods
- Convert to C language with test harness
- Include __STUDENT_CODE__ placeholder
"""

import os

BASE_DIR = "/home/daixuan2/Storage-System-Design-Benchmark/synthetic_task_generation/generated_questions/claude-code-round0/log_structured_fs"

PERF_QUESTIONS = {
    "question_01.txt": '''# Performance Optimization Question 1: Segment Write Throughput
**Type:** METRIC_THRESHOLD
**Difficulty:** Medium
**Topics:** LFS, Segment Management, Write Throughput
**Language:** C

**Performance Metric:** Write throughput (bytes per second)
**Measurement Method:** Total bytes written / total time
**Baseline:** 20 MB/s with naive sequential writes
**Target:** >50 MB/s with optimized buffering

**Potential Optimization Methods:**
- Buffer writes until segment is full before flushing
- Use larger segment sizes to amortize seek overhead
- Batch multiple file writes into single segment
- Align writes to disk block boundaries

**Task:**
Optimize the segment writer to maximize throughput by buffering writes.

**Unoptimized Code:**
```c
#include <stdint.h>
#include <stdbool.h>
#include <string.h>

#define BLOCK_SIZE 4096
#define SEGMENT_SIZE (1024 * 1024)  /* 1 MB */

typedef struct {
    uint8_t *disk;
    size_t disk_pos;
    size_t writes_count;
} NaiveWriter;

/* Baseline: Writes each block immediately */
void naive_write_block(NaiveWriter *w, const uint8_t *data, size_t len) {
    memcpy(w->disk + w->disk_pos, data, len);
    w->disk_pos += len;
    w->writes_count++;
    /* Each write is a separate operation - no batching */
}
```

**Required Implementation:**
```c
typedef struct {
    uint8_t segment_buffer[SEGMENT_SIZE];
    size_t buffer_offset;
    uint8_t *disk;
    size_t disk_pos;
    size_t segments_written;
    size_t total_bytes;
} OptimizedWriter;

/* Initialize optimized writer */
void opt_writer_init(OptimizedWriter *w, uint8_t *disk);

/* Add data to buffer. Returns true if buffered, false if flush needed first */
bool opt_writer_add(OptimizedWriter *w, const uint8_t *data, size_t len);

/* Flush segment to disk when full */
void opt_writer_flush(OptimizedWriter *w);

/* Get total bytes written */
size_t opt_writer_get_bytes(OptimizedWriter *w);

/* Get number of segment flushes (should be minimized) */
size_t opt_writer_get_flushes(OptimizedWriter *w);
```

**Test Harness:**
```c
#include <stdio.h>
#include <stdint.h>
#include <stdbool.h>
#include <string.h>

#define BLOCK_SIZE 4096
#define SEGMENT_SIZE (1024 * 1024)

typedef struct {
    uint8_t segment_buffer[SEGMENT_SIZE];
    size_t buffer_offset;
    uint8_t *disk;
    size_t disk_pos;
    size_t segments_written;
    size_t total_bytes;
} OptimizedWriter;

static uint8_t disk_storage[10 * SEGMENT_SIZE];

/* Student's implementation */
__STUDENT_CODE__

int main() {
    int passed = 0;
    OptimizedWriter w;
    uint8_t block[BLOCK_SIZE];
    memset(block, 'A', BLOCK_SIZE);

    /* Test 1: Buffering works - no flush until full */
    opt_writer_init(&w, disk_storage);
    for (int i = 0; i < 100; i++) {
        opt_writer_add(&w, block, BLOCK_SIZE);
    }
    if (opt_writer_get_flushes(&w) == 0) {
        printf("Test 1 (buffering): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (buffering): FAIL\\n");
    }

    /* Test 2: Auto-flush when buffer full */
    opt_writer_init(&w, disk_storage);
    for (int i = 0; i < 300; i++) {  /* 300 * 4KB > 1MB */
        opt_writer_add(&w, block, BLOCK_SIZE);
    }
    if (opt_writer_get_flushes(&w) >= 1) {
        printf("Test 2 (auto flush): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (auto flush): FAIL\\n");
    }

    /* Test 3: Bytes tracked correctly */
    opt_writer_init(&w, disk_storage);
    for (int i = 0; i < 50; i++) {
        opt_writer_add(&w, block, BLOCK_SIZE);
    }
    if (opt_writer_get_bytes(&w) == 50 * BLOCK_SIZE) {
        printf("Test 3 (byte tracking): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (byte tracking): FAIL\\n");
    }

    /* Test 4: Throughput improvement - fewer flushes than writes */
    opt_writer_init(&w, disk_storage);
    int writes = 1000;
    for (int i = 0; i < writes; i++) {
        opt_writer_add(&w, block, BLOCK_SIZE);
    }
    opt_writer_flush(&w);
    size_t flushes = opt_writer_get_flushes(&w);
    if (flushes < writes / 10) {  /* At least 10x fewer flushes */
        printf("Test 4 (throughput: %zu flushes for %d writes): PASS\\n", flushes, writes);
        passed++;
    } else {
        printf("Test 4 (throughput): FAIL\\n");
    }

    printf("Score: %d/4\\n", passed);
    return passed == 4 ? 0 : 1;
}
```

**Evaluation Script:**
```python
def evaluate(optimized_code: str) -> dict:
    result = compile_and_run_c(optimized_code, test_harness, "-O2")
    return {"score": result.passed / 4, "passed": result.passed, "total": 4}
```

**Scoring:**
- Each test: 25%
- Pass threshold: 3/4 tests (75%)
''',

    "question_02.txt": '''# Performance Optimization Question 2: Cleaning Efficiency
**Type:** METRIC_THRESHOLD
**Difficulty:** Hard
**Topics:** LFS, Garbage Collection, Cost-Benefit
**Language:** C

**Performance Metric:** Cleaning efficiency (bytes reclaimed / bytes written during clean)
**Measurement Method:** Freed space / (live data copied + new segment overhead)
**Baseline:** 50% efficiency with random segment selection
**Target:** >80% efficiency with cost-benefit selection

**Potential Optimization Methods:**
- Cost-benefit analysis: (1-u)*age/(1+u)
- Prioritize segments with low utilization
- Consider segment age (cold data more stable)
- Greedy selection of best candidates

**Task:**
Implement efficient segment selection for garbage collection.

**Required Implementation:**
```c
#include <stdint.h>
#include <stdbool.h>

#define MAX_SEGMENTS 64

typedef struct {
    double utilization;  /* 0.0 to 1.0 */
    uint32_t age;        /* Higher = older */
    bool is_free;
} SegmentMeta;

typedef struct {
    SegmentMeta segments[MAX_SEGMENTS];
    int num_segments;
} CleanerState;

/* Initialize cleaner state */
void cleaner_init(CleanerState *cs, int num_segments);

/* Set segment metadata */
void cleaner_set_segment(CleanerState *cs, int seg_id, double util, uint32_t age);

/* Calculate cost-benefit score for segment */
double cleaner_calc_score(CleanerState *cs, int seg_id);

/* Select best segment to clean (highest score, not free) */
int cleaner_select_best(CleanerState *cs);

/* Mark segment as cleaned (free) */
void cleaner_mark_free(CleanerState *cs, int seg_id);

/* Get average utilization of non-free segments */
double cleaner_avg_utilization(CleanerState *cs);
```

**Test Harness:**
```c
#include <stdio.h>
#include <stdint.h>
#include <stdbool.h>
#include <math.h>

#define MAX_SEGMENTS 64

typedef struct {
    double utilization;
    uint32_t age;
    bool is_free;
} SegmentMeta;

typedef struct {
    SegmentMeta segments[MAX_SEGMENTS];
    int num_segments;
} CleanerState;

/* Student's implementation */
__STUDENT_CODE__

int main() {
    int passed = 0;
    CleanerState cs;

    /* Test 1: Cost-benefit formula correct */
    cleaner_init(&cs, 10);
    cleaner_set_segment(&cs, 0, 0.5, 10);  /* (1-0.5)*10/(1+0.5) = 3.33 */
    double score = cleaner_calc_score(&cs, 0);
    if (fabs(score - 3.33) < 0.1) {
        printf("Test 1 (formula): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (formula): FAIL (got %.2f)\\n", score);
    }

    /* Test 2: Selects segment with highest score */
    cleaner_init(&cs, 5);
    cleaner_set_segment(&cs, 0, 0.8, 20);  /* (0.2*20)/1.8 = 2.22 */
    cleaner_set_segment(&cs, 1, 0.3, 20);  /* (0.7*20)/1.3 = 10.77 */
    cleaner_set_segment(&cs, 2, 0.5, 10);  /* (0.5*10)/1.5 = 3.33 */
    int best = cleaner_select_best(&cs);
    if (best == 1) {
        printf("Test 2 (select best): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (select best): FAIL (got %d)\\n", best);
    }

    /* Test 3: Full segments have 0 score */
    cleaner_set_segment(&cs, 3, 1.0, 100);
    if (fabs(cleaner_calc_score(&cs, 3)) < 0.01) {
        printf("Test 3 (full = 0): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (full = 0): FAIL\\n");
    }

    /* Test 4: Free segments not selected */
    cleaner_mark_free(&cs, 1);  /* Mark best as free */
    best = cleaner_select_best(&cs);
    if (best != 1 && best >= 0) {
        printf("Test 4 (skip free): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (skip free): FAIL\\n");
    }

    /* Test 5: Efficiency improvement over random */
    cleaner_init(&cs, 20);
    for (int i = 0; i < 20; i++) {
        cleaner_set_segment(&cs, i, 0.1 * (i % 10), 100 - i * 3);
    }
    /* Multiple selections should pick low utilization first */
    int selections[5];
    for (int i = 0; i < 5; i++) {
        selections[i] = cleaner_select_best(&cs);
        if (selections[i] >= 0) cleaner_mark_free(&cs, selections[i]);
    }
    /* Check that selected segments have low average utilization */
    int good_selections = 0;
    for (int i = 0; i < 5; i++) {
        if (selections[i] >= 0 && cs.segments[selections[i]].utilization < 0.5) {
            good_selections++;
        }
    }
    if (good_selections >= 4) {
        printf("Test 5 (efficiency): PASS\\n");
        passed++;
    } else {
        printf("Test 5 (efficiency): FAIL\\n");
    }

    printf("Score: %d/5\\n", passed);
    return passed >= 4 ? 0 : 1;
}
```

**Evaluation Script:**
```python
def evaluate(optimized_code: str) -> dict:
    result = compile_and_run_c(optimized_code, test_harness, "-O2 -lm")
    return {"score": result.passed / 5, "passed": result.passed, "total": 5}
```

**Scoring:**
- Each test: 20%
- Pass threshold: 4/5 tests (80%)
''',

    "question_03.txt": '''# Performance Optimization Question 3: Imap Cache Performance
**Type:** METRIC_THRESHOLD
**Difficulty:** Medium
**Topics:** LFS, Caching, Inode Map
**Language:** C

**Performance Metric:** Cache hit rate
**Measurement Method:** Cache hits / total lookups
**Baseline:** 0% with no caching
**Target:** >80% hit rate with LRU cache

**Potential Optimization Methods:**
- LRU eviction policy
- Cache recently accessed inode locations
- Prefetch nearby inodes
- Batch imap reads

**Task:**
Implement an imap cache with LRU eviction.

**Required Implementation:**
```c
#include <stdint.h>
#include <stdbool.h>

#define CACHE_SIZE 16

typedef struct {
    int32_t inode_num;
    int32_t disk_addr;
    uint32_t access_time;
    bool valid;
} CacheEntry;

typedef struct {
    CacheEntry entries[CACHE_SIZE];
    uint32_t current_time;
    uint32_t hits;
    uint32_t misses;
} ImapCache;

/* Initialize cache */
void cache_init(ImapCache *c);

/* Lookup inode in cache. Returns disk_addr or -1 if miss */
int32_t cache_lookup(ImapCache *c, int32_t inode_num);

/* Insert/update entry in cache (evict LRU if needed) */
void cache_insert(ImapCache *c, int32_t inode_num, int32_t disk_addr);

/* Get cache hit rate */
double cache_get_hit_rate(ImapCache *c);

/* Invalidate entry for inode */
void cache_invalidate(ImapCache *c, int32_t inode_num);
```

**Test Harness:**
```c
#include <stdio.h>
#include <stdint.h>
#include <stdbool.h>
#include <math.h>

#define CACHE_SIZE 16

typedef struct {
    int32_t inode_num;
    int32_t disk_addr;
    uint32_t access_time;
    bool valid;
} CacheEntry;

typedef struct {
    CacheEntry entries[CACHE_SIZE];
    uint32_t current_time;
    uint32_t hits;
    uint32_t misses;
} ImapCache;

/* Student's implementation */
__STUDENT_CODE__

int main() {
    int passed = 0;
    ImapCache c;

    /* Test 1: Miss then hit */
    cache_init(&c);
    if (cache_lookup(&c, 1) == -1) {
        cache_insert(&c, 1, 100);
        if (cache_lookup(&c, 1) == 100) {
            printf("Test 1 (miss then hit): PASS\\n");
            passed++;
        } else {
            printf("Test 1 (miss then hit): FAIL\\n");
        }
    } else {
        printf("Test 1 (miss then hit): FAIL\\n");
    }

    /* Test 2: LRU eviction */
    cache_init(&c);
    for (int i = 0; i < CACHE_SIZE + 5; i++) {
        cache_lookup(&c, i);  /* Miss */
        cache_insert(&c, i, i * 10);
    }
    /* First entries should be evicted */
    if (cache_lookup(&c, 0) == -1 && cache_lookup(&c, CACHE_SIZE + 4) == (CACHE_SIZE + 4) * 10) {
        printf("Test 2 (LRU eviction): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (LRU eviction): FAIL\\n");
    }

    /* Test 3: Hit rate calculation */
    cache_init(&c);
    cache_insert(&c, 1, 100);
    cache_insert(&c, 2, 200);
    cache_lookup(&c, 1);  /* Hit */
    cache_lookup(&c, 2);  /* Hit */
    cache_lookup(&c, 3);  /* Miss */
    cache_lookup(&c, 1);  /* Hit */
    double hr = cache_get_hit_rate(&c);
    if (hr >= 0.7 && hr <= 0.8) {  /* 3/4 = 0.75 */
        printf("Test 3 (hit rate): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (hit rate): FAIL (got %.2f)\\n", hr);
    }

    /* Test 4: Invalidation */
    cache_init(&c);
    cache_insert(&c, 5, 500);
    cache_invalidate(&c, 5);
    if (cache_lookup(&c, 5) == -1) {
        printf("Test 4 (invalidate): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (invalidate): FAIL\\n");
    }

    /* Test 5: Working set fits in cache */
    cache_init(&c);
    for (int round = 0; round < 5; round++) {
        for (int i = 0; i < CACHE_SIZE; i++) {
            if (cache_lookup(&c, i) == -1) {
                cache_insert(&c, i, i * 10);
            }
        }
    }
    hr = cache_get_hit_rate(&c);
    if (hr >= 0.75) {  /* Most lookups after first round should hit */
        printf("Test 5 (working set): PASS\\n");
        passed++;
    } else {
        printf("Test 5 (working set): FAIL (hr=%.2f)\\n", hr);
    }

    printf("Score: %d/5\\n", passed);
    return passed >= 4 ? 0 : 1;
}
```

**Evaluation Script:**
```python
def evaluate(optimized_code: str) -> dict:
    result = compile_and_run_c(optimized_code, test_harness, "-O2 -lm")
    return {"score": result.passed / 5, "passed": result.passed, "total": 5}
```

**Scoring:**
- Each test: 20%
- Pass threshold: 4/5 tests (80%)
''',

    "question_04.txt": '''# Performance Optimization Question 4: Write Coalescing
**Type:** METRIC_THRESHOLD
**Difficulty:** Medium
**Topics:** LFS, Write Buffering, Block Coalescing
**Language:** C

**Performance Metric:** Write amplification (blocks written / logical blocks)
**Measurement Method:** Physical writes / unique block updates
**Baseline:** 3x with no coalescing (multiple writes to same block)
**Target:** <1.2x with coalescing

**Potential Optimization Methods:**
- Coalesce multiple writes to same block before flush
- Track dirty regions within blocks
- Batch updates for same inode
- Delay writes until segment flush

**Task:**
Implement write coalescing to reduce write amplification.

**Required Implementation:**
```c
#include <stdint.h>
#include <stdbool.h>
#include <string.h>

#define MAX_PENDING 64
#define BLOCK_SIZE 512

typedef struct {
    int32_t inode;
    int32_t block_num;
    uint8_t data[BLOCK_SIZE];
    bool valid;
} PendingBlock;

typedef struct {
    PendingBlock pending[MAX_PENDING];
    int count;
    size_t logical_writes;
    size_t physical_writes;
} WriteCoalescer;

/* Initialize coalescer */
void coal_init(WriteCoalescer *wc);

/* Add/update a block write. Coalesces if same inode+block exists */
bool coal_write(WriteCoalescer *wc, int32_t inode, int32_t block_num,
                const uint8_t *data, size_t len);

/* Flush all pending blocks. Returns blocks written */
int coal_flush(WriteCoalescer *wc, uint8_t *disk);

/* Get write amplification ratio */
double coal_get_amplification(WriteCoalescer *wc);
```

**Test Harness:**
```c
#include <stdio.h>
#include <stdint.h>
#include <stdbool.h>
#include <string.h>
#include <math.h>

#define MAX_PENDING 64
#define BLOCK_SIZE 512

typedef struct {
    int32_t inode;
    int32_t block_num;
    uint8_t data[BLOCK_SIZE];
    bool valid;
} PendingBlock;

typedef struct {
    PendingBlock pending[MAX_PENDING];
    int count;
    size_t logical_writes;
    size_t physical_writes;
} WriteCoalescer;

static uint8_t disk[32768];

/* Student's implementation */
__STUDENT_CODE__

int main() {
    int passed = 0;
    WriteCoalescer wc;
    uint8_t data[BLOCK_SIZE];
    memset(data, 'X', BLOCK_SIZE);

    /* Test 1: Basic write and flush */
    coal_init(&wc);
    coal_write(&wc, 1, 0, data, BLOCK_SIZE);
    int written = coal_flush(&wc, disk);
    if (written == 1) {
        printf("Test 1 (basic write): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (basic write): FAIL\\n");
    }

    /* Test 2: Coalesce multiple writes to same block */
    coal_init(&wc);
    coal_write(&wc, 1, 0, data, BLOCK_SIZE);
    coal_write(&wc, 1, 0, data, BLOCK_SIZE);  /* Same block */
    coal_write(&wc, 1, 0, data, BLOCK_SIZE);  /* Same block */
    written = coal_flush(&wc, disk);
    if (written == 1) {  /* Only 1 physical write */
        printf("Test 2 (coalesce): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (coalesce): FAIL (wrote %d)\\n", written);
    }

    /* Test 3: Different blocks not coalesced */
    coal_init(&wc);
    coal_write(&wc, 1, 0, data, BLOCK_SIZE);
    coal_write(&wc, 1, 1, data, BLOCK_SIZE);
    coal_write(&wc, 1, 2, data, BLOCK_SIZE);
    written = coal_flush(&wc, disk);
    if (written == 3) {
        printf("Test 3 (different blocks): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (different blocks): FAIL\\n");
    }

    /* Test 4: Write amplification reduced */
    coal_init(&wc);
    for (int i = 0; i < 10; i++) {
        coal_write(&wc, 1, 0, data, BLOCK_SIZE);  /* Same block 10 times */
    }
    coal_flush(&wc, disk);
    double amp = coal_get_amplification(&wc);
    if (amp < 1.2) {
        printf("Test 4 (amplification %.2f): PASS\\n", amp);
        passed++;
    } else {
        printf("Test 4 (amplification %.2f): FAIL\\n", amp);
    }

    /* Test 5: Mixed workload */
    coal_init(&wc);
    for (int i = 0; i < 5; i++) {
        coal_write(&wc, 1, 0, data, BLOCK_SIZE);
        coal_write(&wc, 1, 1, data, BLOCK_SIZE);
        coal_write(&wc, 2, 0, data, BLOCK_SIZE);
    }
    written = coal_flush(&wc, disk);
    if (written == 3) {  /* 3 unique blocks */
        printf("Test 5 (mixed workload): PASS\\n");
        passed++;
    } else {
        printf("Test 5 (mixed workload): FAIL (wrote %d)\\n", written);
    }

    printf("Score: %d/5\\n", passed);
    return passed >= 4 ? 0 : 1;
}
```

**Evaluation Script:**
```python
def evaluate(optimized_code: str) -> dict:
    result = compile_and_run_c(optimized_code, test_harness, "-O2 -lm")
    return {"score": result.passed / 5, "passed": result.passed, "total": 5}
```

**Scoring:**
- Each test: 20%
- Pass threshold: 4/5 tests (80%)
''',

    "question_05.txt": '''# Performance Optimization Question 5: Read Ahead for Sequential Access
**Type:** METRIC_THRESHOLD
**Difficulty:** Medium
**Topics:** LFS, Read Optimization, Prefetching
**Language:** C

**Performance Metric:** Read latency reduction
**Measurement Method:** Cache hits on sequential reads
**Baseline:** 0% prefetch hit rate
**Target:** >75% prefetch hit rate on sequential workload

**Potential Optimization Methods:**
- Detect sequential access patterns
- Prefetch next N blocks on sequential read
- Adaptive prefetch window size
- Background prefetching

**Task:**
Implement read-ahead prefetching for sequential file access.

**Required Implementation:**
```c
#include <stdint.h>
#include <stdbool.h>

#define PREFETCH_SIZE 4
#define CACHE_SIZE 16

typedef struct {
    int32_t inode;
    int32_t block_num;
    bool valid;
} CacheEntry;

typedef struct {
    CacheEntry cache[CACHE_SIZE];
    int32_t last_inode;
    int32_t last_block;
    uint32_t sequential_count;
    uint32_t prefetch_hits;
    uint32_t total_reads;
} ReadAhead;

/* Initialize read ahead */
void ra_init(ReadAhead *ra);

/* Read a block. Returns true if in cache (hit) */
bool ra_read(ReadAhead *ra, int32_t inode, int32_t block_num);

/* Check if block is in cache */
bool ra_is_cached(ReadAhead *ra, int32_t inode, int32_t block_num);

/* Add block to cache (called after disk read) */
void ra_add_to_cache(ReadAhead *ra, int32_t inode, int32_t block_num);

/* Trigger prefetch if sequential pattern detected */
void ra_prefetch(ReadAhead *ra, int32_t inode, int32_t start_block);

/* Get prefetch hit rate */
double ra_get_hit_rate(ReadAhead *ra);
```

**Test Harness:**
```c
#include <stdio.h>
#include <stdint.h>
#include <stdbool.h>
#include <math.h>

#define PREFETCH_SIZE 4
#define CACHE_SIZE 16

typedef struct {
    int32_t inode;
    int32_t block_num;
    bool valid;
} CacheEntry;

typedef struct {
    CacheEntry cache[CACHE_SIZE];
    int32_t last_inode;
    int32_t last_block;
    uint32_t sequential_count;
    uint32_t prefetch_hits;
    uint32_t total_reads;
} ReadAhead;

/* Student's implementation */
__STUDENT_CODE__

int main() {
    int passed = 0;
    ReadAhead ra;

    /* Test 1: Sequential read triggers prefetch */
    ra_init(&ra);
    ra_read(&ra, 1, 0);
    ra_add_to_cache(&ra, 1, 0);
    ra_read(&ra, 1, 1);  /* Sequential */
    ra_add_to_cache(&ra, 1, 1);
    ra_prefetch(&ra, 1, 2);  /* Should prefetch 2,3,4,5 */
    ra_add_to_cache(&ra, 1, 2);
    ra_add_to_cache(&ra, 1, 3);
    ra_add_to_cache(&ra, 1, 4);
    ra_add_to_cache(&ra, 1, 5);
    if (ra_is_cached(&ra, 1, 3)) {
        printf("Test 1 (prefetch): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (prefetch): FAIL\\n");
    }

    /* Test 2: Prefetch hit detection */
    ra_init(&ra);
    ra_add_to_cache(&ra, 1, 0);
    ra_add_to_cache(&ra, 1, 1);
    ra_add_to_cache(&ra, 1, 2);
    bool hit = ra_read(&ra, 1, 0);
    if (hit) {
        printf("Test 2 (hit detection): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (hit detection): FAIL\\n");
    }

    /* Test 3: Miss on non-cached block */
    if (!ra_read(&ra, 1, 10)) {
        printf("Test 3 (miss): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (miss): FAIL\\n");
    }

    /* Test 4: Hit rate on sequential workload */
    ra_init(&ra);
    /* Simulate sequential read with prefetching */
    for (int i = 0; i < 20; i++) {
        if (!ra_read(&ra, 1, i)) {
            ra_add_to_cache(&ra, 1, i);
            ra_prefetch(&ra, 1, i + 1);
            for (int j = 1; j <= PREFETCH_SIZE && i + j < 24; j++) {
                ra_add_to_cache(&ra, 1, i + j);
            }
        }
    }
    double hr = ra_get_hit_rate(&ra);
    if (hr >= 0.6) {
        printf("Test 4 (hit rate %.2f): PASS\\n", hr);
        passed++;
    } else {
        printf("Test 4 (hit rate %.2f): FAIL\\n", hr);
    }

    printf("Score: %d/4\\n", passed);
    return passed >= 3 ? 0 : 1;
}
```

**Evaluation Script:**
```python
def evaluate(optimized_code: str) -> dict:
    result = compile_and_run_c(optimized_code, test_harness, "-O2 -lm")
    return {"score": result.passed / 4, "passed": result.passed, "total": 4}
```

**Scoring:**
- Each test: 25%
- Pass threshold: 3/4 tests (75%)
''',

    "question_06.txt": '''# Performance Optimization Question 6: Segment Selection for Hot/Cold Data
**Type:** METRIC_THRESHOLD
**Difficulty:** Hard
**Topics:** LFS, Data Placement, Hot/Cold Separation
**Language:** C

**Performance Metric:** Segment cleaning frequency
**Measurement Method:** Cleans per GB written
**Baseline:** High cleaning rate with mixed hot/cold
**Target:** 50% reduction in cleaning with separation

**Potential Optimization Methods:**
- Separate hot (frequently modified) and cold (stable) data
- Age-based data classification
- Different cleaning policies per segment type
- Adaptive segment allocation

**Task:**
Implement hot/cold data classification for segment allocation.

**Required Implementation:**
```c
#include <stdint.h>
#include <stdbool.h>

#define MAX_INODES 256

typedef struct {
    uint32_t update_count;
    uint32_t last_update;
    bool is_hot;
} InodeStats;

typedef struct {
    InodeStats stats[MAX_INODES];
    uint32_t current_time;
    uint32_t hot_threshold;    /* Updates to be considered hot */
    uint32_t cold_age;         /* Time without update to be cold */
} HotColdClassifier;

/* Initialize classifier */
void hc_init(HotColdClassifier *hc, uint32_t hot_thresh, uint32_t cold_age);

/* Record an update to inode */
void hc_record_update(HotColdClassifier *hc, int inode_num);

/* Advance time */
void hc_tick(HotColdClassifier *hc);

/* Check if inode is hot */
bool hc_is_hot(HotColdClassifier *hc, int inode_num);

/* Get segment type for new data */
int hc_get_segment_type(HotColdClassifier *hc, int inode_num);

/* Get count of hot inodes */
int hc_count_hot(HotColdClassifier *hc);
```

**Test Harness:**
```c
#include <stdio.h>
#include <stdint.h>
#include <stdbool.h>

#define MAX_INODES 256

typedef struct {
    uint32_t update_count;
    uint32_t last_update;
    bool is_hot;
} InodeStats;

typedef struct {
    InodeStats stats[MAX_INODES];
    uint32_t current_time;
    uint32_t hot_threshold;
    uint32_t cold_age;
} HotColdClassifier;

/* Student's implementation */
__STUDENT_CODE__

int main() {
    int passed = 0;
    HotColdClassifier hc;

    /* Test 1: New inode is cold */
    hc_init(&hc, 5, 10);
    if (!hc_is_hot(&hc, 0)) {
        printf("Test 1 (new is cold): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (new is cold): FAIL\\n");
    }

    /* Test 2: Frequent updates make inode hot */
    for (int i = 0; i < 6; i++) {
        hc_record_update(&hc, 1);
    }
    if (hc_is_hot(&hc, 1)) {
        printf("Test 2 (hot after updates): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (hot after updates): FAIL\\n");
    }

    /* Test 3: Aging makes inode cold */
    hc_init(&hc, 5, 10);
    for (int i = 0; i < 6; i++) {
        hc_record_update(&hc, 2);
    }
    for (int i = 0; i < 15; i++) {
        hc_tick(&hc);  /* Time passes */
    }
    if (!hc_is_hot(&hc, 2)) {
        printf("Test 3 (cold after aging): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (cold after aging): FAIL\\n");
    }

    /* Test 4: Segment type assignment */
    hc_init(&hc, 3, 10);
    for (int i = 0; i < 5; i++) hc_record_update(&hc, 10);
    int hot_seg = hc_get_segment_type(&hc, 10);
    int cold_seg = hc_get_segment_type(&hc, 11);
    if (hot_seg != cold_seg) {
        printf("Test 4 (different segments): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (different segments): FAIL\\n");
    }

    /* Test 5: Count hot inodes */
    hc_init(&hc, 3, 10);
    for (int i = 0; i < 5; i++) {
        for (int j = 0; j < 4; j++) hc_record_update(&hc, i);
    }
    if (hc_count_hot(&hc) == 5) {
        printf("Test 5 (count hot): PASS\\n");
        passed++;
    } else {
        printf("Test 5 (count hot): FAIL (got %d)\\n", hc_count_hot(&hc));
    }

    printf("Score: %d/5\\n", passed);
    return passed >= 4 ? 0 : 1;
}
```

**Evaluation Script:**
```python
def evaluate(optimized_code: str) -> dict:
    result = compile_and_run_c(optimized_code, test_harness, "-O2")
    return {"score": result.passed / 5, "passed": result.passed, "total": 5}
```

**Scoring:**
- Each test: 20%
- Pass threshold: 4/5 tests (80%)
''',

    "question_07.txt": '''# Performance Optimization Question 7: Batch Imap Updates
**Type:** METRIC_THRESHOLD
**Difficulty:** Medium
**Topics:** LFS, Inode Map, Batch Processing
**Language:** C

**Performance Metric:** Imap write frequency
**Measurement Method:** Imap flushes / file operations
**Baseline:** 1 imap write per file operation
**Target:** 1 imap write per segment flush

**Task:**
Implement batched imap updates to reduce write overhead.

**Required Implementation:**
```c
#include <stdint.h>
#include <stdbool.h>

#define BATCH_SIZE 32

typedef struct {
    int32_t inode_num;
    int32_t new_addr;
    bool pending;
} ImapUpdate;

typedef struct {
    ImapUpdate updates[BATCH_SIZE];
    int pending_count;
    int total_updates;
    int batch_flushes;
} BatchedImap;

/* Initialize batched imap */
void bimap_init(BatchedImap *bm);

/* Queue an imap update */
bool bimap_queue_update(BatchedImap *bm, int32_t inode, int32_t addr);

/* Flush all pending updates */
int bimap_flush(BatchedImap *bm, int32_t *imap, size_t imap_size);

/* Get batch efficiency (updates per flush) */
double bimap_get_efficiency(BatchedImap *bm);

/* Check if flush needed (batch full) */
bool bimap_needs_flush(BatchedImap *bm);
```

**Test Harness:**
```c
#include <stdio.h>
#include <stdint.h>
#include <stdbool.h>
#include <math.h>

#define BATCH_SIZE 32

typedef struct {
    int32_t inode_num;
    int32_t new_addr;
    bool pending;
} ImapUpdate;

typedef struct {
    ImapUpdate updates[BATCH_SIZE];
    int pending_count;
    int total_updates;
    int batch_flushes;
} BatchedImap;

static int32_t imap[256];

/* Student's implementation */
__STUDENT_CODE__

int main() {
    int passed = 0;
    BatchedImap bm;

    /* Test 1: Queue updates without flush */
    bimap_init(&bm);
    for (int i = 0; i < 10; i++) {
        bimap_queue_update(&bm, i, i * 100);
    }
    if (!bimap_needs_flush(&bm) && bm.pending_count == 10) {
        printf("Test 1 (queue): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (queue): FAIL\\n");
    }

    /* Test 2: Flush applies updates */
    memset(imap, -1, sizeof(imap));
    int applied = bimap_flush(&bm, imap, 256);
    if (applied == 10 && imap[0] == 0 && imap[5] == 500) {
        printf("Test 2 (flush): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (flush): FAIL\\n");
    }

    /* Test 3: Batch efficiency */
    bimap_init(&bm);
    for (int i = 0; i < 100; i++) {
        bimap_queue_update(&bm, i % 50, i * 10);
        if (bimap_needs_flush(&bm)) {
            bimap_flush(&bm, imap, 256);
        }
    }
    bimap_flush(&bm, imap, 256);
    double eff = bimap_get_efficiency(&bm);
    if (eff >= 10.0) {  /* At least 10 updates per flush */
        printf("Test 3 (efficiency %.1f): PASS\\n", eff);
        passed++;
    } else {
        printf("Test 3 (efficiency %.1f): FAIL\\n", eff);
    }

    /* Test 4: Coalesce updates to same inode */
    bimap_init(&bm);
    bimap_queue_update(&bm, 1, 100);
    bimap_queue_update(&bm, 1, 200);  /* Update same inode */
    bimap_queue_update(&bm, 1, 300);  /* Update again */
    memset(imap, -1, sizeof(imap));
    applied = bimap_flush(&bm, imap, 256);
    if (imap[1] == 300) {  /* Should have final value */
        printf("Test 4 (coalesce): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (coalesce): FAIL\\n");
    }

    printf("Score: %d/4\\n", passed);
    return passed >= 3 ? 0 : 1;
}
```

**Evaluation Script:**
```python
def evaluate(optimized_code: str) -> dict:
    result = compile_and_run_c(optimized_code, test_harness, "-O2 -lm")
    return {"score": result.passed / 4, "passed": result.passed, "total": 4}
```

**Scoring:**
- Each test: 25%
- Pass threshold: 3/4 tests (75%)
''',

    "question_08.txt": '''# Performance Optimization Question 8: Threaded Segment Cleaning
**Type:** METRIC_THRESHOLD
**Difficulty:** Hard
**Topics:** LFS, Background Cleaning, Concurrency
**Language:** C

**Performance Metric:** Cleaning latency impact
**Measurement Method:** Foreground write stalls during cleaning
**Baseline:** Synchronous cleaning blocks writes
**Target:** Minimal foreground impact with background cleaning

**Task:**
Implement segment state tracking for concurrent cleaning.

**Required Implementation:**
```c
#include <stdint.h>
#include <stdbool.h>

#define MAX_SEGMENTS 32

typedef enum {
    SEG_FREE,
    SEG_ACTIVE,
    SEG_SEALED,
    SEG_CLEANING,
    SEG_CLEAN_PENDING
} SegmentState;

typedef struct {
    SegmentState state[MAX_SEGMENTS];
    int active_segment;
    int cleaning_segment;
    int free_count;
    int sealed_count;
} SegmentManager;

/* Initialize segment manager */
void segmgr_init(SegmentManager *sm);

/* Get a free segment for writing */
int segmgr_get_free(SegmentManager *sm);

/* Seal current active segment */
void segmgr_seal_active(SegmentManager *sm);

/* Start cleaning a segment (mark as CLEANING) */
int segmgr_start_clean(SegmentManager *sm, int seg_id);

/* Complete cleaning (mark as FREE) */
void segmgr_complete_clean(SegmentManager *sm, int seg_id);

/* Get count of segments in each state */
int segmgr_count_state(SegmentManager *sm, SegmentState state);

/* Check if cleaning is in progress */
bool segmgr_is_cleaning(SegmentManager *sm);
```

**Test Harness:**
```c
#include <stdio.h>
#include <stdint.h>
#include <stdbool.h>

#define MAX_SEGMENTS 32

typedef enum {
    SEG_FREE,
    SEG_ACTIVE,
    SEG_SEALED,
    SEG_CLEANING,
    SEG_CLEAN_PENDING
} SegmentState;

typedef struct {
    SegmentState state[MAX_SEGMENTS];
    int active_segment;
    int cleaning_segment;
    int free_count;
    int sealed_count;
} SegmentManager;

/* Student's implementation */
__STUDENT_CODE__

int main() {
    int passed = 0;
    SegmentManager sm;

    /* Test 1: Initial state */
    segmgr_init(&sm);
    if (segmgr_count_state(&sm, SEG_FREE) == MAX_SEGMENTS) {
        printf("Test 1 (init): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (init): FAIL\\n");
    }

    /* Test 2: Get and seal segments */
    int seg = segmgr_get_free(&sm);
    if (seg >= 0 && sm.state[seg] == SEG_ACTIVE) {
        segmgr_seal_active(&sm);
        if (sm.state[seg] == SEG_SEALED) {
            printf("Test 2 (seal): PASS\\n");
            passed++;
        } else {
            printf("Test 2 (seal): FAIL\\n");
        }
    } else {
        printf("Test 2 (seal): FAIL\\n");
    }

    /* Test 3: Cleaning workflow */
    if (segmgr_start_clean(&sm, seg) == 0 &&
        sm.state[seg] == SEG_CLEANING) {
        segmgr_complete_clean(&sm, seg);
        if (sm.state[seg] == SEG_FREE) {
            printf("Test 3 (cleaning): PASS\\n");
            passed++;
        } else {
            printf("Test 3 (cleaning): FAIL\\n");
        }
    } else {
        printf("Test 3 (cleaning): FAIL\\n");
    }

    /* Test 4: Multiple segments */
    segmgr_init(&sm);
    for (int i = 0; i < 5; i++) {
        int s = segmgr_get_free(&sm);
        segmgr_seal_active(&sm);
    }
    if (segmgr_count_state(&sm, SEG_SEALED) == 5 &&
        segmgr_count_state(&sm, SEG_FREE) == MAX_SEGMENTS - 5) {
        printf("Test 4 (multiple): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (multiple): FAIL\\n");
    }

    /* Test 5: Cleaning flag */
    int to_clean = 0;
    for (int i = 0; i < MAX_SEGMENTS; i++) {
        if (sm.state[i] == SEG_SEALED) { to_clean = i; break; }
    }
    segmgr_start_clean(&sm, to_clean);
    if (segmgr_is_cleaning(&sm)) {
        segmgr_complete_clean(&sm, to_clean);
        if (!segmgr_is_cleaning(&sm)) {
            printf("Test 5 (cleaning flag): PASS\\n");
            passed++;
        } else {
            printf("Test 5 (cleaning flag): FAIL\\n");
        }
    } else {
        printf("Test 5 (cleaning flag): FAIL\\n");
    }

    printf("Score: %d/5\\n", passed);
    return passed >= 4 ? 0 : 1;
}
```

**Evaluation Script:**
```python
def evaluate(optimized_code: str) -> dict:
    result = compile_and_run_c(optimized_code, test_harness, "-O2")
    return {"score": result.passed / 5, "passed": result.passed, "total": 5}
```

**Scoring:**
- Each test: 20%
- Pass threshold: 4/5 tests (80%)
''',

    "question_09.txt": '''# Performance Optimization Question 9: Adaptive Flush Threshold
**Type:** METRIC_THRESHOLD
**Difficulty:** Medium
**Topics:** LFS, Write Buffering, Adaptive Algorithms
**Language:** C

**Performance Metric:** Write latency variance
**Measurement Method:** Tail latency (99th percentile)
**Baseline:** High variance with fixed threshold
**Target:** Consistent latency with adaptive threshold

**Task:**
Implement adaptive segment flush threshold based on write rate.

**Required Implementation:**
```c
#include <stdint.h>
#include <stdbool.h>

typedef struct {
    double threshold;        /* Current flush threshold (0.0 to 1.0) */
    double min_threshold;
    double max_threshold;
    uint32_t write_rate;     /* Writes per interval */
    uint32_t writes_this_interval;
    uint32_t interval_count;
} AdaptiveFlush;

/* Initialize with default threshold */
void afl_init(AdaptiveFlush *af, double min_thresh, double max_thresh, double initial);

/* Record a write */
void afl_record_write(AdaptiveFlush *af);

/* End of interval - adapt threshold */
void afl_end_interval(AdaptiveFlush *af);

/* Check if flush needed at current buffer level */
bool afl_should_flush(AdaptiveFlush *af, double buffer_level);

/* Get current threshold */
double afl_get_threshold(AdaptiveFlush *af);

/* Get average write rate */
double afl_get_avg_rate(AdaptiveFlush *af);
```

**Test Harness:**
```c
#include <stdio.h>
#include <stdint.h>
#include <stdbool.h>
#include <math.h>

typedef struct {
    double threshold;
    double min_threshold;
    double max_threshold;
    uint32_t write_rate;
    uint32_t writes_this_interval;
    uint32_t interval_count;
} AdaptiveFlush;

/* Student's implementation */
__STUDENT_CODE__

int main() {
    int passed = 0;
    AdaptiveFlush af;

    /* Test 1: Initial threshold */
    afl_init(&af, 0.5, 0.95, 0.8);
    if (fabs(afl_get_threshold(&af) - 0.8) < 0.01) {
        printf("Test 1 (initial): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (initial): FAIL\\n");
    }

    /* Test 2: Flush decision */
    if (afl_should_flush(&af, 0.85) && !afl_should_flush(&af, 0.75)) {
        printf("Test 2 (flush decision): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (flush decision): FAIL\\n");
    }

    /* Test 3: High write rate lowers threshold */
    afl_init(&af, 0.5, 0.95, 0.8);
    for (int i = 0; i < 100; i++) afl_record_write(&af);
    afl_end_interval(&af);
    for (int i = 0; i < 100; i++) afl_record_write(&af);
    afl_end_interval(&af);
    double thresh_high = afl_get_threshold(&af);

    afl_init(&af, 0.5, 0.95, 0.8);
    for (int i = 0; i < 10; i++) afl_record_write(&af);
    afl_end_interval(&af);
    for (int i = 0; i < 10; i++) afl_record_write(&af);
    afl_end_interval(&af);
    double thresh_low = afl_get_threshold(&af);

    if (thresh_high < thresh_low) {
        printf("Test 3 (adaptive): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (adaptive): FAIL (high=%.2f, low=%.2f)\\n", thresh_high, thresh_low);
    }

    /* Test 4: Threshold stays in bounds */
    afl_init(&af, 0.5, 0.95, 0.8);
    for (int iter = 0; iter < 10; iter++) {
        for (int i = 0; i < 1000; i++) afl_record_write(&af);
        afl_end_interval(&af);
    }
    double t = afl_get_threshold(&af);
    if (t >= 0.5 && t <= 0.95) {
        printf("Test 4 (bounds): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (bounds): FAIL\\n");
    }

    printf("Score: %d/4\\n", passed);
    return passed >= 3 ? 0 : 1;
}
```

**Evaluation Script:**
```python
def evaluate(optimized_code: str) -> dict:
    result = compile_and_run_c(optimized_code, test_harness, "-O2 -lm")
    return {"score": result.passed / 4, "passed": result.passed, "total": 4}
```

**Scoring:**
- Each test: 25%
- Pass threshold: 3/4 tests (75%)
''',

    "question_10.txt": '''# Performance Optimization Question 10: Segment Usage Tracking
**Type:** METRIC_THRESHOLD
**Difficulty:** Easy
**Topics:** LFS, Segment Statistics, Monitoring
**Language:** C

**Performance Metric:** Statistics accuracy
**Measurement Method:** Compare tracked vs actual values
**Baseline:** No tracking
**Target:** Accurate real-time statistics

**Task:**
Implement efficient segment usage statistics tracking.

**Required Implementation:**
```c
#include <stdint.h>
#include <stdbool.h>

#define MAX_SEGMENTS 64

typedef struct {
    uint32_t live_blocks[MAX_SEGMENTS];
    uint32_t total_blocks[MAX_SEGMENTS];
    uint32_t total_live;
    uint32_t total_capacity;
    int num_segments;
    int blocks_per_segment;
} UsageTracker;

/* Initialize tracker */
void usage_init(UsageTracker *ut, int num_segments, int blocks_per_seg);

/* Record block write to segment */
void usage_write_block(UsageTracker *ut, int segment);

/* Record block invalidation in segment */
void usage_invalidate_block(UsageTracker *ut, int segment);

/* Get segment utilization */
double usage_get_utilization(UsageTracker *ut, int segment);

/* Get overall utilization */
double usage_get_total_utilization(UsageTracker *ut);

/* Get live block count for segment */
int usage_get_live_blocks(UsageTracker *ut, int segment);
```

**Test Harness:**
```c
#include <stdio.h>
#include <stdint.h>
#include <stdbool.h>
#include <math.h>

#define MAX_SEGMENTS 64

typedef struct {
    uint32_t live_blocks[MAX_SEGMENTS];
    uint32_t total_blocks[MAX_SEGMENTS];
    uint32_t total_live;
    uint32_t total_capacity;
    int num_segments;
    int blocks_per_segment;
} UsageTracker;

/* Student's implementation */
__STUDENT_CODE__

int main() {
    int passed = 0;
    UsageTracker ut;

    /* Test 1: Initial state */
    usage_init(&ut, 10, 100);
    if (usage_get_total_utilization(&ut) == 0.0) {
        printf("Test 1 (init): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (init): FAIL\\n");
    }

    /* Test 2: Write tracking */
    for (int i = 0; i < 50; i++) {
        usage_write_block(&ut, 0);
    }
    if (usage_get_live_blocks(&ut, 0) == 50) {
        printf("Test 2 (write): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (write): FAIL\\n");
    }

    /* Test 3: Utilization calculation */
    double util = usage_get_utilization(&ut, 0);
    if (fabs(util - 0.5) < 0.01) {
        printf("Test 3 (utilization): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (utilization): FAIL\\n");
    }

    /* Test 4: Invalidation */
    for (int i = 0; i < 20; i++) {
        usage_invalidate_block(&ut, 0);
    }
    if (usage_get_live_blocks(&ut, 0) == 30) {
        printf("Test 4 (invalidate): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (invalidate): FAIL\\n");
    }

    /* Test 5: Total utilization */
    usage_init(&ut, 4, 100);
    for (int s = 0; s < 4; s++) {
        for (int i = 0; i < 25; i++) {
            usage_write_block(&ut, s);
        }
    }
    double total = usage_get_total_utilization(&ut);
    if (fabs(total - 0.25) < 0.01) {
        printf("Test 5 (total): PASS\\n");
        passed++;
    } else {
        printf("Test 5 (total): FAIL (got %.2f)\\n", total);
    }

    printf("Score: %d/5\\n", passed);
    return passed >= 4 ? 0 : 1;
}
```

**Evaluation Script:**
```python
def evaluate(optimized_code: str) -> dict:
    result = compile_and_run_c(optimized_code, test_harness, "-O2 -lm")
    return {"score": result.passed / 5, "passed": result.passed, "total": 5}
```

**Scoring:**
- Each test: 20%
- Pass threshold: 4/5 tests (80%)
''',

    "question_11.txt": '''# Performance Optimization Question 11: Block Pointer Compression
**Type:** METRIC_THRESHOLD
**Difficulty:** Medium
**Topics:** LFS, Inode Structure, Space Efficiency
**Language:** C

**Performance Metric:** Inode size reduction
**Measurement Method:** Bytes per inode
**Baseline:** 64 bytes with full pointers
**Target:** <40 bytes with compression

**Task:**
Implement block pointer compression for inodes.

**Required Implementation:**
```c
#include <stdint.h>
#include <stdbool.h>

#define MAX_POINTERS 12

typedef struct {
    uint32_t size;
    uint16_t num_blocks;
    uint16_t base_segment;  /* Compressed: segment base */
    uint8_t offsets[MAX_POINTERS];  /* Offset within segment */
} CompressedInode;

/* Initialize compressed inode */
void cinode_init(CompressedInode *ci);

/* Set file size */
void cinode_set_size(CompressedInode *ci, uint32_t size);

/* Add block pointer (returns false if can't compress) */
bool cinode_add_block(CompressedInode *ci, uint32_t disk_addr, int blocks_per_segment);

/* Get block address by index */
uint32_t cinode_get_block(CompressedInode *ci, int index, int blocks_per_segment);

/* Get compressed size in bytes */
int cinode_get_size(CompressedInode *ci);

/* Check if blocks are contiguous enough for compression */
bool cinode_can_compress(uint32_t *addrs, int count, int blocks_per_segment);
```

**Test Harness:**
```c
#include <stdio.h>
#include <stdint.h>
#include <stdbool.h>

#define MAX_POINTERS 12
#define BLOCKS_PER_SEG 256

typedef struct {
    uint32_t size;
    uint16_t num_blocks;
    uint16_t base_segment;
    uint8_t offsets[MAX_POINTERS];
} CompressedInode;

/* Student's implementation */
__STUDENT_CODE__

int main() {
    int passed = 0;
    CompressedInode ci;

    /* Test 1: Sequential blocks compress well */
    cinode_init(&ci);
    cinode_set_size(&ci, 4096);
    for (int i = 0; i < 4; i++) {
        cinode_add_block(&ci, 100 + i, BLOCKS_PER_SEG);
    }
    bool good = true;
    for (int i = 0; i < 4; i++) {
        if (cinode_get_block(&ci, i, BLOCKS_PER_SEG) != 100 + i) {
            good = false;
            break;
        }
    }
    if (good) {
        printf("Test 1 (sequential): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (sequential): FAIL\\n");
    }

    /* Test 2: Same segment blocks compress */
    cinode_init(&ci);
    uint32_t addrs[] = {256, 258, 260, 270};
    if (cinode_can_compress(addrs, 4, BLOCKS_PER_SEG)) {
        printf("Test 2 (same segment): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (same segment): FAIL\\n");
    }

    /* Test 3: Different segments don't compress */
    uint32_t addrs2[] = {100, 500, 1000};  /* Different segments */
    if (!cinode_can_compress(addrs2, 3, BLOCKS_PER_SEG)) {
        printf("Test 3 (diff segment): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (diff segment): FAIL\\n");
    }

    /* Test 4: Size is reduced */
    cinode_init(&ci);
    for (int i = 0; i < 8; i++) {
        cinode_add_block(&ci, 256 + i, BLOCKS_PER_SEG);
    }
    int size = cinode_get_size(&ci);
    if (size < 32) {  /* Should be much less than 8*4=32 bytes for pointers */
        printf("Test 4 (size %d): PASS\\n", size);
        passed++;
    } else {
        printf("Test 4 (size %d): FAIL\\n", size);
    }

    printf("Score: %d/4\\n", passed);
    return passed >= 3 ? 0 : 1;
}
```

**Evaluation Script:**
```python
def evaluate(optimized_code: str) -> dict:
    result = compile_and_run_c(optimized_code, test_harness, "-O2")
    return {"score": result.passed / 4, "passed": result.passed, "total": 4}
```

**Scoring:**
- Each test: 25%
- Pass threshold: 3/4 tests (75%)
''',

    "question_12.txt": '''# Performance Optimization Question 12: Free Space Tracking
**Type:** METRIC_THRESHOLD
**Difficulty:** Easy
**Topics:** LFS, Free Space, Allocation
**Language:** C

**Performance Metric:** Allocation latency
**Measurement Method:** Time to find free segment
**Baseline:** O(n) linear scan
**Target:** O(1) with free list

**Task:**
Implement O(1) free segment allocation.

**Required Implementation:**
```c
#include <stdint.h>
#include <stdbool.h>

#define MAX_SEGMENTS 64

typedef struct {
    int free_list[MAX_SEGMENTS];  /* Stack of free segment IDs */
    int free_top;                  /* Top of stack index */
    bool is_free[MAX_SEGMENTS];    /* Quick lookup */
    int total_segments;
} FreeTracker;

/* Initialize free tracker */
void free_init(FreeTracker *ft, int num_segments);

/* Allocate a free segment. Returns segment ID or -1 if none */
int free_alloc(FreeTracker *ft);

/* Return segment to free list */
void free_release(FreeTracker *ft, int segment);

/* Check if segment is free */
bool free_is_free(FreeTracker *ft, int segment);

/* Get count of free segments */
int free_count(FreeTracker *ft);

/* Check if any free segments available */
bool free_has_free(FreeTracker *ft);
```

**Test Harness:**
```c
#include <stdio.h>
#include <stdint.h>
#include <stdbool.h>

#define MAX_SEGMENTS 64

typedef struct {
    int free_list[MAX_SEGMENTS];
    int free_top;
    bool is_free[MAX_SEGMENTS];
    int total_segments;
} FreeTracker;

/* Student's implementation */
__STUDENT_CODE__

int main() {
    int passed = 0;
    FreeTracker ft;

    /* Test 1: Initial state all free */
    free_init(&ft, 10);
    if (free_count(&ft) == 10 && free_has_free(&ft)) {
        printf("Test 1 (init): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (init): FAIL\\n");
    }

    /* Test 2: Allocation reduces count */
    int s1 = free_alloc(&ft);
    int s2 = free_alloc(&ft);
    if (s1 >= 0 && s2 >= 0 && s1 != s2 && free_count(&ft) == 8) {
        printf("Test 2 (alloc): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (alloc): FAIL\\n");
    }

    /* Test 3: Release returns to free */
    free_release(&ft, s1);
    if (free_count(&ft) == 9 && free_is_free(&ft, s1)) {
        printf("Test 3 (release): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (release): FAIL\\n");
    }

    /* Test 4: Exhaust all segments */
    free_init(&ft, 5);
    for (int i = 0; i < 5; i++) free_alloc(&ft);
    if (free_alloc(&ft) == -1 && !free_has_free(&ft)) {
        printf("Test 4 (exhaust): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (exhaust): FAIL\\n");
    }

    /* Test 5: Reallocate released segment */
    free_release(&ft, 2);
    int s = free_alloc(&ft);
    if (s == 2) {
        printf("Test 5 (realloc): PASS\\n");
        passed++;
    } else {
        printf("Test 5 (realloc): FAIL\\n");
    }

    printf("Score: %d/5\\n", passed);
    return passed >= 4 ? 0 : 1;
}
```

**Evaluation Script:**
```python
def evaluate(optimized_code: str) -> dict:
    result = compile_and_run_c(optimized_code, test_harness, "-O2")
    return {"score": result.passed / 5, "passed": result.passed, "total": 5}
```

**Scoring:**
- Each test: 20%
- Pass threshold: 4/5 tests (80%)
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
    perf_dir = os.path.join(BASE_DIR, "performance_optimizations")
    write_files(perf_dir, PERF_QUESTIONS)
    print(f"\nCompleted writing {len(PERF_QUESTIONS)} performance_optimizations questions")
