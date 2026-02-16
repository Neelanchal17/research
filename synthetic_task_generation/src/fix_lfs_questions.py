#!/usr/bin/env python3
"""
Script to fix log_structured_fs questions:
1. Convert Python to C
2. Add Language: C header
3. Use __STUDENT_CODE__ placeholder
4. Include proper LFS structures
5. Add numbered tests with PASS/FAIL
"""

import os
import re

BASE_DIR = "/home/daixuan2/Storage-System-Design-Benchmark/synthetic_task_generation/generated_questions/claude-code-round0/log_structured_fs"

# Basic Implementation Questions in C format
BASIC_IMPL_QUESTIONS = {
    "question_01.txt": '''# Basic Implementation Question 1: Inode Map Lookup
**Type:** UNIT_TEST
**Difficulty:** Easy
**Topics:** LFS, Inode Map, Address Translation
**Language:** C

**Task:**
In a Log-Structured File System (LFS), the inode map (imap) is a critical data structure that maps inode numbers to their current disk addresses. Unlike traditional file systems where inodes have fixed locations, LFS inodes move with each update since all writes go to the log.

Implement inode map management functions in C:

```c
#include <stdint.h>
#include <stdbool.h>
#include <stddef.h>

#define INODE_UNMAPPED -1

typedef struct {
    int32_t *entries;      /* Array: inode_num -> disk_addr (-1 = unmapped) */
    size_t max_inodes;
    size_t allocated_count;
} InodeMap;

/* Initialize the inode map with capacity for max_inodes */
void imap_init(InodeMap *imap, int32_t *storage, size_t max_inodes);

/* Look up disk address for inode_num. Returns -1 if unmapped */
int32_t imap_lookup(InodeMap *imap, int inode_num);

/* Update mapping for inode to new disk address. Returns true if successful */
bool imap_update(InodeMap *imap, int inode_num, int32_t disk_addr);

/* Allocate first free inode. Returns inode number or -1 if full */
int imap_allocate(InodeMap *imap);

/* Free an inode by setting its address to -1. Returns true if successful */
bool imap_free(InodeMap *imap, int inode_num);

/* Return count of currently allocated inodes */
size_t imap_get_allocated_count(InodeMap *imap);
```

**Test Harness:**
```c
#include <stdio.h>
#include <stdint.h>
#include <stdbool.h>
#include <stddef.h>

#define INODE_UNMAPPED -1

typedef struct {
    int32_t *entries;
    size_t max_inodes;
    size_t allocated_count;
} InodeMap;

/* Student's implementation */
__STUDENT_CODE__

int main() {
    int passed = 0;
    int32_t storage1[10];
    int32_t storage2[5];
    int32_t storage3[3];
    InodeMap imap, imap2, imap3;

    /* Test 1: Basic initialization and lookup */
    imap_init(&imap, storage1, 10);
    if (imap_lookup(&imap, 0) == -1 && imap_lookup(&imap, 5) == -1 &&
        imap_get_allocated_count(&imap) == 0) {
        printf("Test 1 (initialization): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (initialization): FAIL\\n");
    }

    /* Test 2: Update and lookup */
    if (imap_update(&imap, 0, 100) == true &&
        imap_lookup(&imap, 0) == 100 &&
        imap_update(&imap, 5, 500) == true &&
        imap_lookup(&imap, 5) == 500 &&
        imap_get_allocated_count(&imap) == 2) {
        printf("Test 2 (update/lookup): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (update/lookup): FAIL\\n");
    }

    /* Test 3: Out of range operations */
    if (imap_lookup(&imap, 15) == -1 &&
        imap_update(&imap, 15, 1500) == false &&
        imap_lookup(&imap, -1) == -1) {
        printf("Test 3 (out of range): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (out of range): FAIL\\n");
    }

    /* Test 4: Allocate inodes */
    imap_init(&imap2, storage2, 5);
    if (imap_allocate(&imap2) == 0 &&
        imap_allocate(&imap2) == 1 &&
        imap_allocate(&imap2) == 2 &&
        imap_get_allocated_count(&imap2) == 3) {
        printf("Test 4 (allocate): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (allocate): FAIL\\n");
    }

    /* Test 5: Free and reallocate */
    if (imap_free(&imap2, 1) == true &&
        imap_lookup(&imap2, 1) == -1 &&
        imap_allocate(&imap2) == 1) {
        printf("Test 5 (free/reallocate): PASS\\n");
        passed++;
    } else {
        printf("Test 5 (free/reallocate): FAIL\\n");
    }

    /* Test 6: Fill up imap */
    imap_init(&imap3, storage3, 3);
    imap_allocate(&imap3);
    imap_allocate(&imap3);
    imap_allocate(&imap3);
    if (imap_allocate(&imap3) == -1) {
        printf("Test 6 (full imap): PASS\\n");
        passed++;
    } else {
        printf("Test 6 (full imap): FAIL\\n");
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

    "question_02.txt": '''# Basic Implementation Question 2: Segment Buffer Management
**Type:** UNIT_TEST
**Difficulty:** Medium
**Topics:** LFS, Segment Buffer, Write Buffering
**Language:** C

**Task:**
In LFS, writes are buffered in memory in a segment buffer before being written to disk as a complete segment. This allows LFS to convert small random writes into large sequential writes.

Implement segment buffer management functions in C:

```c
#include <stdint.h>
#include <stdbool.h>
#include <stddef.h>
#include <string.h>

#define BLOCK_TYPE_DATA  0
#define BLOCK_TYPE_INODE 1

typedef struct {
    uint8_t *data;              /* Block data storage */
    int *summary_inode;         /* Segment summary: inode_num for each block */
    int *summary_offset;        /* Segment summary: file block offset (-1 for inodes) */
    size_t segment_size;
    size_t block_size;
    size_t blocks_per_segment;
    size_t max_data_blocks;     /* Reserve 1 for segment summary */
    size_t used_blocks;
} SegmentBuffer;

/* Initialize segment buffer */
void segbuf_init(SegmentBuffer *buf, uint8_t *data_storage, int *sum_inode,
                 int *sum_offset, size_t segment_size, size_t block_size);

/* Add data block. Returns block offset or -1 if full */
int segbuf_add_data(SegmentBuffer *buf, int inode_num, int block_offset,
                    const uint8_t *data, size_t len);

/* Add inode block. Returns block offset or -1 if full */
int segbuf_add_inode(SegmentBuffer *buf, int inode_num, const uint8_t *data, size_t len);

/* Check if segment is full */
bool segbuf_is_full(SegmentBuffer *buf);

/* Get number of used blocks */
size_t segbuf_get_used(SegmentBuffer *buf);

/* Flush and reset buffer. Returns number of blocks that were used */
size_t segbuf_flush(SegmentBuffer *buf);
```

**Test Harness:**
```c
#include <stdio.h>
#include <stdint.h>
#include <stdbool.h>
#include <stddef.h>
#include <string.h>

#define BLOCK_TYPE_DATA  0
#define BLOCK_TYPE_INODE 1

typedef struct {
    uint8_t *data;
    int *summary_inode;
    int *summary_offset;
    size_t segment_size;
    size_t block_size;
    size_t blocks_per_segment;
    size_t max_data_blocks;
    size_t used_blocks;
} SegmentBuffer;

/* Student's implementation */
__STUDENT_CODE__

int main() {
    int passed = 0;
    uint8_t data_storage[4096];
    int sum_inode[8], sum_offset[8];
    SegmentBuffer buf;

    /* Test 1: Basic initialization */
    segbuf_init(&buf, data_storage, sum_inode, sum_offset, 4096, 512);
    if (segbuf_get_used(&buf) == 0 && !segbuf_is_full(&buf)) {
        printf("Test 1 (init): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (init): FAIL\\n");
    }

    /* Test 2: Add data blocks */
    uint8_t test_data[] = "test_block_1";
    int off1 = segbuf_add_data(&buf, 1, 0, test_data, sizeof(test_data));
    int off2 = segbuf_add_data(&buf, 1, 1, test_data, sizeof(test_data));
    if (off1 == 0 && off2 == 1 && segbuf_get_used(&buf) == 2) {
        printf("Test 2 (add data): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (add data): FAIL\\n");
    }

    /* Test 3: Add inode */
    int off3 = segbuf_add_inode(&buf, 1, test_data, sizeof(test_data));
    if (off3 == 2 && segbuf_get_used(&buf) == 3) {
        printf("Test 3 (add inode): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (add inode): FAIL\\n");
    }

    /* Test 4: Fill to capacity (7 usable blocks with 8 total) */
    uint8_t data2[2048];
    int sum2_inode[4], sum2_offset[4];
    SegmentBuffer buf2;
    segbuf_init(&buf2, data2, sum2_inode, sum2_offset, 2048, 512);
    segbuf_add_data(&buf2, 1, 0, test_data, sizeof(test_data));
    segbuf_add_data(&buf2, 1, 1, test_data, sizeof(test_data));
    if (!segbuf_is_full(&buf2)) {
        segbuf_add_data(&buf2, 1, 2, test_data, sizeof(test_data));
    }
    if (segbuf_is_full(&buf2) && segbuf_add_data(&buf2, 1, 3, test_data, sizeof(test_data)) == -1) {
        printf("Test 4 (full check): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (full check): FAIL\\n");
    }

    /* Test 5: Flush clears buffer */
    size_t flushed = segbuf_flush(&buf2);
    if (flushed == 3 && segbuf_get_used(&buf2) == 0 && !segbuf_is_full(&buf2)) {
        printf("Test 5 (flush): PASS\\n");
        passed++;
    } else {
        printf("Test 5 (flush): FAIL\\n");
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

    "question_03.txt": '''# Basic Implementation Question 3: Block Liveness Check
**Type:** UNIT_TEST
**Difficulty:** Medium
**Topics:** LFS, Segment Summary, Garbage Collection
**Language:** C

**Task:**
In LFS, the segment summary block stores metadata about each block in the segment. During garbage collection, we need to determine which blocks are still "live" by checking if the current version of the file still references that block.

Implement block liveness checking functions in C:

```c
#include <stdint.h>
#include <stdbool.h>
#include <stddef.h>

#define MAX_BLOCK_POINTERS 16

typedef struct {
    int32_t block_pointers[MAX_BLOCK_POINTERS];
    int num_blocks;
} InodeData;

typedef struct {
    int32_t *imap;           /* inode_num -> disk_addr */
    InodeData *inodes;       /* disk_addr -> inode data */
    size_t imap_size;
    size_t inodes_size;
    size_t blocks_per_segment;
} LivenessChecker;

/* Initialize liveness checker */
void liveness_init(LivenessChecker *lc, int32_t *imap, size_t imap_size,
                   InodeData *inodes, size_t inodes_size, size_t blocks_per_seg);

/* Get disk address from segment and offset */
int32_t liveness_get_disk_addr(LivenessChecker *lc, int segment, int offset);

/* Check if block is live. entry_inode=-1 for inode blocks, else file block offset */
bool liveness_is_live(LivenessChecker *lc, int segment, int offset,
                      int entry_inode, int entry_block_offset);

/* Count live blocks in segment given summary (array of inode,offset pairs) */
int liveness_count_live(LivenessChecker *lc, int segment, int *summary_inodes,
                        int *summary_offsets, int num_entries);

/* Calculate segment utilization (0.0 to 1.0) */
double liveness_utilization(LivenessChecker *lc, int segment, int *summary_inodes,
                            int *summary_offsets, int num_entries);
```

**Test Harness:**
```c
#include <stdio.h>
#include <stdint.h>
#include <stdbool.h>
#include <stddef.h>
#include <math.h>

#define MAX_BLOCK_POINTERS 16

typedef struct {
    int32_t block_pointers[MAX_BLOCK_POINTERS];
    int num_blocks;
} InodeData;

typedef struct {
    int32_t *imap;
    InodeData *inodes;
    size_t imap_size;
    size_t inodes_size;
    size_t blocks_per_segment;
} LivenessChecker;

/* Student's implementation */
__STUDENT_CODE__

int main() {
    int passed = 0;

    /* Setup: imap and inodes */
    int32_t imap[10] = {-1, 5, 12, -1, -1, -1, -1, -1, -1, -1};
    imap[1] = 5;   /* Inode 1 at addr 5 */
    imap[2] = 12;  /* Inode 2 at addr 12 */

    InodeData inodes[20];
    memset(inodes, -1, sizeof(inodes));
    inodes[5].num_blocks = 3;
    inodes[5].block_pointers[0] = 0;
    inodes[5].block_pointers[1] = 1;
    inodes[5].block_pointers[2] = 2;
    inodes[12].num_blocks = 2;
    inodes[12].block_pointers[0] = 8;
    inodes[12].block_pointers[1] = 9;

    LivenessChecker lc;
    liveness_init(&lc, imap, 10, inodes, 20, 8);

    /* Test 1: Live data block */
    if (liveness_is_live(&lc, 0, 0, 1, 0) == true) {
        printf("Test 1 (live data block): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (live data block): FAIL\\n");
    }

    /* Test 2: Dead data block (old version) */
    if (liveness_is_live(&lc, 0, 3, 1, 0) == false) {
        printf("Test 2 (dead data block): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (dead data block): FAIL\\n");
    }

    /* Test 3: Live inode block */
    if (liveness_is_live(&lc, 0, 5, 1, -1) == true) {
        printf("Test 3 (live inode): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (live inode): FAIL\\n");
    }

    /* Test 4: Dead inode block */
    if (liveness_is_live(&lc, 0, 6, 1, -1) == false) {
        printf("Test 4 (dead inode): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (dead inode): FAIL\\n");
    }

    /* Test 5: Count live blocks */
    int sum_inodes[] = {1, 1, 1, 1, 99, 1, 1};
    int sum_offsets[] = {0, 1, 2, 0, 0, -1, -1};
    int live_count = liveness_count_live(&lc, 0, sum_inodes, sum_offsets, 7);
    if (live_count == 4) {  /* blocks 0,1,2 live data + block 5 live inode */
        printf("Test 5 (count live): PASS\\n");
        passed++;
    } else {
        printf("Test 5 (count live): FAIL (got %d)\\n", live_count);
    }

    /* Test 6: Utilization calculation */
    double util = liveness_utilization(&lc, 0, sum_inodes, sum_offsets, 7);
    if (fabs(util - (4.0/7.0)) < 0.01) {
        printf("Test 6 (utilization): PASS\\n");
        passed++;
    } else {
        printf("Test 6 (utilization): FAIL (got %.2f)\\n", util);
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

    "question_04.txt": '''# Basic Implementation Question 4: Checkpoint Region Management
**Type:** UNIT_TEST
**Difficulty:** Medium
**Topics:** LFS, Checkpoint Region, Recovery
**Language:** C

**Task:**
In LFS, the Checkpoint Region (CR) is stored at a fixed location on disk and contains pointers to the inode map pieces. The CR is updated periodically and enables file system recovery.

Implement checkpoint region management functions in C:

```c
#include <stdint.h>
#include <stdbool.h>
#include <stddef.h>

#define MAX_IMAP_PIECES 32

typedef struct {
    uint32_t timestamp;
    uint32_t log_end;
    int32_t imap_addrs[MAX_IMAP_PIECES];
    int num_pieces;
    bool is_valid;
} CheckpointRegion;

/* Initialize empty checkpoint region */
void cr_init(CheckpointRegion *cr);

/* Parse checkpoint data. Returns true if valid */
bool cr_parse(CheckpointRegion *cr, uint32_t timestamp, int32_t *imap_addrs,
              int num_pieces, uint32_t log_end);

/* Get timestamp */
uint32_t cr_get_timestamp(CheckpointRegion *cr);

/* Get log end position */
uint32_t cr_get_log_end(CheckpointRegion *cr);

/* Get imap piece address by index. Returns -1 if invalid */
int32_t cr_get_imap_addr(CheckpointRegion *cr, int piece_idx);

/* Get number of imap pieces */
int cr_get_num_pieces(CheckpointRegion *cr);

/* Validate checkpoint (all pieces have valid addresses) */
bool cr_validate(CheckpointRegion *cr);
```

**Test Harness:**
```c
#include <stdio.h>
#include <stdint.h>
#include <stdbool.h>
#include <stddef.h>

#define MAX_IMAP_PIECES 32

typedef struct {
    uint32_t timestamp;
    uint32_t log_end;
    int32_t imap_addrs[MAX_IMAP_PIECES];
    int num_pieces;
    bool is_valid;
} CheckpointRegion;

/* Student's implementation */
__STUDENT_CODE__

int main() {
    int passed = 0;
    CheckpointRegion cr;

    /* Test 1: Initialize and parse valid CR */
    cr_init(&cr);
    int32_t addrs[] = {100, 200, 300};
    if (cr_parse(&cr, 1000, addrs, 3, 500) == true) {
        printf("Test 1 (parse valid): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (parse valid): FAIL\\n");
    }

    /* Test 2: Get timestamp and log_end */
    if (cr_get_timestamp(&cr) == 1000 && cr_get_log_end(&cr) == 500) {
        printf("Test 2 (get values): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (get values): FAIL\\n");
    }

    /* Test 3: Get imap addresses */
    if (cr_get_imap_addr(&cr, 0) == 100 &&
        cr_get_imap_addr(&cr, 1) == 200 &&
        cr_get_imap_addr(&cr, 2) == 300 &&
        cr_get_num_pieces(&cr) == 3) {
        printf("Test 3 (imap addrs): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (imap addrs): FAIL\\n");
    }

    /* Test 4: Invalid index returns -1 */
    if (cr_get_imap_addr(&cr, 10) == -1 && cr_get_imap_addr(&cr, -1) == -1) {
        printf("Test 4 (invalid index): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (invalid index): FAIL\\n");
    }

    /* Test 5: Validate checkpoint */
    if (cr_validate(&cr) == true) {
        printf("Test 5 (validate): PASS\\n");
        passed++;
    } else {
        printf("Test 5 (validate): FAIL\\n");
    }

    /* Test 6: Empty CR is invalid */
    CheckpointRegion cr2;
    cr_init(&cr2);
    if (cr_validate(&cr2) == false) {
        printf("Test 6 (empty invalid): PASS\\n");
        passed++;
    } else {
        printf("Test 6 (empty invalid): FAIL\\n");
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

    "question_05.txt": '''# Basic Implementation Question 5: Segment Cleaner
**Type:** UNIT_TEST
**Difficulty:** Hard
**Topics:** LFS, Garbage Collection, Segment Cleaning
**Language:** C

**Task:**
LFS requires garbage collection (segment cleaning) to reclaim space from segments containing dead blocks. Implement a segment cleaner that selects segments based on cost-benefit analysis.

```c
#include <stdint.h>
#include <stdbool.h>
#include <stddef.h>

#define MAX_SEGMENTS 64

typedef struct {
    double utilization;
    uint32_t age;
    bool is_valid;
} SegmentInfo;

typedef struct {
    SegmentInfo segments[MAX_SEGMENTS];
    size_t num_segments;
    size_t blocks_per_segment;
} SegmentCleaner;

/* Initialize cleaner */
void cleaner_init(SegmentCleaner *sc, size_t num_segments, size_t blocks_per_seg);

/* Update segment info */
void cleaner_update_segment(SegmentCleaner *sc, int seg_num, double util, uint32_t age);

/* Calculate cleaning cost-benefit: (1-u)*age/(1+u) */
double cleaner_calc_benefit(SegmentCleaner *sc, int seg_num);

/* Select best segment to clean (highest benefit, util < threshold) */
int cleaner_select_segment(SegmentCleaner *sc, double util_threshold);

/* Mark segment as cleaned (reset) */
void cleaner_mark_cleaned(SegmentCleaner *sc, int seg_num);

/* Get average utilization */
double cleaner_avg_utilization(SegmentCleaner *sc);
```

**Test Harness:**
```c
#include <stdio.h>
#include <stdint.h>
#include <stdbool.h>
#include <stddef.h>
#include <math.h>

#define MAX_SEGMENTS 64

typedef struct {
    double utilization;
    uint32_t age;
    bool is_valid;
} SegmentInfo;

typedef struct {
    SegmentInfo segments[MAX_SEGMENTS];
    size_t num_segments;
    size_t blocks_per_segment;
} SegmentCleaner;

/* Student's implementation */
__STUDENT_CODE__

int main() {
    int passed = 0;
    SegmentCleaner sc;

    /* Test 1: Initialize and update */
    cleaner_init(&sc, 10, 8);
    cleaner_update_segment(&sc, 0, 0.5, 10);
    cleaner_update_segment(&sc, 1, 0.3, 20);
    cleaner_update_segment(&sc, 2, 0.8, 30);
    printf("Test 1 (init/update): PASS\\n");
    passed++;

    /* Test 2: Calculate benefit */
    /* Seg 0: (1-0.5)*10/(1+0.5) = 0.5*10/1.5 = 3.33 */
    double b0 = cleaner_calc_benefit(&sc, 0);
    /* Seg 1: (1-0.3)*20/(1+0.3) = 0.7*20/1.3 = 10.77 */
    double b1 = cleaner_calc_benefit(&sc, 1);
    if (fabs(b0 - 3.33) < 0.1 && fabs(b1 - 10.77) < 0.1) {
        printf("Test 2 (calc benefit): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (calc benefit): FAIL (b0=%.2f, b1=%.2f)\\n", b0, b1);
    }

    /* Test 3: Select best segment */
    int best = cleaner_select_segment(&sc, 1.0);
    if (best == 1) {  /* Segment 1 has highest benefit */
        printf("Test 3 (select best): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (select best): FAIL (got %d)\\n", best);
    }

    /* Test 4: Select with threshold */
    int best_thresh = cleaner_select_segment(&sc, 0.4);
    if (best_thresh == 1) {  /* Only seg 1 below 0.4 */
        printf("Test 4 (with threshold): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (with threshold): FAIL\\n");
    }

    /* Test 5: Full segment (util=1.0) has 0 benefit */
    cleaner_update_segment(&sc, 3, 1.0, 100);
    if (fabs(cleaner_calc_benefit(&sc, 3)) < 0.01) {
        printf("Test 5 (full segment): PASS\\n");
        passed++;
    } else {
        printf("Test 5 (full segment): FAIL\\n");
    }

    /* Test 6: Mark cleaned resets segment */
    cleaner_mark_cleaned(&sc, 1);
    double util_after = sc.segments[1].utilization;
    if (util_after == 0.0) {
        printf("Test 6 (mark cleaned): PASS\\n");
        passed++;
    } else {
        printf("Test 6 (mark cleaned): FAIL\\n");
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

    "question_06.txt": '''# Basic Implementation Question 6: Segment Summary Block
**Type:** UNIT_TEST
**Difficulty:** Easy
**Topics:** LFS, Segment Summary, Metadata
**Language:** C

**Task:**
The segment summary block describes the contents of each block in the segment. Each entry indicates which file (inode number) owns the block and which logical block within the file it represents.

```c
#include <stdint.h>
#include <stdbool.h>
#include <stddef.h>

#define BLOCK_TYPE_DATA  0
#define BLOCK_TYPE_INODE 1
#define BLOCK_TYPE_IMAP  2

typedef struct {
    int32_t inode_num;
    int32_t block_offset;  /* -1 for inode blocks */
    uint8_t block_type;
} SummaryEntry;

typedef struct {
    SummaryEntry *entries;
    size_t capacity;
    size_t count;
    int segment_num;
} SegmentSummary;

/* Initialize segment summary */
void summary_init(SegmentSummary *ss, SummaryEntry *storage, size_t capacity, int seg_num);

/* Add entry. Returns true if successful */
bool summary_add(SegmentSummary *ss, int32_t inode, int32_t offset, uint8_t type);

/* Get entry by block offset. Returns NULL if not found */
SummaryEntry* summary_get(SegmentSummary *ss, int block_offset);

/* Get all blocks for an inode. Returns count, fills block_offsets array */
int summary_get_inode_blocks(SegmentSummary *ss, int32_t inode, int *block_offsets, int max_results);

/* Get entry count */
size_t summary_count(SegmentSummary *ss);
```

**Test Harness:**
```c
#include <stdio.h>
#include <stdint.h>
#include <stdbool.h>
#include <stddef.h>

#define BLOCK_TYPE_DATA  0
#define BLOCK_TYPE_INODE 1
#define BLOCK_TYPE_IMAP  2

typedef struct {
    int32_t inode_num;
    int32_t block_offset;
    uint8_t block_type;
} SummaryEntry;

typedef struct {
    SummaryEntry *entries;
    size_t capacity;
    size_t count;
    int segment_num;
} SegmentSummary;

/* Student's implementation */
__STUDENT_CODE__

int main() {
    int passed = 0;
    SummaryEntry storage[8];
    SegmentSummary ss;

    /* Test 1: Initialize and add entries */
    summary_init(&ss, storage, 8, 0);
    if (summary_add(&ss, 1, 0, BLOCK_TYPE_DATA) &&
        summary_add(&ss, 1, 1, BLOCK_TYPE_DATA) &&
        summary_add(&ss, 1, -1, BLOCK_TYPE_INODE)) {
        printf("Test 1 (init/add): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (init/add): FAIL\\n");
    }

    /* Test 2: Get entry */
    SummaryEntry *e = summary_get(&ss, 0);
    if (e != NULL && e->inode_num == 1 && e->block_offset == 0 &&
        e->block_type == BLOCK_TYPE_DATA) {
        printf("Test 2 (get entry): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (get entry): FAIL\\n");
    }

    /* Test 3: Get non-existent */
    if (summary_get(&ss, 10) == NULL) {
        printf("Test 3 (not found): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (not found): FAIL\\n");
    }

    /* Test 4: Count entries */
    if (summary_count(&ss) == 3) {
        printf("Test 4 (count): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (count): FAIL\\n");
    }

    /* Test 5: Get blocks for inode */
    int blocks[10];
    int num = summary_get_inode_blocks(&ss, 1, blocks, 10);
    if (num == 3) {
        printf("Test 5 (inode blocks): PASS\\n");
        passed++;
    } else {
        printf("Test 5 (inode blocks): FAIL (got %d)\\n", num);
    }

    /* Test 6: Multiple inodes */
    summary_add(&ss, 2, 0, BLOCK_TYPE_DATA);
    summary_add(&ss, 2, 1, BLOCK_TYPE_DATA);
    int blocks2[10];
    if (summary_get_inode_blocks(&ss, 2, blocks2, 10) == 2 &&
        summary_get_inode_blocks(&ss, 99, blocks2, 10) == 0) {
        printf("Test 6 (multi inode): PASS\\n");
        passed++;
    } else {
        printf("Test 6 (multi inode): FAIL\\n");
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

    "question_07.txt": '''# Basic Implementation Question 7: File Read Path
**Type:** UNIT_TEST
**Difficulty:** Medium
**Topics:** LFS, File Read, Address Translation
**Language:** C

**Task:**
In LFS, reading a file requires: CR -> imap -> inode -> data blocks. Implement the LFS read path.

```c
#include <stdint.h>
#include <stdbool.h>
#include <stddef.h>
#include <string.h>

#define BLOCK_SIZE 512
#define MAX_BLOCKS 16

typedef struct {
    uint32_t size;
    uint32_t num_blocks;
    int32_t block_pointers[MAX_BLOCKS];
} Inode;

typedef struct {
    int32_t imap_addr;
    uint32_t log_end;
} CRData;

typedef struct {
    uint8_t *disk;          /* Simulated disk storage */
    size_t disk_size;
    int32_t *imap;          /* inode -> disk_addr */
    size_t imap_size;
    CRData cr;
} LFSReader;

/* Initialize reader */
void reader_init(LFSReader *r, uint8_t *disk, size_t disk_size,
                 int32_t *imap, size_t imap_size);

/* Set checkpoint region data */
void reader_set_cr(LFSReader *r, int32_t imap_addr, uint32_t log_end);

/* Read inode by number. Returns NULL if not found */
Inode* reader_read_inode(LFSReader *r, int inode_num, Inode *out);

/* Read file data. Returns bytes read */
size_t reader_read_file(LFSReader *r, int inode_num, uint8_t *buf, size_t buf_size);

/* Get file size. Returns -1 if not found */
int32_t reader_get_file_size(LFSReader *r, int inode_num);
```

**Test Harness:**
```c
#include <stdio.h>
#include <stdint.h>
#include <stdbool.h>
#include <stddef.h>
#include <string.h>

#define BLOCK_SIZE 512
#define MAX_BLOCKS 16

typedef struct {
    uint32_t size;
    uint32_t num_blocks;
    int32_t block_pointers[MAX_BLOCKS];
} Inode;

typedef struct {
    int32_t imap_addr;
    uint32_t log_end;
} CRData;

typedef struct {
    uint8_t *disk;
    size_t disk_size;
    int32_t *imap;
    size_t imap_size;
    CRData cr;
} LFSReader;

/* Student's implementation */
__STUDENT_CODE__

int main() {
    int passed = 0;

    /* Setup disk with test data */
    uint8_t disk[4096];
    memset(disk, 0, sizeof(disk));

    /* Place inode at block 1 (offset 512) */
    Inode *inode1 = (Inode*)(disk + 512);
    inode1->size = 100;
    inode1->num_blocks = 1;
    inode1->block_pointers[0] = 2;  /* Data at block 2 */

    /* Place data at block 2 (offset 1024) */
    memset(disk + 1024, 'A', 512);

    int32_t imap[10];
    memset(imap, -1, sizeof(imap));
    imap[1] = 1;  /* Inode 1 at block 1 */

    LFSReader r;
    reader_init(&r, disk, sizeof(disk), imap, 10);
    reader_set_cr(&r, 0, 100);

    /* Test 1: Read inode */
    Inode out;
    if (reader_read_inode(&r, 1, &out) != NULL && out.size == 100) {
        printf("Test 1 (read inode): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (read inode): FAIL\\n");
    }

    /* Test 2: Get file size */
    if (reader_get_file_size(&r, 1) == 100) {
        printf("Test 2 (file size): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (file size): FAIL\\n");
    }

    /* Test 3: Read file data */
    uint8_t buf[200];
    size_t bytes = reader_read_file(&r, 1, buf, 200);
    if (bytes == 100 && buf[0] == 'A') {
        printf("Test 3 (read file): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (read file): FAIL\\n");
    }

    /* Test 4: Non-existent file */
    if (reader_get_file_size(&r, 99) == -1) {
        printf("Test 4 (not found): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (not found): FAIL\\n");
    }

    /* Test 5: Read inode of non-existent */
    if (reader_read_inode(&r, 99, &out) == NULL) {
        printf("Test 5 (inode not found): PASS\\n");
        passed++;
    } else {
        printf("Test 5 (inode not found): FAIL\\n");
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

    "question_08.txt": '''# Basic Implementation Question 8: Versioned Inode Map
**Type:** UNIT_TEST
**Difficulty:** Medium
**Topics:** LFS, Version Numbers, Garbage Collection
**Language:** C

**Task:**
Version numbers enable quick block liveness checks during GC. Implement a versioned inode map.

```c
#include <stdint.h>
#include <stdbool.h>
#include <stddef.h>

typedef struct {
    int32_t addr;
    uint32_t version;
} InodeEntry;

typedef struct {
    InodeEntry *entries;
    size_t max_inodes;
} VersionedImap;

/* Initialize versioned imap */
void vimap_init(VersionedImap *vim, InodeEntry *storage, size_t max_inodes);

/* Allocate inode. Returns (inode_num, version) via out params. Returns inode_num or -1 */
int vimap_allocate(VersionedImap *vim, uint32_t *version_out);

/* Update inode address, increment version. Returns new version or 0 on error */
uint32_t vimap_update(VersionedImap *vim, int inode_num, int32_t new_addr);

/* Get inode info. Returns addr via out param, returns version or 0 if invalid */
uint32_t vimap_get_info(VersionedImap *vim, int inode_num, int32_t *addr_out);

/* Free inode (set addr to -1, keep version) */
bool vimap_free(VersionedImap *vim, int inode_num);

/* Check if version is current */
bool vimap_is_version_current(VersionedImap *vim, int inode_num, uint32_t version);

/* Check block liveness. Returns: 0=LIVE, 1=DEAD_VERSION, 2=DEAD_DELETED */
int vimap_check_liveness(VersionedImap *vim, int inode_num, uint32_t version, int32_t block_addr);
```

**Test Harness:**
```c
#include <stdio.h>
#include <stdint.h>
#include <stdbool.h>
#include <stddef.h>

typedef struct {
    int32_t addr;
    uint32_t version;
} InodeEntry;

typedef struct {
    InodeEntry *entries;
    size_t max_inodes;
} VersionedImap;

/* Student's implementation */
__STUDENT_CODE__

int main() {
    int passed = 0;
    InodeEntry storage[10];
    VersionedImap vim;

    /* Test 1: Allocate inode */
    vimap_init(&vim, storage, 10);
    uint32_t ver;
    int inum = vimap_allocate(&vim, &ver);
    if (inum == 0 && ver == 1) {
        printf("Test 1 (allocate): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (allocate): FAIL\\n");
    }

    /* Test 2: Update increments version */
    uint32_t new_ver = vimap_update(&vim, 0, 100);
    if (new_ver == 2) {
        printf("Test 2 (update version): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (update version): FAIL\\n");
    }

    /* Test 3: Get info */
    int32_t addr;
    uint32_t v = vimap_get_info(&vim, 0, &addr);
    if (addr == 100 && v == 2) {
        printf("Test 3 (get info): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (get info): FAIL\\n");
    }

    /* Test 4: Version check */
    if (vimap_is_version_current(&vim, 0, 2) == true &&
        vimap_is_version_current(&vim, 0, 1) == false) {
        printf("Test 4 (version check): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (version check): FAIL\\n");
    }

    /* Test 5: Free keeps version */
    vimap_free(&vim, 0);
    v = vimap_get_info(&vim, 0, &addr);
    if (addr == -1 && v == 2) {
        printf("Test 5 (free keeps version): PASS\\n");
        passed++;
    } else {
        printf("Test 5 (free keeps version): FAIL\\n");
    }

    /* Test 6: Liveness check */
    vimap_init(&vim, storage, 10);
    vimap_allocate(&vim, &ver);
    vimap_update(&vim, 0, 200);
    int live = vimap_check_liveness(&vim, 0, 2, 200);
    int dead_ver = vimap_check_liveness(&vim, 0, 1, 200);
    if (live == 0 && dead_ver == 1) {
        printf("Test 6 (liveness): PASS\\n");
        passed++;
    } else {
        printf("Test 6 (liveness): FAIL\\n");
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

    "question_09.txt": '''# Basic Implementation Question 9: Write Buffer with Threshold
**Type:** UNIT_TEST
**Difficulty:** Medium
**Topics:** LFS, Write Buffering, Segment Management
**Language:** C

**Task:**
LFS buffers writes until enough data accumulates to write a full segment. Implement a write buffer with flush threshold.

```c
#include <stdint.h>
#include <stdbool.h>
#include <stddef.h>
#include <string.h>

#define MAX_PENDING_BLOCKS 64

typedef struct {
    int inode_num;
    int block_num;
    bool is_inode;
    bool valid;
} PendingWrite;

typedef struct {
    PendingWrite pending[MAX_PENDING_BLOCKS];
    size_t segment_size;
    size_t block_size;
    size_t max_blocks;
    size_t pending_count;
    double flush_threshold;
} WriteBuffer;

/* Initialize write buffer */
void wbuf_init(WriteBuffer *wb, size_t segment_size, size_t block_size, double threshold);

/* Buffer a data write. Returns true if buffered */
bool wbuf_add_data(WriteBuffer *wb, int inode_num, int block_num);

/* Buffer an inode write. Returns true if buffered */
bool wbuf_add_inode(WriteBuffer *wb, int inode_num);

/* Check if flush threshold reached */
bool wbuf_needs_flush(WriteBuffer *wb);

/* Get number of pending blocks */
size_t wbuf_get_pending(WriteBuffer *wb);

/* Get buffer utilization (0.0 to 1.0) */
double wbuf_get_utilization(WriteBuffer *wb);

/* Flush buffer (clear all pending). Returns count flushed */
size_t wbuf_flush(WriteBuffer *wb);

/* Cancel writes for inode. Returns count cancelled */
int wbuf_cancel_inode(WriteBuffer *wb, int inode_num);
```

**Test Harness:**
```c
#include <stdio.h>
#include <stdint.h>
#include <stdbool.h>
#include <stddef.h>
#include <string.h>
#include <math.h>

#define MAX_PENDING_BLOCKS 64

typedef struct {
    int inode_num;
    int block_num;
    bool is_inode;
    bool valid;
} PendingWrite;

typedef struct {
    PendingWrite pending[MAX_PENDING_BLOCKS];
    size_t segment_size;
    size_t block_size;
    size_t max_blocks;
    size_t pending_count;
    double flush_threshold;
} WriteBuffer;

/* Student's implementation */
__STUDENT_CODE__

int main() {
    int passed = 0;
    WriteBuffer wb;

    /* Test 1: Initialize (4096 seg, 512 block = 8 blocks, 7 usable, 0.8 threshold) */
    wbuf_init(&wb, 4096, 512, 0.8);
    if (wbuf_get_pending(&wb) == 0 && !wbuf_needs_flush(&wb)) {
        printf("Test 1 (init): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (init): FAIL\\n");
    }

    /* Test 2: Add data writes */
    wbuf_add_data(&wb, 1, 0);
    wbuf_add_data(&wb, 1, 1);
    if (wbuf_get_pending(&wb) == 2) {
        printf("Test 2 (add data): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (add data): FAIL\\n");
    }

    /* Test 3: Add inode */
    wbuf_add_inode(&wb, 1);
    if (wbuf_get_pending(&wb) == 3) {
        printf("Test 3 (add inode): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (add inode): FAIL\\n");
    }

    /* Test 4: Check utilization */
    double util = wbuf_get_utilization(&wb);
    if (fabs(util - 3.0/7.0) < 0.05) {
        printf("Test 4 (utilization): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (utilization): FAIL (%.2f)\\n", util);
    }

    /* Test 5: Threshold triggering (2048 seg = 4 blocks, 3 usable, 0.8 = 2.4) */
    WriteBuffer wb2;
    wbuf_init(&wb2, 2048, 512, 0.8);
    wbuf_add_data(&wb2, 1, 0);
    wbuf_add_data(&wb2, 1, 1);
    bool before = wbuf_needs_flush(&wb2);
    wbuf_add_data(&wb2, 1, 2);
    bool after = wbuf_needs_flush(&wb2);
    if (!before && after) {
        printf("Test 5 (threshold): PASS\\n");
        passed++;
    } else {
        printf("Test 5 (threshold): FAIL\\n");
    }

    /* Test 6: Cancel writes */
    WriteBuffer wb3;
    wbuf_init(&wb3, 4096, 512, 0.8);
    wbuf_add_data(&wb3, 1, 0);
    wbuf_add_data(&wb3, 2, 0);
    wbuf_add_inode(&wb3, 1);
    int cancelled = wbuf_cancel_inode(&wb3, 1);
    if (cancelled == 2 && wbuf_get_pending(&wb3) == 1) {
        printf("Test 6 (cancel): PASS\\n");
        passed++;
    } else {
        printf("Test 6 (cancel): FAIL\\n");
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

    "question_10.txt": '''# Basic Implementation Question 10: LFS Efficiency Calculator
**Type:** UNIT_TEST
**Difficulty:** Easy
**Topics:** LFS, Write Efficiency, Performance Analysis
**Language:** C

**Task:**
Calculate LFS write efficiency metrics based on disk utilization.

```c
#include <stdint.h>
#include <stdbool.h>
#include <stddef.h>
#include <math.h>

typedef struct {
    size_t segment_size;
    size_t block_size;
    double disk_bandwidth_mbps;
} LFSEfficiency;

/* Initialize calculator */
void eff_init(LFSEfficiency *e, size_t seg_size, size_t blk_size, double bw_mbps);

/* Calculate write cost: 2 / (1 - utilization) */
double eff_write_cost(LFSEfficiency *e, double utilization);

/* Calculate effective bandwidth given utilization */
double eff_bandwidth(LFSEfficiency *e, double utilization);

/* Calculate cleaning overhead: (1+live_ratio)/(1-live_ratio) */
double eff_cleaning_overhead(double live_ratio);

/* Calculate segment write time in milliseconds */
double eff_segment_time_ms(LFSEfficiency *e, int num_blocks);

/* Calculate optimal utilization for target bandwidth ratio */
double eff_optimal_utilization(double target_bw_ratio);
```

**Test Harness:**
```c
#include <stdio.h>
#include <stdint.h>
#include <stdbool.h>
#include <stddef.h>
#include <math.h>

typedef struct {
    size_t segment_size;
    size_t block_size;
    double disk_bandwidth_mbps;
} LFSEfficiency;

/* Student's implementation */
__STUDENT_CODE__

int main() {
    int passed = 0;
    LFSEfficiency e;

    /* Test 1: Write cost at 0% utilization = 2 */
    eff_init(&e, 1024*1024, 4096, 100);
    if (fabs(eff_write_cost(&e, 0.0) - 2.0) < 0.01) {
        printf("Test 1 (cost at 0%%): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (cost at 0%%): FAIL\\n");
    }

    /* Test 2: Write cost at 50% = 4 */
    if (fabs(eff_write_cost(&e, 0.5) - 4.0) < 0.01) {
        printf("Test 2 (cost at 50%%): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (cost at 50%%): FAIL\\n");
    }

    /* Test 3: Effective bandwidth at 0% = 50 MB/s */
    if (fabs(eff_bandwidth(&e, 0.0) - 50.0) < 0.1) {
        printf("Test 3 (bw at 0%%): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (bw at 0%%): FAIL\\n");
    }

    /* Test 4: Cleaning overhead at 50% live = 3 */
    if (fabs(eff_cleaning_overhead(0.5) - 3.0) < 0.01) {
        printf("Test 4 (cleaning overhead): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (cleaning overhead): FAIL\\n");
    }

    /* Test 5: Segment write time (256 blocks * 4KB = 1MB at 100MB/s = 10ms) */
    if (fabs(eff_segment_time_ms(&e, 256) - 10.0) < 0.1) {
        printf("Test 5 (segment time): PASS\\n");
        passed++;
    } else {
        printf("Test 5 (segment time): FAIL\\n");
    }

    /* Test 6: Optimal utilization for 25% bw ratio = 0.5 */
    if (fabs(eff_optimal_utilization(0.25) - 0.5) < 0.01) {
        printf("Test 6 (optimal util): PASS\\n");
        passed++;
    } else {
        printf("Test 6 (optimal util): FAIL\\n");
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

    "question_11.txt": '''# Basic Implementation Question 11: Roll Forward Recovery
**Type:** UNIT_TEST
**Difficulty:** Hard
**Topics:** LFS, Crash Recovery, Roll Forward
**Language:** C

**Task:**
LFS uses roll-forward recovery to recover data written after the last checkpoint. Implement recovery functions.

```c
#include <stdint.h>
#include <stdbool.h>
#include <stddef.h>
#include <string.h>

#define SEGMENT_MAGIC 0x4C465330  /* "LFS0" */

typedef struct {
    uint32_t magic;
    uint32_t seq_num;
    uint32_t checksum;
    uint32_t num_blocks;
} SegmentHeader;

typedef struct {
    size_t segment_size;
    size_t block_size;
    size_t header_size;
} RecoveryContext;

/* Initialize recovery context */
void recovery_init(RecoveryContext *rc, size_t seg_size, size_t blk_size);

/* Calculate checksum (sum of bytes mod 2^32) */
uint32_t recovery_checksum(const uint8_t *data, size_t len);

/* Validate segment header. Returns true if valid */
bool recovery_validate_segment(RecoveryContext *rc, const uint8_t *segment,
                               uint32_t expected_seq);

/* Create valid segment header */
void recovery_create_header(SegmentHeader *hdr, uint32_t seq, uint32_t checksum, uint32_t blocks);

/* Extract header from segment data */
bool recovery_parse_header(const uint8_t *segment, SegmentHeader *hdr);
```

**Test Harness:**
```c
#include <stdio.h>
#include <stdint.h>
#include <stdbool.h>
#include <stddef.h>
#include <string.h>

#define SEGMENT_MAGIC 0x4C465330

typedef struct {
    uint32_t magic;
    uint32_t seq_num;
    uint32_t checksum;
    uint32_t num_blocks;
} SegmentHeader;

typedef struct {
    size_t segment_size;
    size_t block_size;
    size_t header_size;
} RecoveryContext;

/* Student's implementation */
__STUDENT_CODE__

int main() {
    int passed = 0;
    RecoveryContext rc;
    recovery_init(&rc, 4096, 512);

    /* Test 1: Checksum calculation */
    uint8_t data[] = {1, 2, 3, 4};
    if (recovery_checksum(data, 4) == 10) {
        printf("Test 1 (checksum): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (checksum): FAIL\\n");
    }

    /* Test 2: Create header */
    SegmentHeader hdr;
    recovery_create_header(&hdr, 5, 1000, 3);
    if (hdr.magic == SEGMENT_MAGIC && hdr.seq_num == 5 &&
        hdr.checksum == 1000 && hdr.num_blocks == 3) {
        printf("Test 2 (create header): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (create header): FAIL\\n");
    }

    /* Test 3: Validate valid segment */
    uint8_t segment[4096];
    memset(segment, 0x10, sizeof(segment));
    uint32_t data_checksum = recovery_checksum(segment + 16, 3 * 512);
    SegmentHeader *seg_hdr = (SegmentHeader*)segment;
    seg_hdr->magic = SEGMENT_MAGIC;
    seg_hdr->seq_num = 1;
    seg_hdr->checksum = data_checksum;
    seg_hdr->num_blocks = 3;
    if (recovery_validate_segment(&rc, segment, 1)) {
        printf("Test 3 (validate valid): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (validate valid): FAIL\\n");
    }

    /* Test 4: Invalid magic */
    seg_hdr->magic = 0xBAD;
    if (!recovery_validate_segment(&rc, segment, 1)) {
        printf("Test 4 (bad magic): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (bad magic): FAIL\\n");
    }

    /* Test 5: Wrong sequence */
    seg_hdr->magic = SEGMENT_MAGIC;
    if (!recovery_validate_segment(&rc, segment, 2)) {
        printf("Test 5 (wrong seq): PASS\\n");
        passed++;
    } else {
        printf("Test 5 (wrong seq): FAIL\\n");
    }

    /* Test 6: Parse header */
    seg_hdr->magic = SEGMENT_MAGIC;
    seg_hdr->seq_num = 10;
    SegmentHeader parsed;
    if (recovery_parse_header(segment, &parsed) && parsed.seq_num == 10) {
        printf("Test 6 (parse header): PASS\\n");
        passed++;
    } else {
        printf("Test 6 (parse header): FAIL\\n");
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

    "question_12.txt": '''# Basic Implementation Question 12: LFS Directory Entry Management
**Type:** UNIT_TEST
**Difficulty:** Medium
**Topics:** LFS, Directory Management, File Naming
**Language:** C

**Task:**
In LFS, directories are regular files containing directory entries. Implement directory management.

```c
#include <stdint.h>
#include <stdbool.h>
#include <stddef.h>
#include <string.h>

#define MAX_NAME_LEN 255
#define MAX_ENTRIES 32

typedef struct {
    char name[MAX_NAME_LEN + 1];
    int32_t inode_num;
    bool valid;
} DirEntry;

typedef struct {
    DirEntry entries[MAX_ENTRIES];
    int32_t dir_inode;
    size_t count;
} LFSDirectory;

/* Initialize directory */
void dir_init(LFSDirectory *dir, int32_t inode_num);

/* Add entry. Returns true if successful */
bool dir_add(LFSDirectory *dir, const char *name, int32_t inode);

/* Remove entry. Returns removed inode or -1 */
int32_t dir_remove(LFSDirectory *dir, const char *name);

/* Lookup entry. Returns inode or -1 */
int32_t dir_lookup(LFSDirectory *dir, const char *name);

/* Rename entry. Returns true if successful */
bool dir_rename(LFSDirectory *dir, const char *old_name, const char *new_name);

/* Get entry count */
size_t dir_count(LFSDirectory *dir);

/* Check if empty */
bool dir_is_empty(LFSDirectory *dir);
```

**Test Harness:**
```c
#include <stdio.h>
#include <stdint.h>
#include <stdbool.h>
#include <stddef.h>
#include <string.h>

#define MAX_NAME_LEN 255
#define MAX_ENTRIES 32

typedef struct {
    char name[MAX_NAME_LEN + 1];
    int32_t inode_num;
    bool valid;
} DirEntry;

typedef struct {
    DirEntry entries[MAX_ENTRIES];
    int32_t dir_inode;
    size_t count;
} LFSDirectory;

/* Student's implementation */
__STUDENT_CODE__

int main() {
    int passed = 0;
    LFSDirectory dir;

    /* Test 1: Add and lookup */
    dir_init(&dir, 2);
    if (dir_add(&dir, "file1.txt", 10) && dir_add(&dir, "file2.txt", 11) &&
        dir_lookup(&dir, "file1.txt") == 10) {
        printf("Test 1 (add/lookup): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (add/lookup): FAIL\\n");
    }

    /* Test 2: Lookup non-existent */
    if (dir_lookup(&dir, "notexist") == -1) {
        printf("Test 2 (not found): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (not found): FAIL\\n");
    }

    /* Test 3: Duplicate add fails */
    if (dir_add(&dir, "file1.txt", 20) == false) {
        printf("Test 3 (duplicate): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (duplicate): FAIL\\n");
    }

    /* Test 4: Remove entry */
    int32_t removed = dir_remove(&dir, "file1.txt");
    if (removed == 10 && dir_lookup(&dir, "file1.txt") == -1) {
        printf("Test 4 (remove): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (remove): FAIL\\n");
    }

    /* Test 5: Rename entry */
    if (dir_rename(&dir, "file2.txt", "renamed.txt") &&
        dir_lookup(&dir, "file2.txt") == -1 &&
        dir_lookup(&dir, "renamed.txt") == 11) {
        printf("Test 5 (rename): PASS\\n");
        passed++;
    } else {
        printf("Test 5 (rename): FAIL\\n");
    }

    /* Test 6: Count and empty check */
    if (dir_count(&dir) == 1 && !dir_is_empty(&dir)) {
        dir_remove(&dir, "renamed.txt");
        if (dir_is_empty(&dir)) {
            printf("Test 6 (count/empty): PASS\\n");
            passed++;
        } else {
            printf("Test 6 (count/empty): FAIL\\n");
        }
    } else {
        printf("Test 6 (count/empty): FAIL\\n");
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
    # Write basic implementation questions
    basic_impl_dir = os.path.join(BASE_DIR, "basic_implementation")
    write_files(basic_impl_dir, BASIC_IMPL_QUESTIONS)
    print(f"\nCompleted writing {len(BASIC_IMPL_QUESTIONS)} basic_implementation questions")
