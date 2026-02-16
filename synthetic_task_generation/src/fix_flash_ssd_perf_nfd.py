#!/usr/bin/env python3
"""
Script to fix performance_optimizations and new_feature_development questions.
"""

import os

BASE_DIR = "/home/daixuan2/Storage-System-Design-Benchmark/synthetic_task_generation/generated_questions/claude-code-round0/flash_ssd"

# ============= PERFORMANCE OPTIMIZATIONS =============

PERF_OPT = {}

PERF_OPT["question_01.txt"] = r'''# Flash SSD Performance Optimization - Question 01
**Type:** METRIC_THRESHOLD
**Difficulty:** Hard
**Topics:** Flash SSD, Garbage Collection, WAF Optimization
**Language:** C

**Performance Metric:** Write Amplification Factor (WAF)
**Measurement Method:** Total flash writes / Host writes
**Baseline:** WAF = 3.0 with basic greedy GC
**Target:** WAF <= 2.0 with optimized victim selection

**Potential Optimization Methods:**
- Cost-benefit victim selection considering age and validity
- Hot/cold data separation
- Adaptive GC triggering based on write patterns
- Deferred GC for hot data blocks

**Task:**
Implement an optimized garbage collector that minimizes write amplification:

```c
#include <stdint.h>
#include <stdbool.h>
#include <stdlib.h>

typedef struct {
    int *valid_counts;
    uint64_t *last_access_time;
    int num_blocks;
    int pages_per_block;
    uint64_t host_writes;
    uint64_t flash_writes;
} OptimizedGC;

void gc_init(OptimizedGC *gc, int num_blocks, int pages_per_block);
void gc_record_access(OptimizedGC *gc, int block, uint64_t timestamp);
void gc_update_valid_count(OptimizedGC *gc, int block, int delta);
int gc_select_victim_costbenefit(OptimizedGC *gc, uint64_t current_time);
int gc_collect_block(OptimizedGC *gc, int block);
double gc_get_waf(OptimizedGC *gc);
void gc_destroy(OptimizedGC *gc);
```

**Test Harness:**
```c
#include <stdio.h>
#include <stdint.h>
#include <stdbool.h>
#include <stdlib.h>
#include <math.h>

typedef struct {
    int *valid_counts;
    uint64_t *last_access_time;
    int num_blocks;
    int pages_per_block;
    uint64_t host_writes;
    uint64_t flash_writes;
} OptimizedGC;

__STUDENT_CODE__

int main() {
    OptimizedGC gc;
    int passed = 0;
    gc_init(&gc, 16, 64);

    for (int i = 0; i < 8; i++) {
        gc_update_valid_count(&gc, i, 32);
        gc_record_access(&gc, i, (uint64_t)(100 - i * 10));
    }

    gc.valid_counts[0] = 10;
    gc.valid_counts[7] = 60;

    int victim = gc_select_victim_costbenefit(&gc, 100);
    if (victim == 0) {
        printf("Test 1 (cost-benefit selection): PASS\n"); passed++;
    } else {
        printf("Test 1 (cost-benefit selection): FAIL (got %d)\n", victim);
    }

    gc.host_writes = 1000;
    gc.flash_writes = 1800;
    double waf = gc_get_waf(&gc);
    if (fabs(waf - 1.8) < 0.01) {
        printf("Test 2 (WAF calculation): PASS\n"); passed++;
    } else {
        printf("Test 2 (WAF calculation): FAIL (got %.2f)\n", waf);
    }

    gc_destroy(&gc);
    printf("Score: %d/2\n", passed);
    return 0;
}
```

**Scoring:**
- Each test: 50%
- Total: 2 tests
'''

PERF_OPT["question_02.txt"] = r'''# Flash SSD Performance Optimization - Question 02
**Type:** METRIC_THRESHOLD
**Difficulty:** Medium
**Topics:** Flash SSD, Read Performance, Caching
**Language:** C

**Performance Metric:** Read hit rate
**Baseline:** 20% with no read cache
**Target:** >60% with page caching

**Potential Optimization Methods:**
- LRU cache for hot pages
- Frequency-based eviction (LFU)
- Read-ahead prefetching
- Adaptive cache sizing

**Task:**
Implement a read cache for SSD that improves hit rate:

```c
#include <stdint.h>
#include <stdbool.h>
#include <stdlib.h>
#include <string.h>

typedef struct {
    int *cached_pages;
    int *access_count;
    int cache_size;
    int num_cached;
    int hits;
    int misses;
} ReadCache;

void cache_init(ReadCache *cache, int size);
bool cache_lookup(ReadCache *cache, int page_num);
void cache_insert(ReadCache *cache, int page_num);
void cache_evict_lfu(ReadCache *cache);
double cache_get_hit_rate(ReadCache *cache);
void cache_destroy(ReadCache *cache);
```

**Test Harness:**
```c
#include <stdio.h>
#include <stdint.h>
#include <stdbool.h>
#include <stdlib.h>
#include <math.h>

typedef struct {
    int *cached_pages;
    int *access_count;
    int cache_size;
    int num_cached;
    int hits;
    int misses;
} ReadCache;

__STUDENT_CODE__

int main() {
    ReadCache cache;
    int passed = 0;
    cache_init(&cache, 10);

    cache_insert(&cache, 1);
    cache_insert(&cache, 2);
    cache_insert(&cache, 3);

    if (cache_lookup(&cache, 1) == true) {
        printf("Test 1 (lookup hit): PASS\n"); passed++;
    } else {
        printf("Test 1 (lookup hit): FAIL\n");
    }

    if (cache_lookup(&cache, 99) == false) {
        printf("Test 2 (lookup miss): PASS\n"); passed++;
    } else {
        printf("Test 2 (lookup miss): FAIL\n");
    }

    for (int i = 0; i < 50; i++) cache_lookup(&cache, 1);
    for (int i = 0; i < 10; i++) cache_lookup(&cache, 2);

    for (int i = 4; i < 14; i++) cache_insert(&cache, i);

    if (cache_lookup(&cache, 1) == true) {
        printf("Test 3 (LFU keeps hot page): PASS\n"); passed++;
    } else {
        printf("Test 3 (LFU keeps hot page): FAIL\n");
    }

    double hit_rate = cache_get_hit_rate(&cache);
    if (hit_rate > 0.3) {
        printf("Test 4 (hit rate > 30%%): PASS (%.2f)\n", hit_rate); passed++;
    } else {
        printf("Test 4 (hit rate > 30%%): FAIL (%.2f)\n", hit_rate);
    }

    cache_destroy(&cache);
    printf("Score: %d/4\n", passed);
    return 0;
}
```

**Scoring:**
- Each test: 25%
- Total: 4 tests
'''

PERF_OPT["question_03.txt"] = r'''# Flash SSD Performance Optimization - Question 03
**Type:** METRIC_THRESHOLD
**Difficulty:** Hard
**Topics:** Flash SSD, Write Batching, Sequential Performance
**Language:** C

**Performance Metric:** Throughput (IOPS)
**Baseline:** 10K IOPS with single page writes
**Target:** >40K IOPS with write coalescing

**Task:**
Implement a write buffer that coalesces small writes:

```c
#include <stdint.h>
#include <stdbool.h>
#include <stdlib.h>
#include <string.h>

#define MAX_BUFFER_ENTRIES 64

typedef struct {
    int lba;
    char data[64];
} BufferEntry;

typedef struct {
    BufferEntry entries[MAX_BUFFER_ENTRIES];
    int count;
    int flushes;
    int coalesced_writes;
    int total_writes;
} WriteBuffer;

void buffer_init(WriteBuffer *buf);
bool buffer_add(WriteBuffer *buf, int lba, const char *data);
int buffer_find(WriteBuffer *buf, int lba);
int buffer_flush(WriteBuffer *buf);
double buffer_get_coalesce_ratio(WriteBuffer *buf);
```

**Test Harness:**
```c
#include <stdio.h>
#include <stdint.h>
#include <stdbool.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>

#define MAX_BUFFER_ENTRIES 64

typedef struct {
    int lba;
    char data[64];
} BufferEntry;

typedef struct {
    BufferEntry entries[MAX_BUFFER_ENTRIES];
    int count;
    int flushes;
    int coalesced_writes;
    int total_writes;
} WriteBuffer;

__STUDENT_CODE__

int main() {
    WriteBuffer buf;
    int passed = 0;
    buffer_init(&buf);

    buffer_add(&buf, 0, "A");
    buffer_add(&buf, 1, "B");
    buffer_add(&buf, 0, "A2");

    if (buf.count == 2) {
        printf("Test 1 (coalesce same LBA): PASS\n"); passed++;
    } else {
        printf("Test 1 (coalesce same LBA): FAIL (count=%d)\n", buf.count);
    }

    int idx = buffer_find(&buf, 0);
    if (idx >= 0 && strcmp(buf.entries[idx].data, "A2") == 0) {
        printf("Test 2 (updated data): PASS\n"); passed++;
    } else {
        printf("Test 2 (updated data): FAIL\n");
    }

    int flushed = buffer_flush(&buf);
    if (flushed == 2) {
        printf("Test 3 (flush count): PASS\n"); passed++;
    } else {
        printf("Test 3 (flush count): FAIL\n");
    }

    buffer_init(&buf);
    for (int i = 0; i < 100; i++) {
        buffer_add(&buf, i % 20, "data");
        if (buf.count >= MAX_BUFFER_ENTRIES) buffer_flush(&buf);
    }
    buffer_flush(&buf);

    double ratio = buffer_get_coalesce_ratio(&buf);
    if (ratio > 1.5) {
        printf("Test 4 (coalesce ratio > 1.5): PASS (%.2f)\n", ratio); passed++;
    } else {
        printf("Test 4 (coalesce ratio > 1.5): FAIL (%.2f)\n", ratio);
    }

    printf("Score: %d/4\n", passed);
    return 0;
}
```

**Scoring:**
- Each test: 25%
- Total: 4 tests
'''

PERF_OPT["question_04.txt"] = r'''# Flash SSD Performance Optimization - Question 04
**Type:** METRIC_THRESHOLD
**Difficulty:** Hard
**Topics:** Flash SSD, Parallelism, Channel Striping
**Language:** C

**Performance Metric:** Channel utilization
**Baseline:** 25% utilization (1 of 4 channels busy)
**Target:** >80% utilization with proper striping

**Task:**
Implement multi-channel I/O striping:

```c
#include <stdint.h>
#include <stdbool.h>
#include <stdlib.h>

typedef struct {
    int num_channels;
    int pages_per_channel;
    int *channel_io_count;
    int total_ios;
} ChannelManager;

void channel_init(ChannelManager *cm, int num_channels, int pages_per_channel);
int channel_get_for_page(ChannelManager *cm, int page_num);
void channel_record_io(ChannelManager *cm, int channel);
double channel_get_utilization(ChannelManager *cm);
int channel_find_least_busy(ChannelManager *cm);
void channel_destroy(ChannelManager *cm);
```

**Test Harness:**
```c
#include <stdio.h>
#include <stdint.h>
#include <stdbool.h>
#include <stdlib.h>
#include <math.h>

typedef struct {
    int num_channels;
    int pages_per_channel;
    int *channel_io_count;
    int total_ios;
} ChannelManager;

__STUDENT_CODE__

int main() {
    ChannelManager cm;
    int passed = 0;
    channel_init(&cm, 4, 1000);

    for (int i = 0; i < 100; i++) {
        int ch = channel_get_for_page(&cm, i);
        channel_record_io(&cm, ch);
    }

    double util = channel_get_utilization(&cm);
    if (util > 0.8) {
        printf("Test 1 (utilization > 80%%): PASS (%.2f)\n", util); passed++;
    } else {
        printf("Test 1 (utilization > 80%%): FAIL (%.2f)\n", util);
    }

    int max_diff = 0;
    for (int i = 0; i < 4; i++) {
        for (int j = i+1; j < 4; j++) {
            int diff = abs(cm.channel_io_count[i] - cm.channel_io_count[j]);
            if (diff > max_diff) max_diff = diff;
        }
    }

    if (max_diff <= 5) {
        printf("Test 2 (balanced distribution): PASS\n"); passed++;
    } else {
        printf("Test 2 (balanced distribution): FAIL (max_diff=%d)\n", max_diff);
    }

    int least = channel_find_least_busy(&cm);
    if (least >= 0 && least < 4) {
        printf("Test 3 (find least busy): PASS\n"); passed++;
    } else {
        printf("Test 3 (find least busy): FAIL\n");
    }

    channel_destroy(&cm);
    printf("Score: %d/3\n", passed);
    return 0;
}
```

**Scoring:**
- Each test: 33%
- Total: 3 tests
'''

PERF_OPT["question_05.txt"] = r'''# Flash SSD Performance Optimization - Question 05
**Type:** METRIC_THRESHOLD
**Difficulty:** Medium
**Topics:** Flash SSD, TRIM Optimization
**Language:** C

**Performance Metric:** TRIM latency
**Baseline:** 100ms per TRIM command
**Target:** <10ms with batched TRIM

**Task:**
Implement batched TRIM processing:

```c
#include <stdint.h>
#include <stdbool.h>
#include <stdlib.h>

typedef struct {
    int *pending_trims;
    int pending_count;
    int batch_size;
    int batches_processed;
    int total_trims;
} TRIMBatcher;

void trim_init(TRIMBatcher *tb, int batch_size);
void trim_add(TRIMBatcher *tb, int lba);
int trim_process_batch(TRIMBatcher *tb);
int trim_flush(TRIMBatcher *tb);
double trim_get_efficiency(TRIMBatcher *tb);
void trim_destroy(TRIMBatcher *tb);
```

**Test Harness:**
```c
#include <stdio.h>
#include <stdint.h>
#include <stdbool.h>
#include <stdlib.h>
#include <math.h>

typedef struct {
    int *pending_trims;
    int pending_count;
    int batch_size;
    int batches_processed;
    int total_trims;
} TRIMBatcher;

__STUDENT_CODE__

int main() {
    TRIMBatcher tb;
    int passed = 0;
    trim_init(&tb, 32);

    for (int i = 0; i < 50; i++) {
        trim_add(&tb, i);
    }

    if (tb.pending_count == 18 && tb.batches_processed == 1) {
        printf("Test 1 (auto batch at 32): PASS\n"); passed++;
    } else {
        printf("Test 1 (auto batch at 32): FAIL (pending=%d, batches=%d)\n",
               tb.pending_count, tb.batches_processed);
    }

    int flushed = trim_flush(&tb);
    if (flushed == 18) {
        printf("Test 2 (flush remaining): PASS\n"); passed++;
    } else {
        printf("Test 2 (flush remaining): FAIL (flushed=%d)\n", flushed);
    }

    double eff = trim_get_efficiency(&tb);
    if (eff > 0.8) {
        printf("Test 3 (efficiency > 80%%): PASS (%.2f)\n", eff); passed++;
    } else {
        printf("Test 3 (efficiency > 80%%): FAIL (%.2f)\n", eff);
    }

    trim_destroy(&tb);
    printf("Score: %d/3\n", passed);
    return 0;
}
```

**Scoring:**
- Each test: 33%
- Total: 3 tests
'''

PERF_OPT["question_06.txt"] = r'''# Flash SSD Performance Optimization - Question 06
**Type:** METRIC_THRESHOLD
**Difficulty:** Hard
**Topics:** Flash SSD, Background GC
**Language:** C

**Performance Metric:** P99 latency impact
**Baseline:** 5x latency increase with foreground GC
**Target:** <1.2x with background GC

**Task:**
Implement background garbage collection:

```c
#include <stdint.h>
#include <stdbool.h>
#include <stdlib.h>

typedef struct {
    int num_blocks;
    int pages_per_block;
    double free_threshold;
    double io_load;
    double gc_intensity;
    int gc_pages_moved;
    int foreground_ios;
    double latency_sum;
    int latency_samples;
} BackgroundGC;

void bgc_init(BackgroundGC *gc, int num_blocks, int pages_per_block, double threshold);
void bgc_set_io_load(BackgroundGC *gc, double load);
bool bgc_should_run(BackgroundGC *gc, double current_free_ratio);
double bgc_get_intensity(BackgroundGC *gc);
int bgc_run_step(BackgroundGC *gc);
double bgc_get_latency_impact(BackgroundGC *gc);
void bgc_destroy(BackgroundGC *gc);
```

**Test Harness:**
```c
#include <stdio.h>
#include <stdint.h>
#include <stdbool.h>
#include <stdlib.h>
#include <math.h>

typedef struct {
    int num_blocks;
    int pages_per_block;
    double free_threshold;
    double io_load;
    double gc_intensity;
    int gc_pages_moved;
    int foreground_ios;
    double latency_sum;
    int latency_samples;
} BackgroundGC;

__STUDENT_CODE__

int main() {
    BackgroundGC gc;
    int passed = 0;
    bgc_init(&gc, 1024, 256, 0.1);

    bgc_set_io_load(&gc, 0.1);
    if (bgc_should_run(&gc, 0.05)) {
        printf("Test 1 (GC when low free): PASS\n"); passed++;
    } else {
        printf("Test 1 (GC when low free): FAIL\n");
    }

    if (!bgc_should_run(&gc, 0.5)) {
        printf("Test 2 (no GC when high free): PASS\n"); passed++;
    } else {
        printf("Test 2 (no GC when high free): FAIL\n");
    }

    bgc_set_io_load(&gc, 0.9);
    double intensity_high = bgc_get_intensity(&gc);
    bgc_set_io_load(&gc, 0.1);
    double intensity_low = bgc_get_intensity(&gc);

    if (intensity_low > intensity_high) {
        printf("Test 3 (more aggressive when idle): PASS\n"); passed++;
    } else {
        printf("Test 3 (more aggressive when idle): FAIL\n");
    }

    bgc_destroy(&gc);
    printf("Score: %d/3\n", passed);
    return 0;
}
```

**Scoring:**
- Each test: 33%
- Total: 3 tests
'''

PERF_OPT["question_07.txt"] = r'''# Flash SSD Performance Optimization - Question 07
**Type:** METRIC_THRESHOLD
**Difficulty:** Medium
**Topics:** Flash SSD, Read Cache
**Language:** C

**Performance Metric:** Cache hit rate
**Baseline:** 20% with simple LRU
**Target:** >50% with frequency-aware caching

**Task:**
Implement a frequency-aware read cache:

```c
#include <stdint.h>
#include <stdbool.h>
#include <stdlib.h>
#include <string.h>

typedef struct {
    int *pages;
    int *frequency;
    char **data;
    int size;
    int count;
    int hits;
    int total;
} FreqCache;

void fcache_init(FreqCache *cache, int size);
bool fcache_read(FreqCache *cache, int page, char *out_data);
void fcache_insert(FreqCache *cache, int page, const char *data);
void fcache_invalidate(FreqCache *cache, int page);
double fcache_get_hit_rate(FreqCache *cache);
void fcache_destroy(FreqCache *cache);
```

**Test Harness:**
```c
#include <stdio.h>
#include <stdint.h>
#include <stdbool.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>

typedef struct {
    int *pages;
    int *frequency;
    char **data;
    int size;
    int count;
    int hits;
    int total;
} FreqCache;

__STUDENT_CODE__

int main() {
    FreqCache cache;
    int passed = 0;
    char buf[64];
    fcache_init(&cache, 10);

    fcache_insert(&cache, 1, "data1");
    fcache_insert(&cache, 2, "data2");

    if (fcache_read(&cache, 1, buf) && strcmp(buf, "data1") == 0) {
        printf("Test 1 (read hit): PASS\n"); passed++;
    } else {
        printf("Test 1 (read hit): FAIL\n");
    }

    for (int i = 0; i < 20; i++) fcache_read(&cache, 1, buf);
    for (int i = 3; i < 15; i++) fcache_insert(&cache, i, "filler");

    if (fcache_read(&cache, 1, buf)) {
        printf("Test 2 (freq keeps hot): PASS\n"); passed++;
    } else {
        printf("Test 2 (freq keeps hot): FAIL\n");
    }

    double hr = fcache_get_hit_rate(&cache);
    if (hr > 0.5) {
        printf("Test 3 (hit rate > 50%%): PASS (%.2f)\n", hr); passed++;
    } else {
        printf("Test 3 (hit rate > 50%%): FAIL (%.2f)\n", hr);
    }

    fcache_destroy(&cache);
    printf("Score: %d/3\n", passed);
    return 0;
}
```

**Scoring:**
- Each test: 33%
- Total: 3 tests
'''

PERF_OPT["question_08.txt"] = r'''# Flash SSD Performance Optimization - Question 08
**Type:** METRIC_THRESHOLD
**Difficulty:** Medium
**Topics:** Flash SSD, TRIM Batching
**Language:** C

**Performance Metric:** TRIM batch efficiency
**Baseline:** 0% (individual TRIMs)
**Target:** >80% batch fill rate

**Task:**
Implement TRIM command batching for better efficiency.

```c
#include <stdint.h>
#include <stdbool.h>
#include <stdlib.h>

typedef struct {
    int *pending;
    int *timestamps;
    int pending_count;
    int batch_size;
    int timeout_ms;
    int batches_sent;
    int total_trims;
} TRIMBuffer;

void tbuf_init(TRIMBuffer *tb, int batch_size, int timeout_ms);
void tbuf_submit(TRIMBuffer *tb, int lba, int timestamp);
int tbuf_process(TRIMBuffer *tb, int current_time);
double tbuf_get_efficiency(TRIMBuffer *tb);
double tbuf_get_avg_latency(TRIMBuffer *tb);
void tbuf_destroy(TRIMBuffer *tb);
```

**Test Harness:**
```c
#include <stdio.h>
#include <stdint.h>
#include <stdbool.h>
#include <stdlib.h>
#include <math.h>

typedef struct {
    int *pending;
    int *timestamps;
    int pending_count;
    int batch_size;
    int timeout_ms;
    int batches_sent;
    int total_trims;
} TRIMBuffer;

__STUDENT_CODE__

int main() {
    TRIMBuffer tb;
    int passed = 0;
    tbuf_init(&tb, 64, 50);

    int t = 0;
    for (int i = 0; i < 100; i++) {
        tbuf_submit(&tb, i, t);
        t += 1;
        tbuf_process(&tb, t);
    }
    tbuf_process(&tb, t + 100);

    double eff = tbuf_get_efficiency(&tb);
    if (eff > 0.6) {
        printf("Test 1 (efficiency > 60%%): PASS (%.2f)\n", eff); passed++;
    } else {
        printf("Test 1 (efficiency > 60%%): FAIL (%.2f)\n", eff);
    }

    double latency = tbuf_get_avg_latency(&tb);
    if (latency < 100) {
        printf("Test 2 (latency < 100ms): PASS (%.2f)\n", latency); passed++;
    } else {
        printf("Test 2 (latency < 100ms): FAIL (%.2f)\n", latency);
    }

    tbuf_destroy(&tb);
    printf("Score: %d/2\n", passed);
    return 0;
}
```

**Scoring:**
- Each test: 50%
- Total: 2 tests
'''

PERF_OPT["question_09.txt"] = r'''# Flash SSD Performance Optimization - Question 09
**Type:** IMPROVEMENT_RATIO
**Difficulty:** Hard
**Topics:** Flash SSD, Adaptive Over-Provisioning
**Language:** C

**Performance Metric:** Write amplification reduction
**Baseline:** WAF = 2.5 with fixed 14% OP
**Target:** 20% WAF reduction with adaptive OP

**Task:**
Implement adaptive over-provisioning based on workload:

```c
#include <stdint.h>
#include <stdbool.h>
#include <stdlib.h>

typedef struct {
    int total_blocks;
    double min_op;
    double max_op;
    double current_op;
    double write_ratio;
    double randomness;
    double effective_wa;
} AdaptiveOP;

void aop_init(AdaptiveOP *op, int total_blocks, double min_op, double max_op);
void aop_observe_workload(AdaptiveOP *op, double write_ratio, double randomness);
double aop_calculate_optimal(AdaptiveOP *op);
double aop_adjust(AdaptiveOP *op);
double aop_get_current(AdaptiveOP *op);
double aop_get_effective_wa(AdaptiveOP *op);
void aop_destroy(AdaptiveOP *op);
```

**Test Harness:**
```c
#include <stdio.h>
#include <stdint.h>
#include <stdbool.h>
#include <stdlib.h>
#include <math.h>

typedef struct {
    int total_blocks;
    double min_op;
    double max_op;
    double current_op;
    double write_ratio;
    double randomness;
    double effective_wa;
} AdaptiveOP;

__STUDENT_CODE__

int main() {
    AdaptiveOP op;
    int passed = 0;
    aop_init(&op, 1024, 0.07, 0.28);

    for (int i = 0; i < 100; i++) {
        aop_observe_workload(&op, 0.8, 0.1);
        aop_adjust(&op);
    }
    double op_seq = aop_get_current(&op);

    for (int i = 0; i < 100; i++) {
        aop_observe_workload(&op, 0.9, 0.9);
        aop_adjust(&op);
    }
    double op_rand = aop_get_current(&op);

    if (op_rand > op_seq) {
        printf("Test 1 (more OP for random): PASS\n"); passed++;
    } else {
        printf("Test 1 (more OP for random): FAIL (seq=%.2f, rand=%.2f)\n", op_seq, op_rand);
    }

    double wa = aop_get_effective_wa(&op);
    if (wa < 2.5) {
        printf("Test 2 (reduced WA): PASS (%.2f)\n", wa); passed++;
    } else {
        printf("Test 2 (reduced WA): FAIL (%.2f)\n", wa);
    }

    aop_destroy(&op);
    printf("Score: %d/2\n", passed);
    return 0;
}
```

**Scoring:**
- Each test: 50%
- Total: 2 tests
'''

PERF_OPT["question_10.txt"] = r'''# Flash SSD Performance Optimization - Question 10
**Type:** METRIC_THRESHOLD
**Difficulty:** Hard
**Topics:** Flash SSD, Mapping Table Compression
**Language:** C

**Performance Metric:** Memory compression ratio
**Baseline:** 4 bytes per page (full table)
**Target:** 4x compression with hierarchical mapping

**Task:**
Implement compressed mapping table:

```c
#include <stdint.h>
#include <stdbool.h>
#include <stdlib.h>

typedef struct {
    int64_t *block_map;
    int64_t *exception_map;
    int *exception_lba;
    int num_logical_pages;
    int pages_per_block;
    int exception_count;
    int max_exceptions;
} CompressedMap;

void cmap_init(CompressedMap *cm, int num_pages, int pages_per_block);
void cmap_insert(CompressedMap *cm, int logical_page, int physical_page);
int cmap_lookup(CompressedMap *cm, int logical_page);
void cmap_delete(CompressedMap *cm, int logical_page);
int cmap_get_memory_bytes(CompressedMap *cm);
double cmap_get_compression_ratio(CompressedMap *cm);
void cmap_destroy(CompressedMap *cm);
```

**Test Harness:**
```c
#include <stdio.h>
#include <stdint.h>
#include <stdbool.h>
#include <stdlib.h>
#include <math.h>

typedef struct {
    int64_t *block_map;
    int64_t *exception_map;
    int *exception_lba;
    int num_logical_pages;
    int pages_per_block;
    int exception_count;
    int max_exceptions;
} CompressedMap;

__STUDENT_CODE__

int main() {
    CompressedMap cm;
    int passed = 0;
    cmap_init(&cm, 1024, 64);

    for (int i = 0; i < 1000; i++) {
        cmap_insert(&cm, i, i);
    }

    int phys = cmap_lookup(&cm, 500);
    if (phys == 500) {
        printf("Test 1 (lookup sequential): PASS\n"); passed++;
    } else {
        printf("Test 1 (lookup sequential): FAIL (got %d)\n", phys);
    }

    cmap_insert(&cm, 100, 99999);
    phys = cmap_lookup(&cm, 100);
    if (phys == 99999) {
        printf("Test 2 (exception handling): PASS\n"); passed++;
    } else {
        printf("Test 2 (exception handling): FAIL (got %d)\n", phys);
    }

    double ratio = cmap_get_compression_ratio(&cm);
    if (ratio >= 2.0) {
        printf("Test 3 (compression >= 2x): PASS (%.2fx)\n", ratio); passed++;
    } else {
        printf("Test 3 (compression >= 2x): FAIL (%.2fx)\n", ratio);
    }

    cmap_destroy(&cm);
    printf("Score: %d/3\n", passed);
    return 0;
}
```

**Scoring:**
- Each test: 33%
- Total: 3 tests
'''

PERF_OPT["question_11.txt"] = r'''# Flash SSD Performance Optimization - Question 11
**Type:** METRIC_THRESHOLD
**Difficulty:** Hard
**Topics:** Flash SSD, Multi-Stream
**Language:** C

**Performance Metric:** Write amplification
**Baseline:** WAF = 3.0 with single stream
**Target:** WAF < 2.0 with multi-stream

**Task:**
Implement multi-stream write separation:

```c
#include <stdint.h>
#include <stdbool.h>
#include <stdlib.h>
#include <string.h>

typedef struct {
    int num_streams;
    int *stream_valid_counts;
    int *stream_writes;
    int total_writes;
    int gc_writes;
} MultiStreamFTL;

void ms_init(MultiStreamFTL *ftl, int num_streams, int blocks_per_stream, int pages_per_block);
int ms_assign_stream(MultiStreamFTL *ftl, int logical_page, const char *hint);
int ms_write(MultiStreamFTL *ftl, int logical_page, const char *data, const char *hint);
double ms_get_stream_utilization(MultiStreamFTL *ftl, int stream_id);
double ms_get_overall_wa(MultiStreamFTL *ftl);
void ms_destroy(MultiStreamFTL *ftl);
```

**Test Harness:**
```c
#include <stdio.h>
#include <stdint.h>
#include <stdbool.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>

typedef struct {
    int num_streams;
    int *stream_valid_counts;
    int *stream_writes;
    int total_writes;
    int gc_writes;
} MultiStreamFTL;

__STUDENT_CODE__

int main() {
    MultiStreamFTL ftl;
    int passed = 0;
    ms_init(&ftl, 4, 256, 256);

    int s1 = ms_assign_stream(&ftl, 0, "metadata");
    int s2 = ms_assign_stream(&ftl, 1000, "user");
    int s3 = ms_assign_stream(&ftl, 5000, "archive");

    if (s1 != s2 || s2 != s3) {
        printf("Test 1 (different streams): PASS\n"); passed++;
    } else {
        printf("Test 1 (different streams): FAIL\n");
    }

    for (int i = 0; i < 1000; i++) {
        ms_write(&ftl, i % 100, "data", "metadata");
    }

    for (int i = 0; i < 1000; i++) {
        ms_write(&ftl, 5000 + (i % 1000), "data", "archive");
    }

    double wa = ms_get_overall_wa(&ftl);
    if (wa < 2.5) {
        printf("Test 2 (WA < 2.5): PASS (%.2f)\n", wa); passed++;
    } else {
        printf("Test 2 (WA < 2.5): FAIL (%.2f)\n", wa);
    }

    ms_destroy(&ftl);
    printf("Score: %d/2\n", passed);
    return 0;
}
```

**Scoring:**
- Each test: 50%
- Total: 2 tests
'''

# ============= NEW FEATURE DEVELOPMENT =============

NEW_FEAT = {}

NEW_FEAT["question_01.txt"] = r'''# Flash SSD New Feature - Question 01
**Type:** FUNCTIONAL_TEST
**Difficulty:** Hard
**Topics:** Flash SSD, Power Loss Protection
**Language:** C

**Task:**
Implement power loss protection for the FTL mapping table:

```c
#include <stdint.h>
#include <stdbool.h>
#include <stdlib.h>
#include <string.h>

typedef struct {
    int64_t *l2p_map;
    int64_t *log_entries;
    int log_count;
    int num_pages;
    int checkpoint_interval;
    int writes_since_checkpoint;
    bool power_lost;
} PowerSafeFTL;

void psftl_init(PowerSafeFTL *ftl, int num_pages, int checkpoint_interval);
int psftl_write(PowerSafeFTL *ftl, int logical_page, int physical_page);
int psftl_checkpoint(PowerSafeFTL *ftl);
void psftl_simulate_power_loss(PowerSafeFTL *ftl);
int psftl_recover(PowerSafeFTL *ftl);
int psftl_get_mapping(PowerSafeFTL *ftl, int logical_page);
void psftl_destroy(PowerSafeFTL *ftl);
```

**Test Harness:**
```c
#include <stdio.h>
#include <stdint.h>
#include <stdbool.h>
#include <stdlib.h>
#include <string.h>

typedef struct {
    int64_t *l2p_map;
    int64_t *log_entries;
    int log_count;
    int num_pages;
    int checkpoint_interval;
    int writes_since_checkpoint;
    bool power_lost;
} PowerSafeFTL;

__STUDENT_CODE__

int main() {
    PowerSafeFTL ftl;
    int passed = 0;
    psftl_init(&ftl, 1000, 100);

    psftl_write(&ftl, 0, 100);
    psftl_write(&ftl, 1, 101);
    psftl_checkpoint(&ftl);

    if (psftl_get_mapping(&ftl, 0) == 100 && psftl_get_mapping(&ftl, 1) == 101) {
        printf("Test 1 (normal operation): PASS\n"); passed++;
    } else {
        printf("Test 1 (normal operation): FAIL\n");
    }

    psftl_init(&ftl, 1000, 100);
    psftl_write(&ftl, 0, 100);
    psftl_checkpoint(&ftl);
    psftl_write(&ftl, 1, 101);
    psftl_simulate_power_loss(&ftl);
    psftl_recover(&ftl);

    if (psftl_get_mapping(&ftl, 0) == 100) {
        printf("Test 2 (recovery works): PASS\n"); passed++;
    } else {
        printf("Test 2 (recovery works): FAIL\n");
    }

    psftl_init(&ftl, 1000, 100);
    for (int i = 0; i < 10; i++) {
        psftl_write(&ftl, i, i + 1000);
    }
    psftl_checkpoint(&ftl);
    psftl_simulate_power_loss(&ftl);
    psftl_recover(&ftl);

    bool all_correct = true;
    for (int i = 0; i < 10; i++) {
        if (psftl_get_mapping(&ftl, i) != i + 1000) all_correct = false;
    }
    if (all_correct) {
        printf("Test 3 (logging durability): PASS\n"); passed++;
    } else {
        printf("Test 3 (logging durability): FAIL\n");
    }

    psftl_destroy(&ftl);
    printf("Score: %d/3\n", passed);
    return 0;
}
```

**Scoring:**
- Each test: 33%
- Total: 3 tests
'''

NEW_FEAT["question_02.txt"] = r'''# Flash SSD New Feature - Question 02
**Type:** FUNCTIONAL_TEST
**Difficulty:** Hard
**Topics:** Flash SSD, Data Protection, Checksums
**Language:** C

**Task:**
Implement end-to-end data protection with checksums:

```c
#include <stdint.h>
#include <stdbool.h>
#include <stdlib.h>
#include <string.h>

typedef struct {
    char **data;
    uint32_t *checksums;
    int num_pages;
    int reads_total;
    int corruptions_detected;
} ProtectedStorage;

void ps_init(ProtectedStorage *ps, int pages_per_block);
bool ps_write(ProtectedStorage *ps, int page, const char *data, int len);
bool ps_read(ProtectedStorage *ps, int page, char *out_data, int *out_len);
bool ps_detect_corruption(ProtectedStorage *ps, int page);
void ps_inject_corruption(ProtectedStorage *ps, int page);
void ps_get_stats(ProtectedStorage *ps, int *reads, int *corruptions);
void ps_destroy(ProtectedStorage *ps);
```

**Test Harness:**
```c
#include <stdio.h>
#include <stdint.h>
#include <stdbool.h>
#include <stdlib.h>
#include <string.h>

typedef struct {
    char **data;
    uint32_t *checksums;
    int num_pages;
    int reads_total;
    int corruptions_detected;
} ProtectedStorage;

__STUDENT_CODE__

int main() {
    ProtectedStorage ps;
    int passed = 0;
    ps_init(&ps, 256);

    ps_write(&ps, 0, "test_data", 9);
    char buf[64];
    int len;
    bool valid = ps_read(&ps, 0, buf, &len);

    if (valid && strcmp(buf, "test_data") == 0) {
        printf("Test 1 (valid data passes): PASS\n"); passed++;
    } else {
        printf("Test 1 (valid data passes): FAIL\n");
    }

    ps_write(&ps, 1, "original", 8);
    ps_inject_corruption(&ps, 1);
    valid = ps_read(&ps, 1, buf, &len);

    if (!valid) {
        printf("Test 2 (corruption detected): PASS\n"); passed++;
    } else {
        printf("Test 2 (corruption detected): FAIL\n");
    }

    int reads, corruptions;
    ps_get_stats(&ps, &reads, &corruptions);
    if (corruptions >= 1) {
        printf("Test 3 (stats tracked): PASS\n"); passed++;
    } else {
        printf("Test 3 (stats tracked): FAIL\n");
    }

    ps_destroy(&ps);
    printf("Score: %d/3\n", passed);
    return 0;
}
```

**Scoring:**
- Each test: 33%
- Total: 3 tests
'''

NEW_FEAT["question_03.txt"] = r'''# Flash SSD New Feature - Question 03
**Type:** FUNCTIONAL_TEST
**Difficulty:** Medium
**Topics:** Flash SSD, SMART Monitoring
**Language:** C

**Task:**
Implement SMART monitoring for SSD health tracking:

```c
#include <stdint.h>
#include <stdbool.h>
#include <stdlib.h>

typedef struct {
    uint64_t total_reads;
    uint64_t total_writes;
    uint64_t total_erases;
    uint32_t *block_erases;
    int read_errors;
    int write_errors;
    int erase_errors;
    int num_blocks;
    int pe_limit;
} SMARTMonitor;

void smart_init(SMARTMonitor *sm, int total_blocks, int pages_per_block, int pe_limit);
void smart_record_read(SMARTMonitor *sm, int block);
void smart_record_write(SMARTMonitor *sm, int block);
void smart_record_erase(SMARTMonitor *sm, int block);
void smart_record_error(SMARTMonitor *sm, const char *error_type, int block);
double smart_get_health_pct(SMARTMonitor *sm);
int smart_get_remaining_life_days(SMARTMonitor *sm, double daily_writes_gb);
bool smart_is_failing(SMARTMonitor *sm);
void smart_destroy(SMARTMonitor *sm);
```

**Test Harness:**
```c
#include <stdio.h>
#include <stdint.h>
#include <stdbool.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>

typedef struct {
    uint64_t total_reads;
    uint64_t total_writes;
    uint64_t total_erases;
    uint32_t *block_erases;
    int read_errors;
    int write_errors;
    int erase_errors;
    int num_blocks;
    int pe_limit;
} SMARTMonitor;

__STUDENT_CODE__

int main() {
    SMARTMonitor sm;
    int passed = 0;
    smart_init(&sm, 100, 256, 1000);

    for (int i = 0; i < 100; i++) {
        smart_record_erase(&sm, 0);
    }
    double health = smart_get_health_pct(&sm);
    if (health >= 89 && health <= 91) {
        printf("Test 1 (health tracking): PASS\n"); passed++;
    } else {
        printf("Test 1 (health tracking): FAIL (health=%.2f)\n", health);
    }

    smart_init(&sm, 100, 256, 1000);
    smart_record_error(&sm, "read_error", 0);
    smart_record_error(&sm, "write_error", 1);

    if (sm.read_errors == 1 && sm.write_errors == 1) {
        printf("Test 2 (error tracking): PASS\n"); passed++;
    } else {
        printf("Test 2 (error tracking): FAIL\n");
    }

    smart_init(&sm, 100, 256, 1000);
    for (int i = 0; i < 500; i++) {
        smart_record_erase(&sm, 0);
    }
    int remaining = smart_get_remaining_life_days(&sm, 10);

    if (remaining > 0) {
        printf("Test 3 (life estimate): PASS\n"); passed++;
    } else {
        printf("Test 3 (life estimate): FAIL\n");
    }

    smart_destroy(&sm);
    printf("Score: %d/3\n", passed);
    return 0;
}
```

**Scoring:**
- Each test: 33%
- Total: 3 tests
'''

NEW_FEAT["question_04.txt"] = r'''# Flash SSD New Feature - Question 04
**Type:** FUNCTIONAL_TEST
**Difficulty:** Medium
**Topics:** Flash SSD, Secure Erase
**Language:** C

**Task:**
Implement secure erase functionality:

```c
#include <stdint.h>
#include <stdbool.h>
#include <stdlib.h>
#include <string.h>

typedef struct {
    char **block_data;
    bool *erased;
    int num_blocks;
    int pages_per_block;
} SecureErase;

void se_init(SecureErase *se, int num_blocks, int pages_per_block);
bool se_secure_erase_block(SecureErase *se, int block);
int se_secure_erase_range(SecureErase *se, int start_block, int count);
int se_full_sanitize(SecureErase *se, const char *method);
bool se_crypto_erase(SecureErase *se);
bool se_verify_sanitization(SecureErase *se, int block);
void se_destroy(SecureErase *se);
```

**Test Harness:**
```c
#include <stdio.h>
#include <stdint.h>
#include <stdbool.h>
#include <stdlib.h>
#include <string.h>

typedef struct {
    char **block_data;
    bool *erased;
    int num_blocks;
    int pages_per_block;
} SecureErase;

__STUDENT_CODE__

int main() {
    SecureErase se;
    int passed = 0;
    se_init(&se, 100, 256);

    bool result = se_secure_erase_block(&se, 0);
    if (result && se_verify_sanitization(&se, 0)) {
        printf("Test 1 (single block erase): PASS\n"); passed++;
    } else {
        printf("Test 1 (single block erase): FAIL\n");
    }

    int count = se_secure_erase_range(&se, 10, 10);
    if (count == 10) {
        printf("Test 2 (range erase): PASS\n"); passed++;
    } else {
        printf("Test 2 (range erase): FAIL\n");
    }

    se_init(&se, 10, 256);
    int passes = se_full_sanitize(&se, "single");
    if (passes >= 1) {
        printf("Test 3 (full sanitize): PASS\n"); passed++;
    } else {
        printf("Test 3 (full sanitize): FAIL\n");
    }

    se_destroy(&se);
    printf("Score: %d/3\n", passed);
    return 0;
}
```

**Scoring:**
- Each test: 33%
- Total: 3 tests
'''

NEW_FEAT["question_05.txt"] = r'''# Flash SSD New Feature - Question 05
**Type:** FUNCTIONAL_TEST
**Difficulty:** Medium
**Topics:** Flash SSD, Thermal Throttling
**Language:** C

**Task:**
Implement write throttling for thermal management:

```c
#include <stdint.h>
#include <stdbool.h>
#include <stdlib.h>

typedef struct {
    int max_temp;
    int throttle_temp;
    int critical_temp;
    int current_temp;
    double throttle_level;
    int writes_throttled;
    int writes_rejected;
} ThermalThrottler;

void tt_init(ThermalThrottler *tt, int max_temp, int throttle_temp, int critical_temp);
void tt_update_temperature(ThermalThrottler *tt, int current_temp);
double tt_get_throttle_level(ThermalThrottler *tt);
bool tt_should_accept_write(ThermalThrottler *tt);
int tt_get_write_delay_ms(ThermalThrottler *tt);
bool tt_is_critical(ThermalThrottler *tt);
void tt_destroy(ThermalThrottler *tt);
```

**Test Harness:**
```c
#include <stdio.h>
#include <stdint.h>
#include <stdbool.h>
#include <stdlib.h>
#include <math.h>

typedef struct {
    int max_temp;
    int throttle_temp;
    int critical_temp;
    int current_temp;
    double throttle_level;
    int writes_throttled;
    int writes_rejected;
} ThermalThrottler;

__STUDENT_CODE__

int main() {
    ThermalThrottler tt;
    int passed = 0;
    tt_init(&tt, 70, 65, 85);

    tt_update_temperature(&tt, 50);
    if (tt_get_throttle_level(&tt) == 0.0) {
        printf("Test 1 (no throttle when cool): PASS\n"); passed++;
    } else {
        printf("Test 1 (no throttle when cool): FAIL\n");
    }

    tt_update_temperature(&tt, 75);
    if (tt_get_throttle_level(&tt) > 0.0) {
        printf("Test 2 (throttle when warm): PASS\n"); passed++;
    } else {
        printf("Test 2 (throttle when warm): FAIL\n");
    }

    tt_update_temperature(&tt, 90);
    if (tt_is_critical(&tt)) {
        printf("Test 3 (critical detection): PASS\n"); passed++;
    } else {
        printf("Test 3 (critical detection): FAIL\n");
    }

    tt_destroy(&tt);
    printf("Score: %d/3\n", passed);
    return 0;
}
```

**Scoring:**
- Each test: 33%
- Total: 3 tests
'''

NEW_FEAT["question_06.txt"] = r'''# Flash SSD New Feature - Question 06
**Type:** FUNCTIONAL_TEST
**Difficulty:** Hard
**Topics:** Flash SSD, NVMe Namespace
**Language:** C

**Task:**
Implement NVMe namespace management:

```c
#include <stdint.h>
#include <stdbool.h>
#include <stdlib.h>
#include <string.h>

typedef struct {
    int nsid;
    int size_blocks;
    char name[64];
    char **data;
    bool active;
} Namespace;

typedef struct {
    Namespace *namespaces;
    int max_ns;
    int total_blocks;
    int pages_per_block;
    int allocated_blocks;
} NamespaceManager;

void nsm_init(NamespaceManager *nm, int total_blocks, int pages_per_block);
int nsm_create(NamespaceManager *nm, int size_blocks, const char *name);
bool nsm_delete(NamespaceManager *nm, int nsid);
bool nsm_resize(NamespaceManager *nm, int nsid, int new_size);
bool nsm_write(NamespaceManager *nm, int nsid, int lba, const char *data);
char* nsm_read(NamespaceManager *nm, int nsid, int lba);
int* nsm_list(NamespaceManager *nm, int *count);
void nsm_destroy(NamespaceManager *nm);
```

**Test Harness:**
```c
#include <stdio.h>
#include <stdint.h>
#include <stdbool.h>
#include <stdlib.h>
#include <string.h>

typedef struct {
    int nsid;
    int size_blocks;
    char name[64];
    char **data;
    bool active;
} Namespace;

typedef struct {
    Namespace *namespaces;
    int max_ns;
    int total_blocks;
    int pages_per_block;
    int allocated_blocks;
} NamespaceManager;

__STUDENT_CODE__

int main() {
    NamespaceManager nm;
    int passed = 0;
    nsm_init(&nm, 1000, 256);

    int nsid = nsm_create(&nm, 100, "test");
    int count;
    int *list = nsm_list(&nm, &count);

    if (nsid >= 1 && count == 1) {
        printf("Test 1 (create namespace): PASS\n"); passed++;
    } else {
        printf("Test 1 (create namespace): FAIL\n");
    }
    free(list);

    int ns1 = nsm_create(&nm, 100, "ns1");
    int ns2 = nsm_create(&nm, 100, "ns2");
    nsm_write(&nm, ns1, 0, "data1");
    nsm_write(&nm, ns2, 0, "data2");

    char *d1 = nsm_read(&nm, ns1, 0);
    char *d2 = nsm_read(&nm, ns2, 0);

    if (d1 && d2 && strcmp(d1, "data1") == 0 && strcmp(d2, "data2") == 0) {
        printf("Test 2 (I/O isolation): PASS\n"); passed++;
    } else {
        printf("Test 2 (I/O isolation): FAIL\n");
    }

    nsm_init(&nm, 1000, 256);
    int ns = nsm_create(&nm, 800, "big");
    nsm_delete(&nm, ns);
    int ns_new = nsm_create(&nm, 800, "big2");

    if (ns_new >= 1) {
        printf("Test 3 (delete and reuse): PASS\n"); passed++;
    } else {
        printf("Test 3 (delete and reuse): FAIL\n");
    }

    nsm_destroy(&nm);
    printf("Score: %d/3\n", passed);
    return 0;
}
```

**Scoring:**
- Each test: 33%
- Total: 3 tests
'''

NEW_FEAT["question_07.txt"] = r'''# Flash SSD New Feature - Question 07
**Type:** FUNCTIONAL_TEST
**Difficulty:** Hard
**Topics:** Flash SSD, QoS
**Language:** C

**Task:**
Implement I/O QoS with bandwidth and IOPS limits:

```c
#include <stdint.h>
#include <stdbool.h>
#include <stdlib.h>

typedef struct {
    int class_id;
    int bw_limit;
    int iops_limit;
    int priority;
    int bw_used;
    int iops_used;
    int throttled_ios;
} QoSClass;

typedef struct {
    QoSClass *classes;
    int num_classes;
    int max_bw;
    int max_iops;
    int *lba_class_map;
    int lba_range_size;
} QoSEnforcer;

void qos_init(QoSEnforcer *qos, int max_bw, int max_iops);
int qos_create_class(QoSEnforcer *qos, int bw_limit, int iops_limit, int priority);
void qos_assign_range(QoSEnforcer *qos, int start_lba, int end_lba, int class_id);
bool qos_submit_io(QoSEnforcer *qos, int lba, int size_kb, bool is_read, int *delay_us);
bool qos_is_within_limits(QoSEnforcer *qos, int class_id);
void qos_destroy(QoSEnforcer *qos);
```

**Test Harness:**
```c
#include <stdio.h>
#include <stdint.h>
#include <stdbool.h>
#include <stdlib.h>

typedef struct {
    int class_id;
    int bw_limit;
    int iops_limit;
    int priority;
    int bw_used;
    int iops_used;
    int throttled_ios;
} QoSClass;

typedef struct {
    QoSClass *classes;
    int num_classes;
    int max_bw;
    int max_iops;
    int *lba_class_map;
    int lba_range_size;
} QoSEnforcer;

__STUDENT_CODE__

int main() {
    QoSEnforcer qos;
    int passed = 0;
    qos_init(&qos, 500, 1000);

    int cls = qos_create_class(&qos, 100, 100, 1);
    qos_assign_range(&qos, 0, 1000, cls);

    int accepted = 0;
    for (int i = 0; i < 200; i++) {
        int delay;
        if (qos_submit_io(&qos, i, 4, true, &delay)) accepted++;
    }

    if (accepted <= 110) {
        printf("Test 1 (IOPS limiting): PASS\n"); passed++;
    } else {
        printf("Test 1 (IOPS limiting): FAIL (accepted=%d)\n", accepted);
    }

    qos_init(&qos, 500, 1000);
    cls = qos_create_class(&qos, 100, 100, 1);
    qos_assign_range(&qos, 0, 100, cls);

    for (int i = 0; i < 50; i++) {
        int delay;
        qos_submit_io(&qos, i, 4, true, &delay);
    }

    if (qos.classes[cls].iops_used > 0) {
        printf("Test 2 (stats tracking): PASS\n"); passed++;
    } else {
        printf("Test 2 (stats tracking): FAIL\n");
    }

    qos_init(&qos, 500, 1000);
    cls = qos_create_class(&qos, 1000, 1000, 1);
    qos_assign_range(&qos, 0, 100, cls);

    for (int i = 0; i < 10; i++) {
        int delay;
        qos_submit_io(&qos, i, 4, true, &delay);
    }

    if (qos_is_within_limits(&qos, cls)) {
        printf("Test 3 (within limits): PASS\n"); passed++;
    } else {
        printf("Test 3 (within limits): FAIL\n");
    }

    qos_destroy(&qos);
    printf("Score: %d/3\n", passed);
    return 0;
}
```

**Scoring:**
- Each test: 33%
- Total: 3 tests
'''

NEW_FEAT["question_08.txt"] = r'''# Flash SSD New Feature - Question 08
**Type:** FUNCTIONAL_TEST
**Difficulty:** Medium
**Topics:** Flash SSD, Bad Block Management
**Language:** C

**Task:**
Implement bad block management with replacement:

```c
#include <stdint.h>
#include <stdbool.h>
#include <stdlib.h>
#include <string.h>

typedef struct {
    int block;
    char reason[32];
    int replacement;
} BadBlockEntry;

typedef struct {
    BadBlockEntry *bad_blocks;
    int num_bad;
    int *spare_blocks;
    int spare_count;
    int total_blocks;
    int reserved_blocks;
} BadBlockManager;

void bbm_init(BadBlockManager *bbm, int total_blocks, int reserved_blocks);
int bbm_mark_bad(BadBlockManager *bbm, int block, const char *reason);
bool bbm_is_bad(BadBlockManager *bbm, int block);
int bbm_get_replacement(BadBlockManager *bbm, int block);
int bbm_get_spare_count(BadBlockManager *bbm);
int bbm_get_bad_count(BadBlockManager *bbm);
bool bbm_run_block_test(BadBlockManager *bbm, int block);
void bbm_destroy(BadBlockManager *bbm);
```

**Test Harness:**
```c
#include <stdio.h>
#include <stdint.h>
#include <stdbool.h>
#include <stdlib.h>
#include <string.h>

typedef struct {
    int block;
    char reason[32];
    int replacement;
} BadBlockEntry;

typedef struct {
    BadBlockEntry *bad_blocks;
    int num_bad;
    int *spare_blocks;
    int spare_count;
    int total_blocks;
    int reserved_blocks;
} BadBlockManager;

__STUDENT_CODE__

int main() {
    BadBlockManager bbm;
    int passed = 0;
    bbm_init(&bbm, 100, 10);

    int repl = bbm_mark_bad(&bbm, 5, "erase_failed");
    if (repl >= 0 && bbm_is_bad(&bbm, 5) && bbm_get_replacement(&bbm, 5) == repl) {
        printf("Test 1 (mark and replace): PASS\n"); passed++;
    } else {
        printf("Test 1 (mark and replace): FAIL\n");
    }

    int initial = bbm_get_spare_count(&bbm);
    bbm_mark_bad(&bbm, 10, "test");

    if (bbm_get_spare_count(&bbm) == initial - 1) {
        printf("Test 2 (spare decrement): PASS\n"); passed++;
    } else {
        printf("Test 2 (spare decrement): FAIL\n");
    }

    if (bbm_get_bad_count(&bbm) == 2) {
        printf("Test 3 (bad block count): PASS\n"); passed++;
    } else {
        printf("Test 3 (bad block count): FAIL\n");
    }

    bbm_destroy(&bbm);
    printf("Score: %d/3\n", passed);
    return 0;
}
```

**Scoring:**
- Each test: 33%
- Total: 3 tests
'''

NEW_FEAT["question_09.txt"] = r'''# Flash SSD New Feature - Question 09
**Type:** FUNCTIONAL_TEST
**Difficulty:** Hard
**Topics:** Flash SSD, Read Disturb
**Language:** C

**Task:**
Implement read disturb monitoring and mitigation:

```c
#include <stdint.h>
#include <stdbool.h>
#include <stdlib.h>

typedef struct {
    uint32_t *read_counts;
    bool *pending_refresh;
    int num_blocks;
    int pages_per_block;
    int read_threshold;
    int pending_count;
} ReadDisturbManager;

void rdm_init(ReadDisturbManager *rdm, int pages_per_block, int read_threshold);
void rdm_record_read(ReadDisturbManager *rdm, int block, int page);
uint32_t rdm_get_read_count(ReadDisturbManager *rdm, int block);
bool rdm_needs_refresh(ReadDisturbManager *rdm, int block);
bool rdm_schedule_refresh(ReadDisturbManager *rdm, int block);
int rdm_perform_refresh(ReadDisturbManager *rdm, int block);
void rdm_reset_count(ReadDisturbManager *rdm, int block);
void rdm_destroy(ReadDisturbManager *rdm);
```

**Test Harness:**
```c
#include <stdio.h>
#include <stdint.h>
#include <stdbool.h>
#include <stdlib.h>

typedef struct {
    uint32_t *read_counts;
    bool *pending_refresh;
    int num_blocks;
    int pages_per_block;
    int read_threshold;
    int pending_count;
} ReadDisturbManager;

__STUDENT_CODE__

int main() {
    ReadDisturbManager rdm;
    int passed = 0;
    rdm_init(&rdm, 64, 100000);

    for (int i = 0; i < 1000; i++) {
        rdm_record_read(&rdm, 0, i % 64);
    }

    if (rdm_get_read_count(&rdm, 0) == 1000) {
        printf("Test 1 (read counting): PASS\n"); passed++;
    } else {
        printf("Test 1 (read counting): FAIL\n");
    }

    rdm_init(&rdm, 64, 1000);
    for (int i = 0; i < 1001; i++) {
        rdm_record_read(&rdm, 0, 0);
    }

    if (rdm_needs_refresh(&rdm, 0)) {
        printf("Test 2 (threshold detection): PASS\n"); passed++;
    } else {
        printf("Test 2 (threshold detection): FAIL\n");
    }

    rdm_perform_refresh(&rdm, 0);
    if (rdm_get_read_count(&rdm, 0) == 0) {
        printf("Test 3 (refresh resets count): PASS\n"); passed++;
    } else {
        printf("Test 3 (refresh resets count): FAIL\n");
    }

    rdm_destroy(&rdm);
    printf("Score: %d/3\n", passed);
    return 0;
}
```

**Scoring:**
- Each test: 33%
- Total: 3 tests
'''

NEW_FEAT["question_10.txt"] = r'''# Flash SSD New Feature - Question 10
**Type:** FUNCTIONAL_TEST
**Difficulty:** Hard
**Topics:** Flash SSD, ZNS
**Language:** C

**Task:**
Implement Zoned Namespace SSD interface:

```c
#include <stdint.h>
#include <stdbool.h>
#include <stdlib.h>
#include <string.h>

typedef enum {
    ZONE_EMPTY,
    ZONE_OPEN,
    ZONE_CLOSED,
    ZONE_FULL,
    ZONE_OFFLINE
} ZoneState;

typedef struct {
    ZoneState *zone_states;
    int *write_pointers;
    char ***zone_data;
    int num_zones;
    int zone_size;
    int max_open_zones;
    int open_count;
} ZonedNamespace;

void zns_init(ZonedNamespace *zns, int num_zones, int zone_size, int max_open);
bool zns_open_zone(ZonedNamespace *zns, int zone_id);
bool zns_close_zone(ZonedNamespace *zns, int zone_id);
bool zns_finish_zone(ZonedNamespace *zns, int zone_id);
bool zns_reset_zone(ZonedNamespace *zns, int zone_id);
int zns_write(ZonedNamespace *zns, int zone_id, const char *data);
char* zns_read(ZonedNamespace *zns, int zone_id, int offset);
ZoneState zns_get_state(ZonedNamespace *zns, int zone_id);
int zns_get_write_pointer(ZonedNamespace *zns, int zone_id);
void zns_destroy(ZonedNamespace *zns);
```

**Test Harness:**
```c
#include <stdio.h>
#include <stdint.h>
#include <stdbool.h>
#include <stdlib.h>
#include <string.h>

typedef enum {
    ZONE_EMPTY,
    ZONE_OPEN,
    ZONE_CLOSED,
    ZONE_FULL,
    ZONE_OFFLINE
} ZoneState;

typedef struct {
    ZoneState *zone_states;
    int *write_pointers;
    char ***zone_data;
    int num_zones;
    int zone_size;
    int max_open_zones;
    int open_count;
} ZonedNamespace;

__STUDENT_CODE__

int main() {
    ZonedNamespace zns;
    int passed = 0;
    zns_init(&zns, 10, 1024, 3);

    zns_open_zone(&zns, 0);
    zns_write(&zns, 0, "data1");
    zns_write(&zns, 0, "data2");

    if (zns_get_write_pointer(&zns, 0) == 2) {
        printf("Test 1 (sequential write): PASS\n"); passed++;
    } else {
        printf("Test 1 (sequential write): FAIL\n");
    }

    zns_reset_zone(&zns, 0);
    if (zns_get_write_pointer(&zns, 0) == 0 && zns_get_state(&zns, 0) == ZONE_EMPTY) {
        printf("Test 2 (zone reset): PASS\n"); passed++;
    } else {
        printf("Test 2 (zone reset): FAIL\n");
    }

    zns_init(&zns, 10, 1024, 3);
    int failures = 0;
    for (int i = 0; i < 5; i++) {
        if (!zns_open_zone(&zns, i)) failures++;
    }

    if (failures >= 2) {
        printf("Test 3 (open zone limit): PASS\n"); passed++;
    } else {
        printf("Test 3 (open zone limit): FAIL (failures=%d)\n", failures);
    }

    zns_destroy(&zns);
    printf("Score: %d/3\n", passed);
    return 0;
}
```

**Scoring:**
- Each test: 33%
- Total: 3 tests
'''

NEW_FEAT["question_11.txt"] = r'''# Flash SSD New Feature - Question 11
**Type:** FUNCTIONAL_TEST
**Difficulty:** Hard
**Topics:** Flash SSD, Atomic Writes
**Language:** C

**Task:**
Implement atomic write support for multi-page transactions:

```c
#include <stdint.h>
#include <stdbool.h>
#include <stdlib.h>
#include <string.h>

typedef struct {
    int txn_id;
    int *pages;
    char **data;
    int page_count;
    bool committed;
    bool aborted;
} Transaction;

typedef struct {
    Transaction *transactions;
    char **committed_data;
    int max_atomic_size;
    int num_pages;
    int next_txn_id;
    int max_txns;
} AtomicWriteSupport;

void aws_init(AtomicWriteSupport *aws, int max_atomic_size, int num_pages);
int aws_begin_txn(AtomicWriteSupport *aws);
bool aws_add_page(AtomicWriteSupport *aws, int txn_id, int logical_page, const char *data);
bool aws_commit(AtomicWriteSupport *aws, int txn_id);
bool aws_abort(AtomicWriteSupport *aws, int txn_id);
char* aws_read(AtomicWriteSupport *aws, int logical_page);
void aws_simulate_crash(AtomicWriteSupport *aws, int txn_id);
int aws_recover(AtomicWriteSupport *aws);
void aws_destroy(AtomicWriteSupport *aws);
```

**Test Harness:**
```c
#include <stdio.h>
#include <stdint.h>
#include <stdbool.h>
#include <stdlib.h>
#include <string.h>

typedef struct {
    int txn_id;
    int *pages;
    char **data;
    int page_count;
    bool committed;
    bool aborted;
} Transaction;

typedef struct {
    Transaction *transactions;
    char **committed_data;
    int max_atomic_size;
    int num_pages;
    int next_txn_id;
    int max_txns;
} AtomicWriteSupport;

__STUDENT_CODE__

int main() {
    AtomicWriteSupport aws;
    int passed = 0;
    aws_init(&aws, 16, 100);

    int txn = aws_begin_txn(&aws);
    aws_add_page(&aws, txn, 0, "A");
    aws_add_page(&aws, txn, 1, "B");
    aws_commit(&aws, txn);

    char *d0 = aws_read(&aws, 0);
    char *d1 = aws_read(&aws, 1);

    if (d0 && d1 && strcmp(d0, "A") == 0 && strcmp(d1, "B") == 0) {
        printf("Test 1 (atomic commit): PASS\n"); passed++;
    } else {
        printf("Test 1 (atomic commit): FAIL\n");
    }

    aws_init(&aws, 16, 100);
    txn = aws_begin_txn(&aws);
    aws_add_page(&aws, txn, 0, "X");
    aws_abort(&aws, txn);

    if (aws_read(&aws, 0) == NULL) {
        printf("Test 2 (abort rollback): PASS\n"); passed++;
    } else {
        printf("Test 2 (abort rollback): FAIL\n");
    }

    aws_init(&aws, 4, 100);
    txn = aws_begin_txn(&aws);
    bool ok = true;
    for (int i = 0; i < 5; i++) {
        char data[8];
        snprintf(data, sizeof(data), "d%d", i);
        if (!aws_add_page(&aws, txn, i, data)) ok = false;
    }

    if (!ok) {
        printf("Test 3 (transaction limit): PASS\n"); passed++;
    } else {
        printf("Test 3 (transaction limit): FAIL\n");
    }

    aws_destroy(&aws);
    printf("Score: %d/3\n", passed);
    return 0;
}
```

**Scoring:**
- Each test: 33%
- Total: 3 tests
'''

def write_perf_opt():
    for filename, content in PERF_OPT.items():
        filepath = os.path.join(BASE_DIR, "performance_optimizations", filename)
        with open(filepath, "w") as f:
            f.write(content)
        print(f"Wrote performance_optimizations/{filename}")

def write_new_feat():
    for filename, content in NEW_FEAT.items():
        filepath = os.path.join(BASE_DIR, "new_feature_development", filename)
        with open(filepath, "w") as f:
            f.write(content)
        print(f"Wrote new_feature_development/{filename}")

if __name__ == "__main__":
    write_perf_opt()
    write_new_feat()
    print("Done with performance_optimizations and new_feature_development!")
