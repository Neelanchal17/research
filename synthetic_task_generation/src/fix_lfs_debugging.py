#!/usr/bin/env python3
"""
Script to fix log_structured_fs debugging questions:
- Convert to LINE_IDENTIFICATION + FIX_IMPLEMENTATION format
- Use C language
- Include test harness with __STUDENT_CODE__
"""

import os

BASE_DIR = "/home/daixuan2/Storage-System-Design-Benchmark/synthetic_task_generation/generated_questions/claude-code-round0/log_structured_fs"

DEBUGGING_QUESTIONS = {
    "question_01.txt": '''# Debugging Question 1: Imap Not Updated After Inode Write
**Type:** LINE_IDENTIFICATION + FIX_IMPLEMENTATION
**Difficulty:** Medium
**Topics:** LFS, Inode Map, Address Update
**Language:** C

**Context:**
In LFS, when an inode is written to a new location in the log, the inode map must be updated to reflect this new address. This buggy code writes the inode but fails to update the imap.

**Buggy Code:**
```c
  1  #include <stdint.h>
  2  #include <stdbool.h>
  3  #include <string.h>
  4
  5  #define MAX_INODES 256
  6  #define SEGMENT_SIZE 4096
  7
  8  typedef struct {
  9      int32_t imap[MAX_INODES];      /* inode_num -> disk_addr */
 10      uint8_t segment_buffer[SEGMENT_SIZE];
 11      size_t segment_offset;
 12  } LFS;
 13
 14  void lfs_init(LFS *fs) {
 15      memset(fs->imap, -1, sizeof(fs->imap));
 16      fs->segment_offset = 0;
 17  }
 18
 19  int32_t lfs_write_inode(LFS *fs, int inode_num, const uint8_t *data, size_t len) {
 20      if (inode_num < 0 || inode_num >= MAX_INODES) return -1;
 21      if (fs->segment_offset + len > SEGMENT_SIZE) return -1;
 22
 23      int32_t disk_addr = fs->segment_offset;
 24      memcpy(fs->segment_buffer + fs->segment_offset, data, len);
 25      fs->segment_offset += len;
 26
 27      /* BUG: imap not updated with new inode location! */
 28      return disk_addr;
 29  }
 30
 31  int32_t lfs_lookup_inode(LFS *fs, int inode_num) {
 32      if (inode_num < 0 || inode_num >= MAX_INODES) return -1;
 33      return fs->imap[inode_num];
 34  }
```

**Question 1:** Which line(s) contain the bug?

**Expected Answer:** Line 28 (missing imap update before return)

**Question 2:** Provide the corrected code for the buggy section.

**Expected Fix:**
```c
 19  int32_t lfs_write_inode(LFS *fs, int inode_num, const uint8_t *data, size_t len) {
 20      if (inode_num < 0 || inode_num >= MAX_INODES) return -1;
 21      if (fs->segment_offset + len > SEGMENT_SIZE) return -1;
 22
 23      int32_t disk_addr = fs->segment_offset;
 24      memcpy(fs->segment_buffer + fs->segment_offset, data, len);
 25      fs->segment_offset += len;
 26
 27      /* FIX: Update imap with new inode location */
 28      fs->imap[inode_num] = disk_addr;
 29      return disk_addr;
 30  }
```

**Test Harness:**
```c
#include <stdio.h>
#include <stdint.h>
#include <stdbool.h>
#include <string.h>

#define MAX_INODES 256
#define SEGMENT_SIZE 4096

typedef struct {
    int32_t imap[MAX_INODES];
    uint8_t segment_buffer[SEGMENT_SIZE];
    size_t segment_offset;
} LFS;

/* Student's fixed implementation */
__STUDENT_CODE__

int main() {
    int passed = 0;
    LFS fs;

    /* Test 1: Write and lookup finds inode */
    lfs_init(&fs);
    uint8_t data[] = "inode_data";
    int32_t addr = lfs_write_inode(&fs, 1, data, sizeof(data));
    if (addr >= 0 && lfs_lookup_inode(&fs, 1) == addr) {
        printf("Test 1 (write updates imap): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (write updates imap): FAIL\\n");
    }

    /* Test 2: Multiple writes */
    int32_t addr2 = lfs_write_inode(&fs, 2, data, sizeof(data));
    if (lfs_lookup_inode(&fs, 1) == addr && lfs_lookup_inode(&fs, 2) == addr2) {
        printf("Test 2 (multiple inodes): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (multiple inodes): FAIL\\n");
    }

    /* Test 3: Update existing inode */
    int32_t addr3 = lfs_write_inode(&fs, 1, data, sizeof(data));
    if (lfs_lookup_inode(&fs, 1) == addr3 && addr3 != addr) {
        printf("Test 3 (update inode): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (update inode): FAIL\\n");
    }

    /* Test 4: Invalid inode number */
    if (lfs_write_inode(&fs, -1, data, sizeof(data)) == -1 &&
        lfs_write_inode(&fs, 300, data, sizeof(data)) == -1) {
        printf("Test 4 (invalid inode): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (invalid inode): FAIL\\n");
    }

    printf("Score: %d/4\\n", passed);
    return passed == 4 ? 0 : 1;
}
```

**Evaluation Script:**
```python
def evaluate(line_answer: str, fixed_code: str) -> dict:
    score = 0.0
    if "28" in line_answer or "27" in line_answer:
        score += 0.3
    result = compile_and_run_c(fixed_code, test_harness)
    if result.success:
        score += 0.2
        score += 0.5 * (result.passed / result.total)
    return {"score": score, "line_correct": "28" in line_answer or "27" in line_answer,
            "tests_passed": result.passed, "tests_total": result.total}
```

**Scoring:**
- Line identification: 30%
- Compilation: 20%
- Test cases: 50%
''',

    "question_02.txt": '''# Debugging Question 2: Segment Summary Missing Block Type
**Type:** LINE_IDENTIFICATION + FIX_IMPLEMENTATION
**Difficulty:** Medium
**Topics:** LFS, Segment Summary, Garbage Collection
**Language:** C

**Context:**
The segment summary must distinguish between data blocks and inode blocks for garbage collection to work correctly. This code fails to store the block type.

**Buggy Code:**
```c
  1  #include <stdint.h>
  2  #include <stdbool.h>
  3
  4  #define MAX_BLOCKS 32
  5  #define TYPE_DATA  0
  6  #define TYPE_INODE 1
  7
  8  typedef struct {
  9      int32_t inode_num;
 10      int32_t block_offset;
 11      uint8_t block_type;      /* TYPE_DATA or TYPE_INODE */
 12  } SummaryEntry;
 13
 14  typedef struct {
 15      SummaryEntry entries[MAX_BLOCKS];
 16      int count;
 17  } SegmentSummary;
 18
 19  void summary_init(SegmentSummary *ss) {
 20      ss->count = 0;
 21  }
 22
 23  bool summary_add_block(SegmentSummary *ss, int32_t inode, int32_t offset, uint8_t type) {
 24      if (ss->count >= MAX_BLOCKS) return false;
 25
 26      ss->entries[ss->count].inode_num = inode;
 27      ss->entries[ss->count].block_offset = offset;
 28      /* BUG: block_type not set! */
 29      ss->count++;
 30      return true;
 31  }
 32
 33  bool summary_is_inode_block(SegmentSummary *ss, int idx) {
 34      if (idx < 0 || idx >= ss->count) return false;
 35      return ss->entries[idx].block_type == TYPE_INODE;
 36  }
```

**Question 1:** Which line(s) contain the bug?

**Expected Answer:** Line 28 (block_type not assigned)

**Question 2:** Provide the corrected code for the buggy section.

**Expected Fix:**
```c
 23  bool summary_add_block(SegmentSummary *ss, int32_t inode, int32_t offset, uint8_t type) {
 24      if (ss->count >= MAX_BLOCKS) return false;
 25
 26      ss->entries[ss->count].inode_num = inode;
 27      ss->entries[ss->count].block_offset = offset;
 28      ss->entries[ss->count].block_type = type;  /* FIX: Set block type */
 29      ss->count++;
 30      return true;
 31  }
```

**Test Harness:**
```c
#include <stdio.h>
#include <stdint.h>
#include <stdbool.h>

#define MAX_BLOCKS 32
#define TYPE_DATA  0
#define TYPE_INODE 1

typedef struct {
    int32_t inode_num;
    int32_t block_offset;
    uint8_t block_type;
} SummaryEntry;

typedef struct {
    SummaryEntry entries[MAX_BLOCKS];
    int count;
} SegmentSummary;

/* Student's fixed implementation */
__STUDENT_CODE__

int main() {
    int passed = 0;
    SegmentSummary ss;

    /* Test 1: Add inode block and check type */
    summary_init(&ss);
    summary_add_block(&ss, 1, -1, TYPE_INODE);
    if (summary_is_inode_block(&ss, 0) == true) {
        printf("Test 1 (inode block type): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (inode block type): FAIL\\n");
    }

    /* Test 2: Add data block and check type */
    summary_add_block(&ss, 1, 0, TYPE_DATA);
    if (summary_is_inode_block(&ss, 1) == false) {
        printf("Test 2 (data block type): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (data block type): FAIL\\n");
    }

    /* Test 3: Multiple blocks with different types */
    summary_init(&ss);
    summary_add_block(&ss, 1, 0, TYPE_DATA);
    summary_add_block(&ss, 1, 1, TYPE_DATA);
    summary_add_block(&ss, 1, -1, TYPE_INODE);
    if (!summary_is_inode_block(&ss, 0) && !summary_is_inode_block(&ss, 1) &&
        summary_is_inode_block(&ss, 2)) {
        printf("Test 3 (mixed types): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (mixed types): FAIL\\n");
    }

    /* Test 4: Invalid index */
    if (summary_is_inode_block(&ss, 10) == false &&
        summary_is_inode_block(&ss, -1) == false) {
        printf("Test 4 (invalid index): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (invalid index): FAIL\\n");
    }

    printf("Score: %d/4\\n", passed);
    return passed == 4 ? 0 : 1;
}
```

**Evaluation Script:**
```python
def evaluate(line_answer: str, fixed_code: str) -> dict:
    score = 0.0
    if "28" in line_answer:
        score += 0.3
    result = compile_and_run_c(fixed_code, test_harness)
    if result.success:
        score += 0.2
        score += 0.5 * (result.passed / result.total)
    return {"score": score}
```

**Scoring:**
- Line identification: 30%
- Compilation: 20%
- Test cases: 50%
''',

    "question_03.txt": '''# Debugging Question 3: Checkpoint Region Not Persisted
**Type:** LINE_IDENTIFICATION + FIX_IMPLEMENTATION
**Difficulty:** Hard
**Topics:** LFS, Checkpoint Region, Crash Recovery
**Language:** C

**Context:**
The checkpoint region must be written to disk for recovery to work. This code updates the in-memory CR but never persists it.

**Buggy Code:**
```c
  1  #include <stdint.h>
  2  #include <stdbool.h>
  3
  4  #define CR_ADDR_1 0
  5  #define CR_ADDR_2 1
  6
  7  typedef struct {
  8      uint32_t timestamp;
  9      int32_t imap_addr;
 10      uint32_t log_end;
 11      bool valid;
 12  } CheckpointRegion;
 13
 14  typedef struct {
 15      CheckpointRegion cr;
 16      int active_cr;  /* 0 or 1 */
 17      uint8_t *disk;
 18  } LFS;
 19
 20  void write_to_disk(uint8_t *disk, int addr, void *data, size_t len);
 21
 22  bool lfs_update_checkpoint(LFS *fs, int32_t imap_addr, uint32_t log_end) {
 23      /* Update in-memory checkpoint */
 24      fs->cr.timestamp++;
 25      fs->cr.imap_addr = imap_addr;
 26      fs->cr.log_end = log_end;
 27      fs->cr.valid = true;
 28
 29      /* Alternate between CR locations for atomic update */
 30      fs->active_cr = 1 - fs->active_cr;
 31
 32      /* BUG: Checkpoint not written to disk! */
 33      return true;
 34  }
```

**Question 1:** Which line(s) contain the bug?

**Expected Answer:** Line 32-33 (missing disk write)

**Question 2:** Provide the corrected code for the buggy section.

**Expected Fix:**
```c
 22  bool lfs_update_checkpoint(LFS *fs, int32_t imap_addr, uint32_t log_end) {
 23      fs->cr.timestamp++;
 24      fs->cr.imap_addr = imap_addr;
 25      fs->cr.log_end = log_end;
 26      fs->cr.valid = true;
 27
 28      fs->active_cr = 1 - fs->active_cr;
 29      int cr_addr = (fs->active_cr == 0) ? CR_ADDR_1 : CR_ADDR_2;
 30
 31      /* FIX: Write checkpoint to disk */
 32      write_to_disk(fs->disk, cr_addr, &fs->cr, sizeof(fs->cr));
 33      return true;
 34  }
```

**Test Harness:**
```c
#include <stdio.h>
#include <stdint.h>
#include <stdbool.h>
#include <string.h>

#define CR_ADDR_1 0
#define CR_ADDR_2 512
#define DISK_SIZE 4096

typedef struct {
    uint32_t timestamp;
    int32_t imap_addr;
    uint32_t log_end;
    bool valid;
} CheckpointRegion;

typedef struct {
    CheckpointRegion cr;
    int active_cr;
    uint8_t *disk;
} LFS;

static uint8_t disk_storage[DISK_SIZE];
static int write_count = 0;

void write_to_disk(uint8_t *disk, int addr, void *data, size_t len) {
    memcpy(disk + addr, data, len);
    write_count++;
}

/* Student's fixed implementation */
__STUDENT_CODE__

int main() {
    int passed = 0;
    LFS fs;
    memset(disk_storage, 0, sizeof(disk_storage));
    fs.disk = disk_storage;
    fs.active_cr = 0;
    memset(&fs.cr, 0, sizeof(fs.cr));

    /* Test 1: Update checkpoint triggers disk write */
    write_count = 0;
    lfs_update_checkpoint(&fs, 100, 200);
    if (write_count > 0) {
        printf("Test 1 (disk write): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (disk write): FAIL\\n");
    }

    /* Test 2: CR data persisted correctly */
    CheckpointRegion *cr_on_disk = (CheckpointRegion*)(disk_storage + CR_ADDR_2);
    if (cr_on_disk->imap_addr == 100 && cr_on_disk->log_end == 200) {
        printf("Test 2 (data persisted): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (data persisted): FAIL\\n");
    }

    /* Test 3: Second update uses alternate location */
    lfs_update_checkpoint(&fs, 300, 400);
    CheckpointRegion *cr1 = (CheckpointRegion*)(disk_storage + CR_ADDR_1);
    if (cr1->imap_addr == 300 && cr1->log_end == 400) {
        printf("Test 3 (alternate CR): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (alternate CR): FAIL\\n");
    }

    /* Test 4: Timestamp increments */
    if (fs.cr.timestamp == 2) {
        printf("Test 4 (timestamp): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (timestamp): FAIL\\n");
    }

    printf("Score: %d/4\\n", passed);
    return passed == 4 ? 0 : 1;
}
```

**Evaluation Script:**
```python
def evaluate(line_answer: str, fixed_code: str) -> dict:
    score = 0.0
    if "32" in line_answer or "33" in line_answer:
        score += 0.3
    result = compile_and_run_c(fixed_code, test_harness)
    if result.success:
        score += 0.2
        score += 0.5 * (result.passed / result.total)
    return {"score": score}
```

**Scoring:**
- Line identification: 30%
- Compilation: 20%
- Test cases: 50%
''',

    "question_04.txt": '''# Debugging Question 4: Garbage Collector Misses Dead Blocks
**Type:** LINE_IDENTIFICATION + FIX_IMPLEMENTATION
**Difficulty:** Hard
**Topics:** LFS, Garbage Collection, Liveness Check
**Language:** C

**Context:**
The garbage collector checks block liveness by comparing segment summary entries with the current imap. This code has the comparison logic inverted.

**Buggy Code:**
```c
  1  #include <stdint.h>
  2  #include <stdbool.h>
  3
  4  typedef struct {
  5      int32_t inode_num;
  6      int32_t block_offset;
  7  } SummaryEntry;
  8
  9  typedef struct {
 10      int32_t *imap;
 11      int32_t *block_pointers;  /* inode's block pointers */
 12      size_t imap_size;
 13  } GCContext;
 14
 15  /* Check if block is still live (referenced by current inode) */
 16  bool is_block_live(GCContext *gc, int segment, int offset,
 17                     SummaryEntry *entry) {
 18      if (entry->inode_num < 0 || entry->inode_num >= gc->imap_size)
 19          return false;
 20
 21      int32_t current_inode_addr = gc->imap[entry->inode_num];
 22      if (current_inode_addr == -1) return false;  /* Inode deleted */
 23
 24      /* For data blocks: check if inode still points here */
 25      int32_t disk_addr = segment * 8 + offset;
 26      int32_t expected_addr = gc->block_pointers[entry->block_offset];
 27
 28      /* BUG: Comparison is inverted! Returns true for DEAD blocks */
 29      return disk_addr != expected_addr;
 30  }
```

**Question 1:** Which line(s) contain the bug?

**Expected Answer:** Line 29 (should be == not !=)

**Question 2:** Provide the corrected code for the buggy section.

**Expected Fix:**
```c
 16  bool is_block_live(GCContext *gc, int segment, int offset,
 17                     SummaryEntry *entry) {
 18      if (entry->inode_num < 0 || entry->inode_num >= gc->imap_size)
 19          return false;
 20
 21      int32_t current_inode_addr = gc->imap[entry->inode_num];
 22      if (current_inode_addr == -1) return false;
 23
 24      int32_t disk_addr = segment * 8 + offset;
 25      int32_t expected_addr = gc->block_pointers[entry->block_offset];
 26
 27      /* FIX: Block is live if current address matches */
 28      return disk_addr == expected_addr;
 29  }
```

**Test Harness:**
```c
#include <stdio.h>
#include <stdint.h>
#include <stdbool.h>

typedef struct {
    int32_t inode_num;
    int32_t block_offset;
} SummaryEntry;

typedef struct {
    int32_t *imap;
    int32_t *block_pointers;
    size_t imap_size;
} GCContext;

/* Student's fixed implementation */
__STUDENT_CODE__

int main() {
    int passed = 0;

    int32_t imap[] = {100, 200, -1};  /* Inode 2 deleted */
    int32_t block_ptrs[] = {0, 1, 2, 3};  /* Block 0->addr0, etc */
    GCContext gc = {imap, block_ptrs, 3};

    /* Test 1: Live block (address matches) */
    SummaryEntry live = {0, 0};  /* Inode 0, block 0 */
    if (is_block_live(&gc, 0, 0, &live) == true) {
        printf("Test 1 (live block): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (live block): FAIL\\n");
    }

    /* Test 2: Dead block (address mismatch - old version) */
    SummaryEntry dead = {0, 0};  /* Claims block 0, but at wrong addr */
    if (is_block_live(&gc, 1, 5, &dead) == false) {
        printf("Test 2 (dead block): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (dead block): FAIL\\n");
    }

    /* Test 3: Deleted inode */
    SummaryEntry deleted = {2, 0};  /* Inode 2 is deleted */
    if (is_block_live(&gc, 0, 0, &deleted) == false) {
        printf("Test 3 (deleted inode): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (deleted inode): FAIL\\n");
    }

    /* Test 4: Invalid inode number */
    SummaryEntry invalid = {99, 0};
    if (is_block_live(&gc, 0, 0, &invalid) == false) {
        printf("Test 4 (invalid inode): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (invalid inode): FAIL\\n");
    }

    printf("Score: %d/4\\n", passed);
    return passed == 4 ? 0 : 1;
}
```

**Evaluation Script:**
```python
def evaluate(line_answer: str, fixed_code: str) -> dict:
    score = 0.0
    if "29" in line_answer:
        score += 0.3
    result = compile_and_run_c(fixed_code, test_harness)
    if result.success:
        score += 0.2
        score += 0.5 * (result.passed / result.total)
    return {"score": score}
```

**Scoring:**
- Line identification: 30%
- Compilation: 20%
- Test cases: 50%
''',

    "question_05.txt": '''# Debugging Question 5: Segment Buffer Overflow
**Type:** LINE_IDENTIFICATION + FIX_IMPLEMENTATION
**Difficulty:** Easy
**Topics:** LFS, Segment Buffer, Bounds Checking
**Language:** C

**Context:**
The segment buffer must check for overflow before writing. This code checks after the write has already occurred.

**Buggy Code:**
```c
  1  #include <stdint.h>
  2  #include <stdbool.h>
  3  #include <string.h>
  4
  5  #define SEGMENT_SIZE 4096
  6
  7  typedef struct {
  8      uint8_t buffer[SEGMENT_SIZE];
  9      size_t offset;
 10  } SegmentBuffer;
 11
 12  void segbuf_init(SegmentBuffer *sb) {
 13      sb->offset = 0;
 14  }
 15
 16  int segbuf_write(SegmentBuffer *sb, const uint8_t *data, size_t len) {
 17      /* Write data first */
 18      memcpy(sb->buffer + sb->offset, data, len);
 19      sb->offset += len;
 20
 21      /* BUG: Check AFTER writing - data may already be corrupted */
 22      if (sb->offset > SEGMENT_SIZE) {
 23          return -1;
 24      }
 25
 26      return sb->offset - len;  /* Return start position */
 27  }
```

**Question 1:** Which line(s) contain the bug?

**Expected Answer:** Lines 18-22 (check should be before write)

**Question 2:** Provide the corrected code for the buggy section.

**Expected Fix:**
```c
 16  int segbuf_write(SegmentBuffer *sb, const uint8_t *data, size_t len) {
 17      /* FIX: Check BEFORE writing */
 18      if (sb->offset + len > SEGMENT_SIZE) {
 19          return -1;
 20      }
 21
 22      int start = sb->offset;
 23      memcpy(sb->buffer + sb->offset, data, len);
 24      sb->offset += len;
 25
 26      return start;
 27  }
```

**Test Harness:**
```c
#include <stdio.h>
#include <stdint.h>
#include <stdbool.h>
#include <string.h>

#define SEGMENT_SIZE 4096

typedef struct {
    uint8_t buffer[SEGMENT_SIZE];
    size_t offset;
} SegmentBuffer;

/* Student's fixed implementation */
__STUDENT_CODE__

int main() {
    int passed = 0;
    SegmentBuffer sb;

    /* Test 1: Normal write succeeds */
    segbuf_init(&sb);
    uint8_t data[100];
    memset(data, 'A', sizeof(data));
    if (segbuf_write(&sb, data, 100) == 0) {
        printf("Test 1 (normal write): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (normal write): FAIL\\n");
    }

    /* Test 2: Write up to capacity */
    segbuf_init(&sb);
    if (segbuf_write(&sb, data, SEGMENT_SIZE) == 0) {
        printf("Test 2 (full capacity): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (full capacity): FAIL\\n");
    }

    /* Test 3: Overflow rejected BEFORE corrupting buffer */
    segbuf_init(&sb);
    segbuf_write(&sb, data, SEGMENT_SIZE - 50);
    size_t offset_before = sb.offset;
    int result = segbuf_write(&sb, data, 100);  /* Would overflow */
    if (result == -1 && sb.offset == offset_before) {
        printf("Test 3 (overflow rejected): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (overflow rejected): FAIL\\n");
    }

    /* Test 4: Multiple writes accumulate correctly */
    segbuf_init(&sb);
    int pos1 = segbuf_write(&sb, data, 100);
    int pos2 = segbuf_write(&sb, data, 100);
    if (pos1 == 0 && pos2 == 100 && sb.offset == 200) {
        printf("Test 4 (multiple writes): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (multiple writes): FAIL\\n");
    }

    printf("Score: %d/4\\n", passed);
    return passed == 4 ? 0 : 1;
}
```

**Evaluation Script:**
```python
def evaluate(line_answer: str, fixed_code: str) -> dict:
    score = 0.0
    if "18" in line_answer or "22" in line_answer:
        score += 0.3
    result = compile_and_run_c(fixed_code, test_harness)
    if result.success:
        score += 0.2
        score += 0.5 * (result.passed / result.total)
    return {"score": score}
```

**Scoring:**
- Line identification: 30%
- Compilation: 20%
- Test cases: 50%
''',

    "question_06.txt": '''# Debugging Question 6: Version Number Not Incremented
**Type:** LINE_IDENTIFICATION + FIX_IMPLEMENTATION
**Difficulty:** Medium
**Topics:** LFS, Version Numbers, Inode Updates
**Language:** C

**Context:**
Version numbers must be incremented on each inode update for GC liveness checks to work. This code forgets to increment the version.

**Buggy Code:**
```c
  1  #include <stdint.h>
  2  #include <stdbool.h>
  3
  4  typedef struct {
  5      int32_t addr;
  6      uint32_t version;
  7  } ImapEntry;
  8
  9  typedef struct {
 10      ImapEntry entries[256];
 11  } VersionedImap;
 12
 13  void vimap_init(VersionedImap *vim) {
 14      for (int i = 0; i < 256; i++) {
 15          vim->entries[i].addr = -1;
 16          vim->entries[i].version = 0;
 17      }
 18  }
 19
 20  bool vimap_update(VersionedImap *vim, int inode_num, int32_t new_addr) {
 21      if (inode_num < 0 || inode_num >= 256) return false;
 22
 23      vim->entries[inode_num].addr = new_addr;
 24      /* BUG: version not incremented! */
 25      return true;
 26  }
 27
 28  uint32_t vimap_get_version(VersionedImap *vim, int inode_num) {
 29      if (inode_num < 0 || inode_num >= 256) return 0;
 30      return vim->entries[inode_num].version;
 31  }
```

**Question 1:** Which line(s) contain the bug?

**Expected Answer:** Line 24 (missing version increment)

**Question 2:** Provide the corrected code for the buggy section.

**Expected Fix:**
```c
 20  bool vimap_update(VersionedImap *vim, int inode_num, int32_t new_addr) {
 21      if (inode_num < 0 || inode_num >= 256) return false;
 22
 23      vim->entries[inode_num].addr = new_addr;
 24      vim->entries[inode_num].version++;  /* FIX: Increment version */
 25      return true;
 26  }
```

**Test Harness:**
```c
#include <stdio.h>
#include <stdint.h>
#include <stdbool.h>

typedef struct {
    int32_t addr;
    uint32_t version;
} ImapEntry;

typedef struct {
    ImapEntry entries[256];
} VersionedImap;

/* Student's fixed implementation */
__STUDENT_CODE__

int main() {
    int passed = 0;
    VersionedImap vim;

    /* Test 1: Initial version is 0 */
    vimap_init(&vim);
    if (vimap_get_version(&vim, 0) == 0) {
        printf("Test 1 (initial version): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (initial version): FAIL\\n");
    }

    /* Test 2: Update increments version */
    vimap_update(&vim, 0, 100);
    if (vimap_get_version(&vim, 0) == 1) {
        printf("Test 2 (version increment): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (version increment): FAIL\\n");
    }

    /* Test 3: Multiple updates increment each time */
    vimap_update(&vim, 0, 200);
    vimap_update(&vim, 0, 300);
    if (vimap_get_version(&vim, 0) == 3) {
        printf("Test 3 (multiple updates): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (multiple updates): FAIL\\n");
    }

    /* Test 4: Different inodes have independent versions */
    vimap_update(&vim, 1, 400);
    if (vimap_get_version(&vim, 0) == 3 && vimap_get_version(&vim, 1) == 1) {
        printf("Test 4 (independent versions): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (independent versions): FAIL\\n");
    }

    printf("Score: %d/4\\n", passed);
    return passed == 4 ? 0 : 1;
}
```

**Evaluation Script:**
```python
def evaluate(line_answer: str, fixed_code: str) -> dict:
    score = 0.0
    if "24" in line_answer:
        score += 0.3
    result = compile_and_run_c(fixed_code, test_harness)
    if result.success:
        score += 0.2
        score += 0.5 * (result.passed / result.total)
    return {"score": score}
```

**Scoring:**
- Line identification: 30%
- Compilation: 20%
- Test cases: 50%
''',

    "question_07.txt": '''# Debugging Question 7: Segment Flush Loses Last Block
**Type:** LINE_IDENTIFICATION + FIX_IMPLEMENTATION
**Difficulty:** Medium
**Topics:** LFS, Segment Flush, Off-by-One Error
**Language:** C

**Context:**
When flushing the segment to disk, all blocks must be written. This code has an off-by-one error that loses the last block.

**Buggy Code:**
```c
  1  #include <stdint.h>
  2  #include <stdbool.h>
  3  #include <string.h>
  4
  5  #define BLOCK_SIZE 512
  6  #define BLOCKS_PER_SEG 8
  7
  8  typedef struct {
  9      uint8_t blocks[BLOCKS_PER_SEG][BLOCK_SIZE];
 10      int used_blocks;
 11  } Segment;
 12
 13  void seg_init(Segment *seg) {
 14      seg->used_blocks = 0;
 15  }
 16
 17  int seg_add_block(Segment *seg, const uint8_t *data) {
 18      if (seg->used_blocks >= BLOCKS_PER_SEG) return -1;
 19      memcpy(seg->blocks[seg->used_blocks], data, BLOCK_SIZE);
 20      return seg->used_blocks++;
 21  }
 22
 23  int seg_flush(Segment *seg, uint8_t *disk, int disk_offset) {
 24      int blocks_written = 0;
 25      /* BUG: Loop uses < instead of <= used_blocks-1, or should use < used_blocks */
 26      for (int i = 0; i < seg->used_blocks - 1; i++) {
 27          memcpy(disk + disk_offset + i * BLOCK_SIZE, seg->blocks[i], BLOCK_SIZE);
 28          blocks_written++;
 29      }
 30      seg->used_blocks = 0;
 31      return blocks_written;
 32  }
```

**Question 1:** Which line(s) contain the bug?

**Expected Answer:** Line 26 (should be < used_blocks, not < used_blocks - 1)

**Question 2:** Provide the corrected code for the buggy section.

**Expected Fix:**
```c
 23  int seg_flush(Segment *seg, uint8_t *disk, int disk_offset) {
 24      int blocks_written = 0;
 25      /* FIX: Use < used_blocks to include all blocks */
 26      for (int i = 0; i < seg->used_blocks; i++) {
 27          memcpy(disk + disk_offset + i * BLOCK_SIZE, seg->blocks[i], BLOCK_SIZE);
 28          blocks_written++;
 29      }
 30      seg->used_blocks = 0;
 31      return blocks_written;
 32  }
```

**Test Harness:**
```c
#include <stdio.h>
#include <stdint.h>
#include <stdbool.h>
#include <string.h>

#define BLOCK_SIZE 512
#define BLOCKS_PER_SEG 8

typedef struct {
    uint8_t blocks[BLOCKS_PER_SEG][BLOCK_SIZE];
    int used_blocks;
} Segment;

/* Student's fixed implementation */
__STUDENT_CODE__

int main() {
    int passed = 0;
    Segment seg;
    uint8_t disk[BLOCKS_PER_SEG * BLOCK_SIZE];
    uint8_t block[BLOCK_SIZE];

    /* Test 1: Single block flush */
    seg_init(&seg);
    memset(block, 'A', BLOCK_SIZE);
    seg_add_block(&seg, block);
    memset(disk, 0, sizeof(disk));
    int written = seg_flush(&seg, disk, 0);
    if (written == 1 && disk[0] == 'A') {
        printf("Test 1 (single block): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (single block): FAIL (written=%d)\\n", written);
    }

    /* Test 2: Multiple blocks all flushed */
    seg_init(&seg);
    memset(block, 'A', BLOCK_SIZE);
    seg_add_block(&seg, block);
    memset(block, 'B', BLOCK_SIZE);
    seg_add_block(&seg, block);
    memset(block, 'C', BLOCK_SIZE);
    seg_add_block(&seg, block);
    memset(disk, 0, sizeof(disk));
    written = seg_flush(&seg, disk, 0);
    if (written == 3 && disk[0] == 'A' && disk[BLOCK_SIZE] == 'B' &&
        disk[2*BLOCK_SIZE] == 'C') {
        printf("Test 2 (all blocks): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (all blocks): FAIL (written=%d)\\n", written);
    }

    /* Test 3: Last block not lost */
    seg_init(&seg);
    memset(block, 'X', BLOCK_SIZE);
    seg_add_block(&seg, block);
    memset(block, 'Y', BLOCK_SIZE);
    seg_add_block(&seg, block);
    memset(disk, 0, sizeof(disk));
    written = seg_flush(&seg, disk, 0);
    if (disk[BLOCK_SIZE] == 'Y') {
        printf("Test 3 (last block): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (last block): FAIL\\n");
    }

    /* Test 4: Flush clears segment */
    if (seg.used_blocks == 0) {
        printf("Test 4 (clear after flush): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (clear after flush): FAIL\\n");
    }

    printf("Score: %d/4\\n", passed);
    return passed == 4 ? 0 : 1;
}
```

**Evaluation Script:**
```python
def evaluate(line_answer: str, fixed_code: str) -> dict:
    score = 0.0
    if "26" in line_answer:
        score += 0.3
    result = compile_and_run_c(fixed_code, test_harness)
    if result.success:
        score += 0.2
        score += 0.5 * (result.passed / result.total)
    return {"score": score}
```

**Scoring:**
- Line identification: 30%
- Compilation: 20%
- Test cases: 50%
''',

    "question_08.txt": '''# Debugging Question 8: Cleaning Cost Formula Error
**Type:** LINE_IDENTIFICATION + FIX_IMPLEMENTATION
**Difficulty:** Medium
**Topics:** LFS, Garbage Collection, Cost-Benefit Analysis
**Language:** C

**Context:**
The segment cleaning cost-benefit formula should be (1-u)*age/(1+u). This code has the formula wrong.

**Buggy Code:**
```c
  1  #include <stdint.h>
  2  #include <stddef.h>
  3
  4  typedef struct {
  5      double utilization;  /* 0.0 to 1.0 */
  6      uint32_t age;
  7  } SegmentInfo;
  8
  9  /* Calculate cleaning benefit: higher = better candidate */
 10  double calc_cleaning_benefit(SegmentInfo *seg) {
 11      double u = seg->utilization;
 12      double age = seg->age;
 13
 14      if (u >= 1.0) return 0.0;  /* Full segment, no benefit */
 15
 16      /* BUG: Formula is wrong! Should be (1-u)*age/(1+u) */
 17      double benefit = (1 + u) * age / (1 - u);
 18      return benefit;
 19  }
```

**Question 1:** Which line(s) contain the bug?

**Expected Answer:** Line 17 (formula inverted)

**Question 2:** Provide the corrected code for the buggy section.

**Expected Fix:**
```c
 10  double calc_cleaning_benefit(SegmentInfo *seg) {
 11      double u = seg->utilization;
 12      double age = seg->age;
 13
 14      if (u >= 1.0) return 0.0;
 15
 16      /* FIX: Correct formula */
 17      double benefit = (1 - u) * age / (1 + u);
 18      return benefit;
 19  }
```

**Test Harness:**
```c
#include <stdio.h>
#include <stdint.h>
#include <stddef.h>
#include <math.h>

typedef struct {
    double utilization;
    uint32_t age;
} SegmentInfo;

/* Student's fixed implementation */
__STUDENT_CODE__

int main() {
    int passed = 0;
    SegmentInfo seg;

    /* Test 1: Empty segment (u=0): benefit = 1*age/1 = age */
    seg.utilization = 0.0;
    seg.age = 10;
    double b1 = calc_cleaning_benefit(&seg);
    if (fabs(b1 - 10.0) < 0.01) {
        printf("Test 1 (empty segment): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (empty segment): FAIL (got %.2f)\\n", b1);
    }

    /* Test 2: Half-full (u=0.5): benefit = 0.5*age/1.5 = age/3 */
    seg.utilization = 0.5;
    seg.age = 30;
    double b2 = calc_cleaning_benefit(&seg);
    if (fabs(b2 - 10.0) < 0.1) {
        printf("Test 2 (half full): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (half full): FAIL (got %.2f)\\n", b2);
    }

    /* Test 3: Full segment (u=1.0): benefit = 0 */
    seg.utilization = 1.0;
    seg.age = 100;
    double b3 = calc_cleaning_benefit(&seg);
    if (fabs(b3 - 0.0) < 0.01) {
        printf("Test 3 (full segment): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (full segment): FAIL\\n");
    }

    /* Test 4: Low utilization favored: u=0.2 vs u=0.8 (same age) */
    SegmentInfo low = {0.2, 20};
    SegmentInfo high = {0.8, 20};
    double b_low = calc_cleaning_benefit(&low);
    double b_high = calc_cleaning_benefit(&high);
    if (b_low > b_high) {
        printf("Test 4 (low util preferred): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (low util preferred): FAIL\\n");
    }

    printf("Score: %d/4\\n", passed);
    return passed == 4 ? 0 : 1;
}
```

**Evaluation Script:**
```python
def evaluate(line_answer: str, fixed_code: str) -> dict:
    score = 0.0
    if "17" in line_answer:
        score += 0.3
    result = compile_and_run_c(fixed_code, test_harness)
    if result.success:
        score += 0.2
        score += 0.5 * (result.passed / result.total)
    return {"score": score}
```

**Scoring:**
- Line identification: 30%
- Compilation: 20%
- Test cases: 50%
''',

    "question_09.txt": '''# Debugging Question 9: File Read Returns Wrong Size
**Type:** LINE_IDENTIFICATION + FIX_IMPLEMENTATION
**Difficulty:** Medium
**Topics:** LFS, File Read, Size Calculation
**Language:** C

**Context:**
File read should return exactly file_size bytes, not full blocks. This code returns too much data.

**Buggy Code:**
```c
  1  #include <stdint.h>
  2  #include <stddef.h>
  3  #include <string.h>
  4
  5  #define BLOCK_SIZE 512
  6
  7  typedef struct {
  8      uint32_t size;
  9      uint32_t num_blocks;
 10      int32_t block_ptrs[16];
 11  } Inode;
 12
 13  size_t read_file(uint8_t *disk, Inode *inode, uint8_t *buf, size_t buf_size) {
 14      size_t total_read = 0;
 15
 16      for (int i = 0; i < inode->num_blocks; i++) {
 17          int32_t block_addr = inode->block_ptrs[i];
 18          if (total_read + BLOCK_SIZE > buf_size) break;
 19
 20          memcpy(buf + total_read, disk + block_addr * BLOCK_SIZE, BLOCK_SIZE);
 21          total_read += BLOCK_SIZE;
 22      }
 23
 24      /* BUG: Returns total blocks read, not actual file size */
 25      return total_read;
 26  }
```

**Question 1:** Which line(s) contain the bug?

**Expected Answer:** Line 25 (should return min of total_read and inode->size)

**Question 2:** Provide the corrected code for the buggy section.

**Expected Fix:**
```c
 13  size_t read_file(uint8_t *disk, Inode *inode, uint8_t *buf, size_t buf_size) {
 14      size_t total_read = 0;
 15
 16      for (int i = 0; i < inode->num_blocks; i++) {
 17          int32_t block_addr = inode->block_ptrs[i];
 18          if (total_read + BLOCK_SIZE > buf_size) break;
 19
 20          memcpy(buf + total_read, disk + block_addr * BLOCK_SIZE, BLOCK_SIZE);
 21          total_read += BLOCK_SIZE;
 22      }
 23
 24      /* FIX: Return actual file size, not block-aligned size */
 25      return (total_read < inode->size) ? total_read : inode->size;
 26  }
```

**Test Harness:**
```c
#include <stdio.h>
#include <stdint.h>
#include <stddef.h>
#include <string.h>

#define BLOCK_SIZE 512

typedef struct {
    uint32_t size;
    uint32_t num_blocks;
    int32_t block_ptrs[16];
} Inode;

/* Student's fixed implementation */
__STUDENT_CODE__

int main() {
    int passed = 0;
    uint8_t disk[4096];
    uint8_t buf[2048];

    /* Setup disk with test data */
    memset(disk, 'A', sizeof(disk));

    /* Test 1: File smaller than block */
    Inode inode1 = {100, 1, {0}};
    size_t read = read_file(disk, &inode1, buf, sizeof(buf));
    if (read == 100) {
        printf("Test 1 (small file): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (small file): FAIL (got %zu)\\n", read);
    }

    /* Test 2: File exactly one block */
    Inode inode2 = {512, 1, {0}};
    read = read_file(disk, &inode2, buf, sizeof(buf));
    if (read == 512) {
        printf("Test 2 (exact block): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (exact block): FAIL\\n");
    }

    /* Test 3: File spans multiple blocks */
    Inode inode3 = {600, 2, {0, 1}};
    read = read_file(disk, &inode3, buf, sizeof(buf));
    if (read == 600) {
        printf("Test 3 (multi block): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (multi block): FAIL (got %zu)\\n", read);
    }

    /* Test 4: Buffer smaller than file */
    Inode inode4 = {1000, 2, {0, 1}};
    read = read_file(disk, &inode4, buf, 512);
    if (read <= 512) {
        printf("Test 4 (buffer limit): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (buffer limit): FAIL\\n");
    }

    printf("Score: %d/4\\n", passed);
    return passed == 4 ? 0 : 1;
}
```

**Evaluation Script:**
```python
def evaluate(line_answer: str, fixed_code: str) -> dict:
    score = 0.0
    if "25" in line_answer:
        score += 0.3
    result = compile_and_run_c(fixed_code, test_harness)
    if result.success:
        score += 0.2
        score += 0.5 * (result.passed / result.total)
    return {"score": score}
```

**Scoring:**
- Line identification: 30%
- Compilation: 20%
- Test cases: 50%
''',

    "question_10.txt": '''# Debugging Question 10: Directory Entry Not Null-Terminated
**Type:** LINE_IDENTIFICATION + FIX_IMPLEMENTATION
**Difficulty:** Easy
**Topics:** LFS, Directory, String Handling
**Language:** C

**Context:**
Directory entry names must be null-terminated. This code copies the name but may not add the terminator.

**Buggy Code:**
```c
  1  #include <stdint.h>
  2  #include <stdbool.h>
  3  #include <string.h>
  4
  5  #define MAX_NAME 255
  6
  7  typedef struct {
  8      char name[MAX_NAME + 1];
  9      int32_t inode;
 10      bool valid;
 11  } DirEntry;
 12
 13  bool dir_add_entry(DirEntry *entry, const char *name, int32_t inode) {
 14      size_t len = strlen(name);
 15      if (len > MAX_NAME) return false;
 16
 17      /* BUG: strncpy may not null-terminate if len == MAX_NAME */
 18      strncpy(entry->name, name, MAX_NAME);
 19      entry->inode = inode;
 20      entry->valid = true;
 21      return true;
 22  }
 23
 24  const char* dir_get_name(DirEntry *entry) {
 25      if (!entry->valid) return NULL;
 26      return entry->name;
 27  }
```

**Question 1:** Which line(s) contain the bug?

**Expected Answer:** Line 18 (need to ensure null termination)

**Question 2:** Provide the corrected code for the buggy section.

**Expected Fix:**
```c
 13  bool dir_add_entry(DirEntry *entry, const char *name, int32_t inode) {
 14      size_t len = strlen(name);
 15      if (len > MAX_NAME) return false;
 16
 17      strncpy(entry->name, name, MAX_NAME);
 18      entry->name[MAX_NAME] = '\\0';  /* FIX: Ensure null termination */
 19      entry->inode = inode;
 20      entry->valid = true;
 21      return true;
 22  }
```

**Test Harness:**
```c
#include <stdio.h>
#include <stdint.h>
#include <stdbool.h>
#include <string.h>

#define MAX_NAME 255

typedef struct {
    char name[MAX_NAME + 1];
    int32_t inode;
    bool valid;
} DirEntry;

/* Student's fixed implementation */
__STUDENT_CODE__

int main() {
    int passed = 0;
    DirEntry entry;

    /* Test 1: Normal name */
    memset(&entry, 0xFF, sizeof(entry));  /* Fill with garbage */
    if (dir_add_entry(&entry, "test.txt", 10) &&
        strcmp(entry.name, "test.txt") == 0) {
        printf("Test 1 (normal name): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (normal name): FAIL\\n");
    }

    /* Test 2: Empty name */
    memset(&entry, 0xFF, sizeof(entry));
    if (dir_add_entry(&entry, "", 20) && strlen(entry.name) == 0) {
        printf("Test 2 (empty name): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (empty name): FAIL\\n");
    }

    /* Test 3: Maximum length name is null-terminated */
    char long_name[MAX_NAME + 1];
    memset(long_name, 'x', MAX_NAME);
    long_name[MAX_NAME] = '\\0';
    memset(&entry, 0xFF, sizeof(entry));
    if (dir_add_entry(&entry, long_name, 30) &&
        strlen(entry.name) == MAX_NAME &&
        entry.name[MAX_NAME] == '\\0') {
        printf("Test 3 (max length): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (max length): FAIL\\n");
    }

    /* Test 4: Too long name rejected */
    char too_long[MAX_NAME + 10];
    memset(too_long, 'y', sizeof(too_long) - 1);
    too_long[sizeof(too_long) - 1] = '\\0';
    if (dir_add_entry(&entry, too_long, 40) == false) {
        printf("Test 4 (too long): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (too long): FAIL\\n");
    }

    printf("Score: %d/4\\n", passed);
    return passed == 4 ? 0 : 1;
}
```

**Evaluation Script:**
```python
def evaluate(line_answer: str, fixed_code: str) -> dict:
    score = 0.0
    if "18" in line_answer:
        score += 0.3
    result = compile_and_run_c(fixed_code, test_harness)
    if result.success:
        score += 0.2
        score += 0.5 * (result.passed / result.total)
    return {"score": score}
```

**Scoring:**
- Line identification: 30%
- Compilation: 20%
- Test cases: 50%
''',

    "question_11.txt": '''# Debugging Question 11: Recovery Skips First Segment
**Type:** LINE_IDENTIFICATION + FIX_IMPLEMENTATION
**Difficulty:** Hard
**Topics:** LFS, Crash Recovery, Roll Forward
**Language:** C

**Context:**
Roll-forward recovery should start scanning from the checkpoint position. This code starts one segment too late.

**Buggy Code:**
```c
  1  #include <stdint.h>
  2  #include <stdbool.h>
  3
  4  typedef struct {
  5      uint32_t log_position;
  6      uint32_t next_seq;
  7  } Checkpoint;
  8
  9  typedef struct {
 10      uint32_t magic;
 11      uint32_t seq_num;
 12  } SegmentHeader;
 13
 14  #define SEGMENT_MAGIC 0x4C465330
 15
 16  bool validate_segment(const uint8_t *segment, uint32_t expected_seq);
 17
 18  int recover_from_checkpoint(Checkpoint *cp, uint8_t *disk, size_t seg_size) {
 19      int recovered = 0;
 20      uint32_t pos = cp->log_position;
 21      uint32_t seq = cp->next_seq;
 22
 23      /* BUG: Skips first segment by incrementing before checking */
 24      pos++;
 25      seq++;
 26
 27      while (validate_segment(disk + pos * seg_size, seq)) {
 28          recovered++;
 29          pos++;
 30          seq++;
 31      }
 32
 33      return recovered;
 34  }
```

**Question 1:** Which line(s) contain the bug?

**Expected Answer:** Lines 24-25 (should not increment before first check)

**Question 2:** Provide the corrected code for the buggy section.

**Expected Fix:**
```c
 18  int recover_from_checkpoint(Checkpoint *cp, uint8_t *disk, size_t seg_size) {
 19      int recovered = 0;
 20      uint32_t pos = cp->log_position;
 21      uint32_t seq = cp->next_seq;
 22
 23      /* FIX: Start checking from current position, increment after */
 24      while (validate_segment(disk + pos * seg_size, seq)) {
 25          recovered++;
 26          pos++;
 27          seq++;
 28      }
 29
 30      return recovered;
 31  }
```

**Test Harness:**
```c
#include <stdio.h>
#include <stdint.h>
#include <stdbool.h>
#include <string.h>

typedef struct {
    uint32_t log_position;
    uint32_t next_seq;
} Checkpoint;

typedef struct {
    uint32_t magic;
    uint32_t seq_num;
} SegmentHeader;

#define SEGMENT_MAGIC 0x4C465330
#define SEG_SIZE 512

static uint8_t disk[4096];

bool validate_segment(const uint8_t *segment, uint32_t expected_seq) {
    SegmentHeader *hdr = (SegmentHeader*)segment;
    return hdr->magic == SEGMENT_MAGIC && hdr->seq_num == expected_seq;
}

/* Student's fixed implementation */
__STUDENT_CODE__

int main() {
    int passed = 0;

    /* Test 1: Recover single segment starting at checkpoint */
    memset(disk, 0, sizeof(disk));
    SegmentHeader *hdr0 = (SegmentHeader*)(disk + 0 * SEG_SIZE);
    hdr0->magic = SEGMENT_MAGIC;
    hdr0->seq_num = 100;

    Checkpoint cp = {0, 100};
    int recovered = recover_from_checkpoint(&cp, disk, SEG_SIZE);
    if (recovered == 1) {
        printf("Test 1 (first segment): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (first segment): FAIL (recovered=%d)\\n", recovered);
    }

    /* Test 2: Recover multiple consecutive segments */
    SegmentHeader *hdr1 = (SegmentHeader*)(disk + 1 * SEG_SIZE);
    hdr1->magic = SEGMENT_MAGIC;
    hdr1->seq_num = 101;
    SegmentHeader *hdr2 = (SegmentHeader*)(disk + 2 * SEG_SIZE);
    hdr2->magic = SEGMENT_MAGIC;
    hdr2->seq_num = 102;

    recovered = recover_from_checkpoint(&cp, disk, SEG_SIZE);
    if (recovered == 3) {
        printf("Test 2 (multiple segments): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (multiple segments): FAIL (recovered=%d)\\n", recovered);
    }

    /* Test 3: Stop at invalid segment */
    hdr2->magic = 0xBAD;  /* Corrupt segment 2 */
    recovered = recover_from_checkpoint(&cp, disk, SEG_SIZE);
    if (recovered == 2) {
        printf("Test 3 (stop at invalid): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (stop at invalid): FAIL\\n");
    }

    /* Test 4: No segments to recover */
    hdr0->magic = 0xBAD;
    recovered = recover_from_checkpoint(&cp, disk, SEG_SIZE);
    if (recovered == 0) {
        printf("Test 4 (none to recover): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (none to recover): FAIL\\n");
    }

    printf("Score: %d/4\\n", passed);
    return passed == 4 ? 0 : 1;
}
```

**Evaluation Script:**
```python
def evaluate(line_answer: str, fixed_code: str) -> dict:
    score = 0.0
    if "24" in line_answer or "25" in line_answer:
        score += 0.3
    result = compile_and_run_c(fixed_code, test_harness)
    if result.success:
        score += 0.2
        score += 0.5 * (result.passed / result.total)
    return {"score": score}
```

**Scoring:**
- Line identification: 30%
- Compilation: 20%
- Test cases: 50%
''',

    "question_12.txt": '''# Debugging Question 12: Imap Piece Address Wrong
**Type:** LINE_IDENTIFICATION + FIX_IMPLEMENTATION
**Difficulty:** Medium
**Topics:** LFS, Inode Map, Multi-Piece Imap
**Language:** C

**Context:**
When the imap is split into multiple pieces, we must calculate the correct piece based on inode number. This code uses division instead of calculating the piece index correctly.

**Buggy Code:**
```c
  1  #include <stdint.h>
  2  #include <stdbool.h>
  3
  4  #define INODES_PER_PIECE 64
  5  #define MAX_PIECES 8
  6
  7  typedef struct {
  8      int32_t piece_addrs[MAX_PIECES];
  9      int num_pieces;
 10  } ImapInfo;
 11
 12  int32_t get_imap_piece_addr(ImapInfo *info, int inode_num) {
 13      if (inode_num < 0) return -1;
 14
 15      /* BUG: Using modulo instead of division to find piece */
 16      int piece_idx = inode_num % INODES_PER_PIECE;
 17
 18      if (piece_idx >= info->num_pieces) return -1;
 19      return info->piece_addrs[piece_idx];
 20  }
```

**Question 1:** Which line(s) contain the bug?

**Expected Answer:** Line 16 (should use / not %)

**Question 2:** Provide the corrected code for the buggy section.

**Expected Fix:**
```c
 12  int32_t get_imap_piece_addr(ImapInfo *info, int inode_num) {
 13      if (inode_num < 0) return -1;
 14
 15      /* FIX: Use division to find which piece contains this inode */
 16      int piece_idx = inode_num / INODES_PER_PIECE;
 17
 18      if (piece_idx >= info->num_pieces) return -1;
 19      return info->piece_addrs[piece_idx];
 20  }
```

**Test Harness:**
```c
#include <stdio.h>
#include <stdint.h>
#include <stdbool.h>

#define INODES_PER_PIECE 64
#define MAX_PIECES 8

typedef struct {
    int32_t piece_addrs[MAX_PIECES];
    int num_pieces;
} ImapInfo;

/* Student's fixed implementation */
__STUDENT_CODE__

int main() {
    int passed = 0;
    ImapInfo info = {{100, 200, 300, 400}, 4};

    /* Test 1: Inode 0-63 in piece 0 */
    if (get_imap_piece_addr(&info, 0) == 100 &&
        get_imap_piece_addr(&info, 63) == 100) {
        printf("Test 1 (piece 0): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (piece 0): FAIL\\n");
    }

    /* Test 2: Inode 64-127 in piece 1 */
    if (get_imap_piece_addr(&info, 64) == 200 &&
        get_imap_piece_addr(&info, 127) == 200) {
        printf("Test 2 (piece 1): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (piece 1): FAIL\\n");
    }

    /* Test 3: Inode 128-191 in piece 2 */
    if (get_imap_piece_addr(&info, 128) == 300) {
        printf("Test 3 (piece 2): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (piece 2): FAIL\\n");
    }

    /* Test 4: Inode beyond available pieces */
    if (get_imap_piece_addr(&info, 256) == -1 &&
        get_imap_piece_addr(&info, -1) == -1) {
        printf("Test 4 (out of range): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (out of range): FAIL\\n");
    }

    printf("Score: %d/4\\n", passed);
    return passed == 4 ? 0 : 1;
}
```

**Evaluation Script:**
```python
def evaluate(line_answer: str, fixed_code: str) -> dict:
    score = 0.0
    if "16" in line_answer:
        score += 0.3
    result = compile_and_run_c(fixed_code, test_harness)
    if result.success:
        score += 0.2
        score += 0.5 * (result.passed / result.total)
    return {"score": score}
```

**Scoring:**
- Line identification: 30%
- Compilation: 20%
- Test cases: 50%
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
    debugging_dir = os.path.join(BASE_DIR, "debugging")
    write_files(debugging_dir, DEBUGGING_QUESTIONS)
    print(f"\nCompleted writing {len(DEBUGGING_QUESTIONS)} debugging questions")
