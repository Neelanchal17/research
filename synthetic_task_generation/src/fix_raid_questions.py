#!/usr/bin/env python3
"""Script to create/fix RAID questions for performance_optimizations and new_feature_development."""

import os

BASE = '/home/daixuan2/Storage-System-Design-Benchmark/synthetic_task_generation/generated_questions/claude-code-round0/raid'

def write_perf_opt_questions():
    """Write performance optimization questions."""
    perf_dir = os.path.join(BASE, 'performance_optimizations')
    os.makedirs(perf_dir, exist_ok=True)

    # Question 1
    q1 = '''# Performance Optimization Question 1: RAID-5 Write Optimization
**Type:** METRIC_THRESHOLD
**Difficulty:** Hard
**Topics:** RAID, RAID-5, Write Performance, Read-Modify-Write
**Language:** C

**Performance Metric:** Write amplification factor (disk writes per logical write)
**Measurement Method:** Track total_disk_writes / logical_writes
**Baseline:** 4.0 (naive full-stripe read-modify-write)
**Target:** less than 2.5 using small-write optimization

**Potential Optimization Methods:**
- Read-Modify-Write (RMW) for small updates: read old data + old parity, XOR with new data
- Reconstruct-Write for large updates: read remaining data, compute new parity
- Coalescing writes to same stripe

**Required Implementation:**
```c
#include <stdint.h>
#include <stdbool.h>
#include <string.h>

#define NUM_DATA_DISKS 4
#define BLOCK_SIZE 64

struct raid5_stripe {
    uint8_t data[NUM_DATA_DISKS][BLOCK_SIZE];
    uint8_t parity[BLOCK_SIZE];
};

struct raid5_optimizer {
    int total_disk_reads;
    int total_disk_writes;
    int logical_writes;
};

void optimizer_init(struct raid5_optimizer *opt);
int write_stripe_optimized(struct raid5_optimizer *opt, struct raid5_stripe *stripe, int disk_num, uint8_t *new_data);
double optimizer_get_write_amplification(struct raid5_optimizer *opt);
```

**Test Harness:**
```c
#include <stdio.h>
#include <stdint.h>
#include <stdbool.h>
#include <string.h>

#define NUM_DATA_DISKS 4
#define BLOCK_SIZE 64

struct raid5_stripe {
    uint8_t data[NUM_DATA_DISKS][BLOCK_SIZE];
    uint8_t parity[BLOCK_SIZE];
};

struct raid5_optimizer {
    int total_disk_reads;
    int total_disk_writes;
    int logical_writes;
};

__STUDENT_CODE__

void compute_expected_parity(struct raid5_stripe *stripe, uint8_t *expected) {
    memset(expected, 0, BLOCK_SIZE);
    for (int i = 0; i < NUM_DATA_DISKS; i++) {
        for (int j = 0; j < BLOCK_SIZE; j++) {
            expected[j] ^= stripe->data[i][j];
        }
    }
}

int main() {
    struct raid5_optimizer opt;
    struct raid5_stripe stripe;
    int passed = 0;

    for (int d = 0; d < NUM_DATA_DISKS; d++) {
        for (int i = 0; i < BLOCK_SIZE; i++) {
            stripe.data[d][i] = d * 16 + i;
        }
    }
    compute_expected_parity(&stripe, stripe.parity);

    optimizer_init(&opt);
    uint8_t new_data[BLOCK_SIZE];
    for (int i = 0; i < 100; i++) {
        memset(new_data, i, BLOCK_SIZE);
        write_stripe_optimized(&opt, &stripe, i % NUM_DATA_DISKS, new_data);
    }

    double wa = optimizer_get_write_amplification(&opt);
    if (wa <= 2.5) {
        printf("Test 1 (write amplification %.2f): PASS\\n", wa);
        passed++;
    } else {
        printf("Test 1 (write amplification %.2f): FAIL\\n", wa);
    }

    uint8_t expected_parity[BLOCK_SIZE];
    compute_expected_parity(&stripe, expected_parity);
    if (memcmp(stripe.parity, expected_parity, BLOCK_SIZE) == 0) {
        printf("Test 2 (parity correctness): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (parity correctness): FAIL\\n");
    }

    if (opt.total_disk_reads < opt.logical_writes * (NUM_DATA_DISKS - 1)) {
        printf("Test 3 (read reduction): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (read reduction): FAIL\\n");
    }

    printf("Score: %d/3\\n", passed);
    return passed >= 2 ? 0 : 1;
}
```

**Expected Solution:**
```c
void optimizer_init(struct raid5_optimizer *opt) {
    opt->total_disk_reads = 0;
    opt->total_disk_writes = 0;
    opt->logical_writes = 0;
}

int write_stripe_optimized(struct raid5_optimizer *opt,
                           struct raid5_stripe *stripe,
                           int disk_num, uint8_t *new_data) {
    opt->logical_writes++;
    opt->total_disk_reads += 2;
    for (int i = 0; i < BLOCK_SIZE; i++) {
        stripe->parity[i] ^= stripe->data[disk_num][i];
        stripe->parity[i] ^= new_data[i];
    }
    memcpy(stripe->data[disk_num], new_data, BLOCK_SIZE);
    opt->total_disk_writes += 2;
    return 0;
}

double optimizer_get_write_amplification(struct raid5_optimizer *opt) {
    if (opt->logical_writes == 0) return 0.0;
    return (double)opt->total_disk_writes / opt->logical_writes;
}
```

**Scoring:**
- Each test: 33%
- Pass threshold: 2/3 tests (67%)
'''

    with open(os.path.join(perf_dir, 'question_01.txt'), 'w') as f:
        f.write(q1)
    print('Written performance_optimizations/question_01.txt')


def write_new_feat_questions():
    """Write new feature development questions."""
    new_feat_dir = os.path.join(BASE, 'new_feature_development')
    os.makedirs(new_feat_dir, exist_ok=True)

    q1 = '''# New Feature Development Question 1: RAID Hot Spare Support
**Type:** FUNCTIONAL_TEST
**Difficulty:** Medium
**Topics:** RAID, Hot Spare, Fault Tolerance, Automatic Rebuild
**Language:** C

**Task:**
Add hot spare disk support to a RAID array. When a disk fails, the hot spare
should automatically take over and initiate a rebuild process.

**Required Implementation:**
```c
#include <stdint.h>
#include <stdbool.h>
#include <string.h>

#define MAX_DISKS 8
#define MAX_HOT_SPARES 2
#define BLOCK_SIZE 64
#define NUM_BLOCKS 100

typedef struct {
    uint8_t data[NUM_BLOCKS][BLOCK_SIZE];
    bool failed;
    bool is_hot_spare;
    bool in_rebuild;
} RAIDDisk;

typedef struct {
    RAIDDisk disks[MAX_DISKS];
    int num_data_disks;
    int num_hot_spares;
    int hot_spare_indices[MAX_HOT_SPARES];
    int rebuild_progress;
    int failed_disk;
    int active_spare;
} RAIDArray;

void raid_init(RAIDArray *array, int num_data_disks, int num_hot_spares);
int raid_add_hot_spare(RAIDArray *array, int disk_index);
int raid_fail_disk(RAIDArray *array, int disk_index);
int raid_rebuild_step(RAIDArray *array);
int raid_get_rebuild_progress(RAIDArray *array);
bool raid_is_degraded(RAIDArray *array);
```

**Test Harness:**
```c
#include <stdio.h>
#include <stdint.h>
#include <stdbool.h>
#include <string.h>

#define MAX_DISKS 8
#define MAX_HOT_SPARES 2
#define BLOCK_SIZE 64
#define NUM_BLOCKS 100

typedef struct {
    uint8_t data[NUM_BLOCKS][BLOCK_SIZE];
    bool failed;
    bool is_hot_spare;
    bool in_rebuild;
} RAIDDisk;

typedef struct {
    RAIDDisk disks[MAX_DISKS];
    int num_data_disks;
    int num_hot_spares;
    int hot_spare_indices[MAX_HOT_SPARES];
    int rebuild_progress;
    int failed_disk;
    int active_spare;
} RAIDArray;

__STUDENT_CODE__

int main() {
    RAIDArray array;
    int passed = 0;

    /* Test 1: Initialize with hot spare */
    raid_init(&array, 4, 1);
    raid_add_hot_spare(&array, 5);
    if (array.num_hot_spares == 1) {
        printf("Test 1 (hot spare added): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (hot spare added): FAIL\\n");
    }

    /* Test 2: Array not degraded initially */
    if (!raid_is_degraded(&array)) {
        printf("Test 2 (not degraded): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (not degraded): FAIL\\n");
    }

    /* Test 3: Disk failure triggers hot spare */
    raid_fail_disk(&array, 2);
    if (array.disks[5].in_rebuild) {
        printf("Test 3 (hot spare activated): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (hot spare activated): FAIL\\n");
    }

    /* Test 4: Rebuild progress */
    for (int i = 0; i < 50; i++) {
        raid_rebuild_step(&array);
    }
    int progress = raid_get_rebuild_progress(&array);
    if (progress >= 45 && progress <= 55) {
        printf("Test 4 (rebuild progress %d%%): PASS\\n", progress);
        passed++;
    } else {
        printf("Test 4 (rebuild progress %d%%): FAIL\\n", progress);
    }

    printf("Score: %d/4\\n", passed);
    return passed == 4 ? 0 : 1;
}
```

**Expected Solution:**
```c
void raid_init(RAIDArray *array, int num_data_disks, int num_hot_spares) {
    memset(array, 0, sizeof(RAIDArray));
    array->num_data_disks = num_data_disks;
    array->num_hot_spares = 0;
    array->rebuild_progress = 0;
    array->failed_disk = -1;
    array->active_spare = -1;
}

int raid_add_hot_spare(RAIDArray *array, int disk_index) {
    if (array->num_hot_spares >= MAX_HOT_SPARES) return -1;
    array->hot_spare_indices[array->num_hot_spares++] = disk_index;
    array->disks[disk_index].is_hot_spare = true;
    return 0;
}

int raid_fail_disk(RAIDArray *array, int disk_index) {
    array->disks[disk_index].failed = true;
    array->failed_disk = disk_index;

    if (array->num_hot_spares > 0) {
        int spare = array->hot_spare_indices[0];
        array->disks[spare].in_rebuild = true;
        array->disks[spare].is_hot_spare = false;
        array->active_spare = spare;
        array->num_hot_spares--;
    }
    return 0;
}

int raid_rebuild_step(RAIDArray *array) {
    if (array->active_spare < 0) return -1;
    if (array->rebuild_progress < NUM_BLOCKS) {
        array->rebuild_progress++;
    }
    return 0;
}

int raid_get_rebuild_progress(RAIDArray *array) {
    return (array->rebuild_progress * 100) / NUM_BLOCKS;
}

bool raid_is_degraded(RAIDArray *array) {
    for (int i = 0; i < array->num_data_disks; i++) {
        if (array->disks[i].failed) return true;
    }
    return false;
}
```

**Scoring:**
- Each test case: 1 point
- Total: 4 points
- Pass threshold: 4/4 (100%)
'''

    with open(os.path.join(new_feat_dir, 'question_01.txt'), 'w') as f:
        f.write(q1)
    print('Written new_feature_development/question_01.txt')


if __name__ == '__main__':
    write_perf_opt_questions()
    write_new_feat_questions()
    print('All RAID questions written successfully!')
