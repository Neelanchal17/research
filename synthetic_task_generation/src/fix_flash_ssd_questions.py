#!/usr/bin/env python3
"""
Script to fix all flash_ssd questions to use C language with proper test harnesses.
"""

import os

BASE_DIR = "/home/daixuan2/Storage-System-Design-Benchmark/synthetic_task_generation/generated_questions/claude-code-round0/flash_ssd"

# ============= BASIC IMPLEMENTATION QUESTIONS =============

BASIC_IMPL = {}

BASIC_IMPL["question_01.txt"] = r'''# Flash SSD Basic Implementation - Question 01
**Type:** UNIT_TEST
**Difficulty:** Medium
**Topics:** Flash SSD, FTL, Page Mapping
**Language:** C

**Task:**
Implement a page-level FTL with L2P (Logical to Physical) mapping:

```c
#include <stdint.h>
#include <stdbool.h>
#include <stdlib.h>
#include <string.h>

#define MAX_DATA_LEN 64
#define INVALID_PPA -1

typedef struct {
    int32_t *l2p_map;
    int32_t *p2l_map;
    char **page_data;
    bool *page_valid;
    int num_logical_pages;
    int num_physical_pages;
    int pages_per_block;
    int next_free_page;
} PageLevelFTL;

void ftl_init(PageLevelFTL *ftl, int num_logical_pages, int num_physical_pages, int pages_per_block);
int ftl_write(PageLevelFTL *ftl, int logical_page, const char *data);
char* ftl_read(PageLevelFTL *ftl, int logical_page);
int ftl_get_valid_page_count(PageLevelFTL *ftl, int block_num);
int ftl_get_free_page_count(PageLevelFTL *ftl);
void ftl_destroy(PageLevelFTL *ftl);
```

**Test Harness:**
```c
#include <stdio.h>
#include <stdint.h>
#include <stdbool.h>
#include <stdlib.h>
#include <string.h>

#define MAX_DATA_LEN 64
#define INVALID_PPA -1

typedef struct {
    int32_t *l2p_map;
    int32_t *p2l_map;
    char **page_data;
    bool *page_valid;
    int num_logical_pages;
    int num_physical_pages;
    int pages_per_block;
    int next_free_page;
} PageLevelFTL;

__STUDENT_CODE__

int main() {
    PageLevelFTL ftl;
    int passed = 0;
    ftl_init(&ftl, 16, 32, 4);

    int p1 = ftl_write(&ftl, 0, "A");
    if (p1 == 0) { printf("Test 1 (first write): PASS\n"); passed++; }
    else { printf("Test 1 (first write): FAIL\n"); }

    int p2 = ftl_write(&ftl, 1, "B");
    if (p2 == 1) { printf("Test 2 (second write): PASS\n"); passed++; }
    else { printf("Test 2 (second write): FAIL\n"); }

    int p3 = ftl_write(&ftl, 0, "A2");
    if (p3 == 2) { printf("Test 3 (overwrite): PASS\n"); passed++; }
    else { printf("Test 3 (overwrite): FAIL\n"); }

    char *data = ftl_read(&ftl, 0);
    if (data && strcmp(data, "A2") == 0) { printf("Test 4 (read updated): PASS\n"); passed++; }
    else { printf("Test 4 (read updated): FAIL\n"); }

    data = ftl_read(&ftl, 1);
    if (data && strcmp(data, "B") == 0) { printf("Test 5 (read original): PASS\n"); passed++; }
    else { printf("Test 5 (read original): FAIL\n"); }

    data = ftl_read(&ftl, 5);
    if (data == NULL) { printf("Test 6 (read unmapped): PASS\n"); passed++; }
    else { printf("Test 6 (read unmapped): FAIL\n"); }

    int valid = ftl_get_valid_page_count(&ftl, 0);
    if (valid == 2) { printf("Test 7 (valid page count): PASS\n"); passed++; }
    else { printf("Test 7 (valid page count): FAIL\n"); }

    int free_count = ftl_get_free_page_count(&ftl);
    if (free_count == 29) { printf("Test 8 (free page count): PASS\n"); passed++; }
    else { printf("Test 8 (free page count): FAIL\n"); }

    ftl_destroy(&ftl);
    printf("Score: %d/8\n", passed);
    return 0;
}
```

**Scoring:**
- Total: 8 points
- Pass threshold: 6/8 (75%)
'''

BASIC_IMPL["question_02.txt"] = r'''# Flash SSD Basic Implementation - Question 02
**Type:** UNIT_TEST
**Difficulty:** Easy
**Topics:** Flash SSD, Block State, Page Management
**Language:** C

**Task:**
Implement a block state tracker for SSD management:

```c
#include <stdint.h>
#include <stdbool.h>
#include <stdlib.h>

typedef enum { PAGE_ERASED = 0, PAGE_VALID = 1, PAGE_INVALID = 2 } PageState;

typedef struct {
    PageState *page_states;
    int num_blocks;
    int pages_per_block;
} BlockStateTracker;

void tracker_init(BlockStateTracker *tracker, int num_blocks, int pages_per_block);
bool tracker_program_page(BlockStateTracker *tracker, int block, int page);
bool tracker_invalidate_page(BlockStateTracker *tracker, int block, int page);
int tracker_erase_block(BlockStateTracker *tracker, int block);
PageState tracker_get_page_state(BlockStateTracker *tracker, int block, int page);
void tracker_get_block_stats(BlockStateTracker *tracker, int block, int *erased, int *valid, int *invalid);
void tracker_destroy(BlockStateTracker *tracker);
```

**Test Harness:**
```c
#include <stdio.h>
#include <stdint.h>
#include <stdbool.h>
#include <stdlib.h>

typedef enum { PAGE_ERASED = 0, PAGE_VALID = 1, PAGE_INVALID = 2 } PageState;

typedef struct {
    PageState *page_states;
    int num_blocks;
    int pages_per_block;
} BlockStateTracker;

__STUDENT_CODE__

int main() {
    BlockStateTracker tracker;
    int passed = 0;
    tracker_init(&tracker, 4, 8);

    if (tracker_get_page_state(&tracker, 0, 0) == PAGE_ERASED) { printf("Test 1 (initial erased): PASS\n"); passed++; }
    else { printf("Test 1 (initial erased): FAIL\n"); }

    if (tracker_program_page(&tracker, 0, 0) == true) { printf("Test 2 (program success): PASS\n"); passed++; }
    else { printf("Test 2 (program success): FAIL\n"); }

    if (tracker_get_page_state(&tracker, 0, 0) == PAGE_VALID) { printf("Test 3 (state valid): PASS\n"); passed++; }
    else { printf("Test 3 (state valid): FAIL\n"); }

    if (tracker_program_page(&tracker, 0, 0) == false) { printf("Test 4 (no double program): PASS\n"); passed++; }
    else { printf("Test 4 (no double program): FAIL\n"); }

    if (tracker_invalidate_page(&tracker, 0, 0) == true) { printf("Test 5 (invalidate success): PASS\n"); passed++; }
    else { printf("Test 5 (invalidate success): FAIL\n"); }

    if (tracker_get_page_state(&tracker, 0, 0) == PAGE_INVALID) { printf("Test 6 (state invalid): PASS\n"); passed++; }
    else { printf("Test 6 (state invalid): FAIL\n"); }

    tracker_program_page(&tracker, 0, 1);
    tracker_program_page(&tracker, 0, 2);
    int erased, valid, invalid;
    tracker_get_block_stats(&tracker, 0, &erased, &valid, &invalid);
    if (erased == 5 && valid == 2 && invalid == 1) { printf("Test 7 (block stats): PASS\n"); passed++; }
    else { printf("Test 7 (block stats): FAIL\n"); }

    int erased_valid = tracker_erase_block(&tracker, 0);
    if (erased_valid == 2) { printf("Test 8 (erase returns valid): PASS\n"); passed++; }
    else { printf("Test 8 (erase returns valid): FAIL\n"); }

    tracker_destroy(&tracker);
    printf("Score: %d/8\n", passed);
    return 0;
}
```

**Scoring:**
- Total: 8 points
- Pass threshold: 6/8 (75%)
'''

BASIC_IMPL["question_03.txt"] = r'''# Flash SSD Basic Implementation - Question 03
**Type:** UNIT_TEST
**Difficulty:** Easy
**Topics:** Flash SSD, Write Amplification, Metrics
**Language:** C

**Task:**
Implement a write amplification tracker:

```c
#include <stdint.h>
#include <stdbool.h>

typedef struct {
    uint64_t host_writes;
    uint64_t gc_writes;
    uint64_t flash_writes;
} WriteAmplificationTracker;

void wa_tracker_init(WriteAmplificationTracker *tracker);
void wa_tracker_record_host_write(WriteAmplificationTracker *tracker, int num_pages);
void wa_tracker_record_gc_write(WriteAmplificationTracker *tracker, int num_pages);
void wa_tracker_record_flash_write(WriteAmplificationTracker *tracker, int num_pages);
double wa_tracker_get_write_amplification(WriteAmplificationTracker *tracker);
double wa_tracker_get_gc_overhead(WriteAmplificationTracker *tracker);
```

**Test Harness:**
```c
#include <stdio.h>
#include <stdint.h>
#include <stdbool.h>
#include <math.h>

typedef struct {
    uint64_t host_writes;
    uint64_t gc_writes;
    uint64_t flash_writes;
} WriteAmplificationTracker;

__STUDENT_CODE__

int main() {
    WriteAmplificationTracker tracker;
    int passed = 0;
    wa_tracker_init(&tracker);

    if (fabs(wa_tracker_get_write_amplification(&tracker) - 0.0) < 0.001) { printf("Test 1 (initial WA): PASS\n"); passed++; }
    else { printf("Test 1 (initial WA): FAIL\n"); }

    wa_tracker_record_host_write(&tracker, 100);
    wa_tracker_record_flash_write(&tracker, 100);
    if (fabs(wa_tracker_get_write_amplification(&tracker) - 1.0) < 0.001) { printf("Test 2 (WA = 1.0): PASS\n"); passed++; }
    else { printf("Test 2 (WA = 1.0): FAIL\n"); }

    wa_tracker_record_gc_write(&tracker, 50);
    wa_tracker_record_flash_write(&tracker, 50);
    if (fabs(wa_tracker_get_write_amplification(&tracker) - 1.5) < 0.01) { printf("Test 3 (WA = 1.5): PASS\n"); passed++; }
    else { printf("Test 3 (WA = 1.5): FAIL\n"); }

    if (fabs(wa_tracker_get_gc_overhead(&tracker) - 0.5) < 0.01) { printf("Test 4 (GC overhead): PASS\n"); passed++; }
    else { printf("Test 4 (GC overhead): FAIL\n"); }

    wa_tracker_record_host_write(&tracker, 100);
    wa_tracker_record_flash_write(&tracker, 100);
    wa_tracker_record_gc_write(&tracker, 100);
    wa_tracker_record_flash_write(&tracker, 100);
    if (fabs(wa_tracker_get_write_amplification(&tracker) - 2.0) < 0.01) { printf("Test 5 (WA = 2.0): PASS\n"); passed++; }
    else { printf("Test 5 (WA = 2.0): FAIL\n"); }

    printf("Score: %d/5\n", passed);
    return 0;
}
```

**Scoring:**
- Total: 5 points
- Pass threshold: 4/5 (80%)
'''

BASIC_IMPL["question_04.txt"] = r'''# Flash SSD Basic Implementation - Question 04
**Type:** UNIT_TEST
**Difficulty:** Medium
**Topics:** Flash SSD, Garbage Collection, Victim Selection
**Language:** C

**Task:**
Implement a greedy garbage collection victim block selector:

```c
#include <stdint.h>
#include <stdbool.h>
#include <stdlib.h>

typedef struct {
    int *valid_counts;
    int num_blocks;
    int pages_per_block;
} GreedyGCSelector;

void gc_selector_init(GreedyGCSelector *gc, int num_blocks, int pages_per_block);
void gc_selector_update_valid_count(GreedyGCSelector *gc, int block, int valid_pages);
void gc_selector_increment_valid(GreedyGCSelector *gc, int block);
void gc_selector_decrement_valid(GreedyGCSelector *gc, int block);
int gc_selector_select_victim(GreedyGCSelector *gc, int *exclude_blocks, int exclude_count);
int gc_selector_get_reclaimable_pages(GreedyGCSelector *gc, int block);
void gc_selector_destroy(GreedyGCSelector *gc);
```

**Test Harness:**
```c
#include <stdio.h>
#include <stdint.h>
#include <stdbool.h>
#include <stdlib.h>

typedef struct {
    int *valid_counts;
    int num_blocks;
    int pages_per_block;
} GreedyGCSelector;

__STUDENT_CODE__

int main() {
    GreedyGCSelector gc;
    int passed = 0;
    gc_selector_init(&gc, 8, 64);

    gc_selector_update_valid_count(&gc, 0, 32);
    gc_selector_update_valid_count(&gc, 1, 10);
    gc_selector_update_valid_count(&gc, 2, 50);
    gc_selector_update_valid_count(&gc, 3, 10);

    int victim = gc_selector_select_victim(&gc, NULL, 0);
    if (victim == 1) { printf("Test 1 (select victim): PASS\n"); passed++; }
    else { printf("Test 1 (select victim): FAIL\n"); }

    int exclude[] = {1};
    victim = gc_selector_select_victim(&gc, exclude, 1);
    if (victim == 3) { printf("Test 2 (select with exclude): PASS\n"); passed++; }
    else { printf("Test 2 (select with exclude): FAIL\n"); }

    int reclaimable = gc_selector_get_reclaimable_pages(&gc, 1);
    if (reclaimable == 54) { printf("Test 3 (reclaimable pages): PASS\n"); passed++; }
    else { printf("Test 3 (reclaimable pages): FAIL\n"); }

    gc_selector_decrement_valid(&gc, 0);
    gc_selector_decrement_valid(&gc, 0);
    gc_selector_increment_valid(&gc, 1);
    victim = gc_selector_select_victim(&gc, NULL, 0);
    if (victim == 3) { printf("Test 4 (after decrement): PASS\n"); passed++; }
    else { printf("Test 4 (after decrement): FAIL\n"); }

    gc_selector_destroy(&gc);
    printf("Score: %d/4\n", passed);
    return 0;
}
```

**Scoring:**
- Total: 4 points
- Pass threshold: 3/4 (75%)
'''

BASIC_IMPL["question_05.txt"] = r'''# Flash SSD Basic Implementation - Question 05
**Type:** UNIT_TEST
**Difficulty:** Medium
**Topics:** Flash SSD, Wear Leveling
**Language:** C

**Task:**
Implement a wear leveling tracker that monitors erase counts:

```c
#include <stdint.h>
#include <stdbool.h>
#include <stdlib.h>

typedef struct {
    uint32_t *erase_counts;
    int num_blocks;
    uint64_t total_erases;
} WearLevelingTracker;

void wl_tracker_init(WearLevelingTracker *tracker, int num_blocks);
void wl_tracker_record_erase(WearLevelingTracker *tracker, int block);
uint32_t wl_tracker_get_erase_count(WearLevelingTracker *tracker, int block);
int wl_tracker_get_min_erased_block(WearLevelingTracker *tracker);
int wl_tracker_get_max_erased_block(WearLevelingTracker *tracker);
bool wl_tracker_needs_wear_leveling(WearLevelingTracker *tracker, int threshold);
uint64_t wl_tracker_get_total_erases(WearLevelingTracker *tracker);
void wl_tracker_destroy(WearLevelingTracker *tracker);
```

**Test Harness:**
```c
#include <stdio.h>
#include <stdint.h>
#include <stdbool.h>
#include <stdlib.h>

typedef struct {
    uint32_t *erase_counts;
    int num_blocks;
    uint64_t total_erases;
} WearLevelingTracker;

__STUDENT_CODE__

int main() {
    WearLevelingTracker tracker;
    int passed = 0;
    wl_tracker_init(&tracker, 4);

    if (wl_tracker_get_erase_count(&tracker, 0) == 0) { printf("Test 1 (initial count): PASS\n"); passed++; }
    else { printf("Test 1 (initial count): FAIL\n"); }

    wl_tracker_record_erase(&tracker, 0);
    wl_tracker_record_erase(&tracker, 0);
    wl_tracker_record_erase(&tracker, 1);
    if (wl_tracker_get_erase_count(&tracker, 0) == 2) { printf("Test 2 (erase count): PASS\n"); passed++; }
    else { printf("Test 2 (erase count): FAIL\n"); }

    if (wl_tracker_get_min_erased_block(&tracker) == 2) { printf("Test 3 (min erased block): PASS\n"); passed++; }
    else { printf("Test 3 (min erased block): FAIL\n"); }

    if (wl_tracker_get_max_erased_block(&tracker) == 0) { printf("Test 4 (max erased block): PASS\n"); passed++; }
    else { printf("Test 4 (max erased block): FAIL\n"); }

    if (wl_tracker_needs_wear_leveling(&tracker, 1) == true) { printf("Test 5 (needs WL): PASS\n"); passed++; }
    else { printf("Test 5 (needs WL): FAIL\n"); }

    wl_tracker_record_erase(&tracker, 2);
    wl_tracker_record_erase(&tracker, 3);
    if (wl_tracker_get_total_erases(&tracker) == 5) { printf("Test 6 (total erases): PASS\n"); passed++; }
    else { printf("Test 6 (total erases): FAIL\n"); }

    wl_tracker_destroy(&tracker);
    printf("Score: %d/6\n", passed);
    return 0;
}
```

**Scoring:**
- Total: 6 points
- Pass threshold: 5/6 (83%)
'''

BASIC_IMPL["question_06.txt"] = r'''# Flash SSD Basic Implementation - Question 06
**Type:** UNIT_TEST
**Difficulty:** Medium
**Topics:** Flash SSD, TRIM, Address Mapping
**Language:** C

**Task:**
Implement a TRIM command handler for an SSD FTL:

```c
#include <stdint.h>
#include <stdbool.h>
#include <stdlib.h>

typedef struct {
    int32_t *l2p_map;
    bool *trimmed;
    int num_logical_pages;
    int trimmed_count;
} TRIMHandler;

void trim_handler_init(TRIMHandler *handler, int num_logical_pages);
void trim_handler_map_page(TRIMHandler *handler, int logical_page, int physical_page);
int trim_handler_get_physical_page(TRIMHandler *handler, int logical_page);
int trim_handler_trim(TRIMHandler *handler, int logical_page);
int trim_handler_trim_range(TRIMHandler *handler, int start_lpage, int count, int *freed_pages);
bool trim_handler_is_trimmed(TRIMHandler *handler, int logical_page);
int trim_handler_get_trimmed_count(TRIMHandler *handler);
void trim_handler_destroy(TRIMHandler *handler);
```

**Test Harness:**
```c
#include <stdio.h>
#include <stdint.h>
#include <stdbool.h>
#include <stdlib.h>

typedef struct {
    int32_t *l2p_map;
    bool *trimmed;
    int num_logical_pages;
    int trimmed_count;
} TRIMHandler;

__STUDENT_CODE__

int main() {
    TRIMHandler handler;
    int passed = 0;
    trim_handler_init(&handler, 100);

    trim_handler_map_page(&handler, 0, 10);
    trim_handler_map_page(&handler, 1, 11);
    trim_handler_map_page(&handler, 2, 12);

    if (trim_handler_get_physical_page(&handler, 0) == 10) { printf("Test 1 (get physical): PASS\n"); passed++; }
    else { printf("Test 1 (get physical): FAIL\n"); }

    if (trim_handler_get_physical_page(&handler, 5) == -1) { printf("Test 2 (unmapped): PASS\n"); passed++; }
    else { printf("Test 2 (unmapped): FAIL\n"); }

    int freed = trim_handler_trim(&handler, 0);
    if (freed == 10) { printf("Test 3 (trim returns freed): PASS\n"); passed++; }
    else { printf("Test 3 (trim returns freed): FAIL\n"); }

    if (trim_handler_get_physical_page(&handler, 0) == -1) { printf("Test 4 (after trim): PASS\n"); passed++; }
    else { printf("Test 4 (after trim): FAIL\n"); }

    if (trim_handler_is_trimmed(&handler, 0) == true) { printf("Test 5 (is trimmed): PASS\n"); passed++; }
    else { printf("Test 5 (is trimmed): FAIL\n"); }

    if (trim_handler_is_trimmed(&handler, 1) == false) { printf("Test 6 (not trimmed): PASS\n"); passed++; }
    else { printf("Test 6 (not trimmed): FAIL\n"); }

    if (trim_handler_trim(&handler, 0) == -1) { printf("Test 7 (already trimmed): PASS\n"); passed++; }
    else { printf("Test 7 (already trimmed): FAIL\n"); }

    int freed_pages[10];
    int count = trim_handler_trim_range(&handler, 1, 2, freed_pages);
    if (count == 2) { printf("Test 8 (trim range): PASS\n"); passed++; }
    else { printf("Test 8 (trim range): FAIL\n"); }

    if (trim_handler_get_trimmed_count(&handler) == 3) { printf("Test 9 (trimmed count): PASS\n"); passed++; }
    else { printf("Test 9 (trimmed count): FAIL\n"); }

    trim_handler_destroy(&handler);
    printf("Score: %d/9\n", passed);
    return 0;
}
```

**Scoring:**
- Total: 9 points
- Pass threshold: 7/9 (78%)
'''

BASIC_IMPL["question_07.txt"] = r'''# Flash SSD Basic Implementation - Question 07
**Type:** UNIT_TEST
**Difficulty:** Medium
**Topics:** Flash SSD, Block-Level FTL
**Language:** C

**Task:**
Implement a block-level FTL with direct mapping:

```c
#include <stdint.h>
#include <stdbool.h>
#include <stdlib.h>
#include <string.h>

#define MAX_DATA_LEN 64

typedef struct {
    char ***block_data;
    bool **page_written;
    int *block_writes;
    int num_logical_blocks;
    int num_physical_blocks;
    int pages_per_block;
    int total_flash_writes;
    int host_writes;
} BlockLevelFTL;

void block_ftl_init(BlockLevelFTL *ftl, int num_log_blocks, int num_phys_blocks, int pages_per_block);
bool block_ftl_write_page(BlockLevelFTL *ftl, int logical_block, int page_offset, const char *data);
char* block_ftl_read_page(BlockLevelFTL *ftl, int logical_block, int page_offset);
int block_ftl_get_block_writes(BlockLevelFTL *ftl, int physical_block);
int block_ftl_get_total_flash_writes(BlockLevelFTL *ftl);
double block_ftl_get_write_amplification(BlockLevelFTL *ftl);
void block_ftl_destroy(BlockLevelFTL *ftl);
```

**Test Harness:**
```c
#include <stdio.h>
#include <stdint.h>
#include <stdbool.h>
#include <stdlib.h>
#include <string.h>

#define MAX_DATA_LEN 64

typedef struct {
    char ***block_data;
    bool **page_written;
    int *block_writes;
    int num_logical_blocks;
    int num_physical_blocks;
    int pages_per_block;
    int total_flash_writes;
    int host_writes;
} BlockLevelFTL;

__STUDENT_CODE__

int main() {
    BlockLevelFTL ftl;
    int passed = 0;
    block_ftl_init(&ftl, 4, 4, 4);

    block_ftl_write_page(&ftl, 0, 0, "A");
    block_ftl_write_page(&ftl, 0, 1, "B");

    char *data = block_ftl_read_page(&ftl, 0, 0);
    if (data && strcmp(data, "A") == 0) { printf("Test 1 (read A): PASS\n"); passed++; }
    else { printf("Test 1 (read A): FAIL\n"); }

    data = block_ftl_read_page(&ftl, 0, 1);
    if (data && strcmp(data, "B") == 0) { printf("Test 2 (read B): PASS\n"); passed++; }
    else { printf("Test 2 (read B): FAIL\n"); }

    if (block_ftl_get_total_flash_writes(&ftl) == 2) { printf("Test 3 (flash writes): PASS\n"); passed++; }
    else { printf("Test 3 (flash writes): FAIL\n"); }

    block_ftl_write_page(&ftl, 0, 0, "A2");
    data = block_ftl_read_page(&ftl, 0, 0);
    if (data && strcmp(data, "A2") == 0) { printf("Test 4 (read A2): PASS\n"); passed++; }
    else { printf("Test 4 (read A2): FAIL\n"); }

    data = block_ftl_read_page(&ftl, 0, 1);
    if (data && strcmp(data, "B") == 0) { printf("Test 5 (B still valid): PASS\n"); passed++; }
    else { printf("Test 5 (B still valid): FAIL\n"); }

    block_ftl_destroy(&ftl);
    printf("Score: %d/5\n", passed);
    return 0;
}
```

**Scoring:**
- Total: 5 points
- Pass threshold: 4/5 (80%)
'''

BASIC_IMPL["question_08.txt"] = r'''# Flash SSD Basic Implementation - Question 08
**Type:** UNIT_TEST
**Difficulty:** Easy
**Topics:** Flash SSD, Free Page Allocator
**Language:** C

**Task:**
Implement a free page allocator for SSD with sequential allocation:

```c
#include <stdint.h>
#include <stdbool.h>
#include <stdlib.h>

typedef struct {
    bool *page_free;
    int num_blocks;
    int pages_per_block;
    int current_block;
    int current_page;
    int free_count;
} FreePageAllocator;

void allocator_init(FreePageAllocator *alloc, int num_blocks, int pages_per_block);
bool allocator_allocate(FreePageAllocator *alloc, int *block_num, int *page_num);
void allocator_free_block(FreePageAllocator *alloc, int block);
int allocator_get_free_count(FreePageAllocator *alloc);
int allocator_get_current_block(FreePageAllocator *alloc);
bool allocator_is_block_full(FreePageAllocator *alloc, int block);
void allocator_destroy(FreePageAllocator *alloc);
```

**Test Harness:**
```c
#include <stdio.h>
#include <stdint.h>
#include <stdbool.h>
#include <stdlib.h>

typedef struct {
    bool *page_free;
    int num_blocks;
    int pages_per_block;
    int current_block;
    int current_page;
    int free_count;
} FreePageAllocator;

__STUDENT_CODE__

int main() {
    FreePageAllocator alloc;
    int passed = 0;
    allocator_init(&alloc, 4, 4);

    if (allocator_get_free_count(&alloc) == 16) { printf("Test 1 (initial free count): PASS\n"); passed++; }
    else { printf("Test 1 (initial free count): FAIL\n"); }

    int b, p;
    allocator_allocate(&alloc, &b, &p);
    if (b == 0 && p == 0) { printf("Test 2 (first alloc): PASS\n"); passed++; }
    else { printf("Test 2 (first alloc): FAIL\n"); }

    allocator_allocate(&alloc, &b, &p);
    allocator_allocate(&alloc, &b, &p);
    allocator_allocate(&alloc, &b, &p);
    if (allocator_is_block_full(&alloc, 0) == true) { printf("Test 3 (block full): PASS\n"); passed++; }
    else { printf("Test 3 (block full): FAIL\n"); }

    allocator_allocate(&alloc, &b, &p);
    if (b == 1 && p == 0) { printf("Test 4 (next block): PASS\n"); passed++; }
    else { printf("Test 4 (next block): FAIL\n"); }

    if (allocator_get_free_count(&alloc) == 11) { printf("Test 5 (free count): PASS\n"); passed++; }
    else { printf("Test 5 (free count): FAIL\n"); }

    allocator_free_block(&alloc, 0);
    if (allocator_get_free_count(&alloc) == 15) { printf("Test 6 (after free): PASS\n"); passed++; }
    else { printf("Test 6 (after free): FAIL\n"); }

    allocator_destroy(&alloc);
    printf("Score: %d/6\n", passed);
    return 0;
}
```

**Scoring:**
- Total: 6 points
- Pass threshold: 5/6 (83%)
'''

BASIC_IMPL["question_09.txt"] = r'''# Flash SSD Basic Implementation - Question 09
**Type:** UNIT_TEST
**Difficulty:** Hard
**Topics:** Flash SSD, Hybrid FTL, Log Blocks
**Language:** C

**Task:**
Implement a simplified hybrid mapping FTL with log blocks:

```c
#include <stdint.h>
#include <stdbool.h>
#include <stdlib.h>
#include <string.h>

#define MAX_DATA_LEN 64

typedef struct {
    char ***data_blocks;
    char ***log_blocks;
    int *log_lba;
    int *log_offset;
    int num_data_blocks;
    int num_log_blocks;
    int pages_per_block;
    int log_write_ptr;
    int total_log_pages;
} HybridFTL;

void hybrid_ftl_init(HybridFTL *ftl, int num_data_blocks, int num_log_blocks, int pages_per_block);
bool hybrid_ftl_write(HybridFTL *ftl, int logical_block, int page_offset, const char *data);
char* hybrid_ftl_read(HybridFTL *ftl, int logical_block, int page_offset);
int hybrid_ftl_merge(HybridFTL *ftl, int logical_block);
double hybrid_ftl_get_log_usage(HybridFTL *ftl);
bool hybrid_ftl_needs_merge(HybridFTL *ftl);
void hybrid_ftl_destroy(HybridFTL *ftl);
```

**Test Harness:**
```c
#include <stdio.h>
#include <stdint.h>
#include <stdbool.h>
#include <stdlib.h>
#include <string.h>

#define MAX_DATA_LEN 64

typedef struct {
    char ***data_blocks;
    char ***log_blocks;
    int *log_lba;
    int *log_offset;
    int num_data_blocks;
    int num_log_blocks;
    int pages_per_block;
    int log_write_ptr;
    int total_log_pages;
} HybridFTL;

__STUDENT_CODE__

int main() {
    HybridFTL ftl;
    int passed = 0;
    hybrid_ftl_init(&ftl, 4, 2, 4);

    hybrid_ftl_write(&ftl, 0, 0, "A");
    hybrid_ftl_write(&ftl, 0, 1, "B");

    char *data = hybrid_ftl_read(&ftl, 0, 0);
    if (data && strcmp(data, "A") == 0) { printf("Test 1 (read A): PASS\n"); passed++; }
    else { printf("Test 1 (read A): FAIL\n"); }

    hybrid_ftl_write(&ftl, 0, 0, "A2");
    data = hybrid_ftl_read(&ftl, 0, 0);
    if (data && strcmp(data, "A2") == 0) { printf("Test 2 (read A2): PASS\n"); passed++; }
    else { printf("Test 2 (read A2): FAIL\n"); }

    data = hybrid_ftl_read(&ftl, 0, 1);
    if (data && strcmp(data, "B") == 0) { printf("Test 3 (read B): PASS\n"); passed++; }
    else { printf("Test 3 (read B): FAIL\n"); }

    if (hybrid_ftl_get_log_usage(&ftl) > 0) { printf("Test 4 (log usage): PASS\n"); passed++; }
    else { printf("Test 4 (log usage): FAIL\n"); }

    hybrid_ftl_destroy(&ftl);
    printf("Score: %d/4\n", passed);
    return 0;
}
```

**Scoring:**
- Total: 4 points
- Pass threshold: 3/4 (75%)
'''

BASIC_IMPL["question_10.txt"] = r'''# Flash SSD Basic Implementation - Question 10
**Type:** UNIT_TEST
**Difficulty:** Easy
**Topics:** Flash SSD, Over-Provisioning
**Language:** C

**Task:**
Implement an over-provisioning manager:

```c
#include <stdint.h>
#include <stdbool.h>
#include <stdlib.h>

typedef struct {
    int total_blocks;
    int user_blocks;
    int reserved_blocks;
    bool *user_block_free;
    bool *reserved_block_free;
    int free_user_count;
    int free_reserved_count;
} OverProvisioningManager;

void op_manager_init(OverProvisioningManager *mgr, int total_blocks, double op_percentage);
int op_manager_get_user_blocks(OverProvisioningManager *mgr);
int op_manager_get_reserved_blocks(OverProvisioningManager *mgr);
int op_manager_allocate_user_block(OverProvisioningManager *mgr);
int op_manager_allocate_reserved_block(OverProvisioningManager *mgr);
void op_manager_return_block(OverProvisioningManager *mgr, int block);
int op_manager_get_free_user_blocks(OverProvisioningManager *mgr);
void op_manager_destroy(OverProvisioningManager *mgr);
```

**Test Harness:**
```c
#include <stdio.h>
#include <stdint.h>
#include <stdbool.h>
#include <stdlib.h>

typedef struct {
    int total_blocks;
    int user_blocks;
    int reserved_blocks;
    bool *user_block_free;
    bool *reserved_block_free;
    int free_user_count;
    int free_reserved_count;
} OverProvisioningManager;

__STUDENT_CODE__

int main() {
    OverProvisioningManager mgr;
    int passed = 0;
    op_manager_init(&mgr, 128, 0.28);

    if (op_manager_get_user_blocks(&mgr) == 100) { printf("Test 1 (user blocks): PASS\n"); passed++; }
    else { printf("Test 1 (user blocks): FAIL\n"); }

    if (op_manager_get_reserved_blocks(&mgr) == 28) { printf("Test 2 (reserved blocks): PASS\n"); passed++; }
    else { printf("Test 2 (reserved blocks): FAIL\n"); }

    if (op_manager_get_free_user_blocks(&mgr) == 100) { printf("Test 3 (free user blocks): PASS\n"); passed++; }
    else { printf("Test 3 (free user blocks): FAIL\n"); }

    int b1 = op_manager_allocate_user_block(&mgr);
    if (b1 == 0) { printf("Test 4 (allocate user): PASS\n"); passed++; }
    else { printf("Test 4 (allocate user): FAIL\n"); }

    op_manager_allocate_user_block(&mgr);
    if (op_manager_get_free_user_blocks(&mgr) == 98) { printf("Test 5 (after alloc): PASS\n"); passed++; }
    else { printf("Test 5 (after alloc): FAIL\n"); }

    op_manager_return_block(&mgr, 0);
    if (op_manager_get_free_user_blocks(&mgr) == 99) { printf("Test 6 (after return): PASS\n"); passed++; }
    else { printf("Test 6 (after return): FAIL\n"); }

    op_manager_destroy(&mgr);
    printf("Score: %d/6\n", passed);
    return 0;
}
```

**Scoring:**
- Total: 6 points
- Pass threshold: 5/6 (83%)
'''

BASIC_IMPL["question_11.txt"] = r'''# Flash SSD Basic Implementation - Question 11
**Type:** UNIT_TEST
**Difficulty:** Hard
**Topics:** Flash SSD, Garbage Collection
**Language:** C

**Task:**
Implement a simple garbage collector for SSD:

```c
#include <stdint.h>
#include <stdbool.h>
#include <stdlib.h>

typedef struct {
    bool *page_valid;
    int *page_lba;
    int num_blocks;
    int pages_per_block;
} SimpleGC;

typedef struct {
    int lba;
    int block;
    int page;
} ValidPage;

void gc_init(SimpleGC *gc, int num_blocks, int pages_per_block);
void gc_set_page_valid(SimpleGC *gc, int block, int page, int logical_addr);
void gc_set_page_invalid(SimpleGC *gc, int block, int page);
int gc_collect_block(SimpleGC *gc, int block, ValidPage *valid_pages);
int gc_select_victim(SimpleGC *gc);
int gc_get_valid_count(SimpleGC *gc, int block);
void gc_destroy(SimpleGC *gc);
```

**Test Harness:**
```c
#include <stdio.h>
#include <stdint.h>
#include <stdbool.h>
#include <stdlib.h>

typedef struct {
    bool *page_valid;
    int *page_lba;
    int num_blocks;
    int pages_per_block;
} SimpleGC;

typedef struct {
    int lba;
    int block;
    int page;
} ValidPage;

__STUDENT_CODE__

int main() {
    SimpleGC gc;
    int passed = 0;
    gc_init(&gc, 4, 4);

    gc_set_page_valid(&gc, 0, 0, 100);
    gc_set_page_valid(&gc, 0, 1, 101);
    gc_set_page_invalid(&gc, 0, 0);
    gc_set_page_valid(&gc, 1, 0, 102);

    int victim = gc_select_victim(&gc);
    if (victim == 0) { printf("Test 1 (select victim): PASS\n"); passed++; }
    else { printf("Test 1 (select victim): FAIL\n"); }

    ValidPage valid_pages[4];
    int count = gc_collect_block(&gc, 0, valid_pages);
    if (count == 1) { printf("Test 2 (collect count): PASS\n"); passed++; }
    else { printf("Test 2 (collect count): FAIL\n"); }

    victim = gc_select_victim(&gc);
    if (victim == -1) { printf("Test 3 (no victim): PASS\n"); passed++; }
    else { printf("Test 3 (no victim): FAIL\n"); }

    gc_destroy(&gc);
    printf("Score: %d/3\n", passed);
    return 0;
}
```

**Scoring:**
- Total: 3 points
- Pass threshold: 2/3 (67%)
'''

# ============= DEBUGGING QUESTIONS =============

DEBUGGING = {}

DEBUGGING["question_01.txt"] = r'''# Flash SSD Debugging - Question 01
**Type:** LINE_IDENTIFICATION + FIX_IMPLEMENTATION
**Difficulty:** Hard
**Topics:** Flash SSD, FTL, Mapping Table Corruption
**Language:** C

**Context:**
The following FTL write function has a bug that causes data loss after power failure.
The mapping table is updated in memory but never persisted to flash.

**Buggy Code:**
```c
  1  #include <stdint.h>
  2  #include <stdbool.h>
  3
  4  #define INVALID_PPA -1
  5
  6  typedef struct {
  7      int64_t *l2p_map;
  8      int64_t next_free_page;
  9  } FTL;
 10
 11  int64_t get_free_page(FTL *ftl) {
 12      return ftl->next_free_page++;
 13  }
 14
 15  void nand_write(int64_t ppa, void *data) { /* write to flash */ }
 16  void mark_invalid(FTL *ftl, int64_t ppa) { /* mark page invalid */ }
 17
 18  int ftl_write(FTL *ftl, uint64_t lba, void *data) {
 19      int64_t old_ppa = ftl->l2p_map[lba];
 20      int64_t new_ppa = get_free_page(ftl);
 21
 22      nand_write(new_ppa, data);
 23
 24      ftl->l2p_map[lba] = new_ppa;          /* LINE 24: BUG - not persisted! */
 25
 26      if (old_ppa != INVALID_PPA) {
 27          mark_invalid(ftl, old_ppa);
 28      }
 29
 30      return 0;
 31  }
```

**Question 1:** Which line contains the bug?

**Expected Answer:** Line 24

**Question 2:** Provide the corrected code.

**Expected Fix:**
```c
 18  int ftl_write(FTL *ftl, uint64_t lba, void *data) {
 19      int64_t old_ppa = ftl->l2p_map[lba];
 20      int64_t new_ppa = get_free_page(ftl);
 21
 22      nand_write_with_metadata(new_ppa, data, lba);
 23
 24      log_mapping_change(ftl, lba, old_ppa, new_ppa);
 25
 26      ftl->l2p_map[lba] = new_ppa;
 27
 28      if (old_ppa != INVALID_PPA) {
 29          mark_invalid(ftl, old_ppa);
 30      }
 31
 32      return 0;
 33  }
```

**Test Harness:**
```c
#include <stdio.h>
#include <stdint.h>
#include <stdbool.h>
#include <stdlib.h>
#include <string.h>

#define INVALID_PPA -1
#define NUM_PAGES 100

typedef struct {
    int64_t *l2p_map;
    int64_t next_free_page;
    int64_t *log_entries;
    int log_count;
    bool power_lost;
} FTL;

static char *flash_data[NUM_PAGES];
static int64_t flash_lba[NUM_PAGES];

void nand_write_with_metadata(int64_t ppa, void *data, uint64_t lba) {
    flash_data[ppa] = strdup((char*)data);
    flash_lba[ppa] = lba;
}

void log_mapping_change(FTL *ftl, uint64_t lba, int64_t old_ppa, int64_t new_ppa) {
    ftl->log_entries[ftl->log_count++] = lba;
    ftl->log_entries[ftl->log_count++] = new_ppa;
}

void mark_invalid(FTL *ftl, int64_t ppa) { }

/* Student's fixed implementation */
__STUDENT_CODE__

void ftl_init(FTL *ftl) {
    ftl->l2p_map = calloc(NUM_PAGES, sizeof(int64_t));
    for (int i = 0; i < NUM_PAGES; i++) ftl->l2p_map[i] = INVALID_PPA;
    ftl->next_free_page = 0;
    ftl->log_entries = calloc(NUM_PAGES * 2, sizeof(int64_t));
    ftl->log_count = 0;
    ftl->power_lost = false;
}

void simulate_power_loss(FTL *ftl) {
    ftl->power_lost = true;
    for (int i = 0; i < NUM_PAGES; i++) ftl->l2p_map[i] = INVALID_PPA;
}

void recover_from_log(FTL *ftl) {
    for (int i = 0; i < ftl->log_count; i += 2) {
        int64_t lba = ftl->log_entries[i];
        int64_t ppa = ftl->log_entries[i + 1];
        ftl->l2p_map[lba] = ppa;
    }
}

int main() {
    FTL ftl;
    int passed = 0;

    ftl_init(&ftl);

    ftl_write(&ftl, 0, "TestData");

    if (ftl.log_count >= 2) {
        printf("Test 1 (logging enabled): PASS\n"); passed++;
    } else {
        printf("Test 1 (logging enabled): FAIL\n");
    }

    simulate_power_loss(&ftl);
    recover_from_log(&ftl);

    if (ftl.l2p_map[0] != INVALID_PPA) {
        printf("Test 2 (recovery works): PASS\n"); passed++;
    } else {
        printf("Test 2 (recovery works): FAIL\n");
    }

    ftl_init(&ftl);
    ftl_write(&ftl, 5, "Data5");
    ftl_write(&ftl, 5, "Data5v2");
    simulate_power_loss(&ftl);
    recover_from_log(&ftl);

    if (ftl.l2p_map[5] != INVALID_PPA) {
        printf("Test 3 (overwrite recovery): PASS\n"); passed++;
    } else {
        printf("Test 3 (overwrite recovery): FAIL\n");
    }

    printf("Score: %d/3\n", passed);
    return 0;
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
    return {"score": score, "line_correct": "24" in line_answer, "tests_passed": result.passed}
```

**Scoring:**
- Line identification: 30%
- Compilation: 20%
- Test cases: 50%
'''

DEBUGGING["question_02.txt"] = r'''# Flash SSD Debugging - Question 02
**Type:** LINE_IDENTIFICATION + FIX_IMPLEMENTATION
**Difficulty:** Hard
**Topics:** Flash SSD, Garbage Collection, Livelock
**Language:** C

**Context:**
The garbage collection code can cause a livelock because GC writes trigger more GC.

**Buggy Code:**
```c
  1  #include <stdint.h>
  2  #include <stdbool.h>
  3
  4  #define PAGES_PER_BLOCK 64
  5  #define GC_THRESHOLD 10
  6
  7  typedef struct {
  8      int free_pages;
  9      bool *page_valid;
 10  } FTL;
 11
 12  bool is_valid(FTL *ftl, int block, int page);
 13  void *nand_read(int block, int page);
 14  int get_lba(FTL *ftl, int block, int page);
 15  void nand_erase(int block);
 16  int select_victim_block(FTL *ftl);
 17
 18  int ftl_write(FTL *ftl, uint64_t lba, void *data);
 19
 20  int gc_collect_block(FTL *ftl, int block) {
 21      for (int page = 0; page < PAGES_PER_BLOCK; page++) {
 22          if (is_valid(ftl, block, page)) {
 23              void *data = nand_read(block, page);
 24              uint64_t lba = get_lba(ftl, block, page);
 25              ftl_write(ftl, lba, data);  /* LINE 25: BUG - may trigger more GC! */
 26          }
 27      }
 28      nand_erase(block);
 29      return 0;
 30  }
 31
 32  void check_gc_needed(FTL *ftl) {
 33      if (ftl->free_pages < GC_THRESHOLD) {
 34          int victim = select_victim_block(ftl);
 35          gc_collect_block(ftl, victim);
 36      }
 37  }
```

**Question 1:** Which line contains the bug?

**Expected Answer:** Line 25

**Question 2:** What is the solution?

**Expected Answer:** Use a reserved free pool for GC writes that doesn't trigger more GC.

**Test Harness:**
```c
#include <stdio.h>
#include <stdint.h>
#include <stdbool.h>
#include <stdlib.h>

#define PAGES_PER_BLOCK 4
#define GC_THRESHOLD 2
#define NUM_BLOCKS 4

typedef struct {
    int free_pages;
    int reserved_pages;
    bool page_valid[NUM_BLOCKS * PAGES_PER_BLOCK];
    int gc_depth;
    int max_gc_depth;
} FTL;

bool is_valid(FTL *ftl, int block, int page) {
    return ftl->page_valid[block * PAGES_PER_BLOCK + page];
}

void *nand_read(int block, int page) { return NULL; }
int get_lba(FTL *ftl, int block, int page) { return block * PAGES_PER_BLOCK + page; }
void nand_erase(int block) { }
int select_victim_block(FTL *ftl) { return 0; }

/* Student's fixed implementation */
__STUDENT_CODE__

void ftl_init(FTL *ftl) {
    ftl->free_pages = NUM_BLOCKS * PAGES_PER_BLOCK;
    ftl->reserved_pages = PAGES_PER_BLOCK;
    for (int i = 0; i < NUM_BLOCKS * PAGES_PER_BLOCK; i++) ftl->page_valid[i] = false;
    ftl->gc_depth = 0;
    ftl->max_gc_depth = 0;
}

int main() {
    FTL ftl;
    int passed = 0;

    ftl_init(&ftl);
    ftl.free_pages = 1;
    ftl.page_valid[0] = true;
    ftl.page_valid[1] = true;

    gc_collect_block(&ftl, 0);

    if (ftl.max_gc_depth <= 1) {
        printf("Test 1 (no recursive GC): PASS\n"); passed++;
    } else {
        printf("Test 1 (no recursive GC): FAIL (depth=%d)\n", ftl.max_gc_depth);
    }

    ftl_init(&ftl);
    ftl.free_pages = 1;
    for (int i = 0; i < PAGES_PER_BLOCK; i++) ftl.page_valid[i] = true;

    gc_collect_block(&ftl, 0);

    if (ftl.max_gc_depth <= 1) {
        printf("Test 2 (GC uses reserved): PASS\n"); passed++;
    } else {
        printf("Test 2 (GC uses reserved): FAIL\n");
    }

    printf("Score: %d/2\n", passed);
    return 0;
}
```

**Scoring:**
- Line identification: 30%
- Compilation: 20%
- Test cases: 50%
'''

DEBUGGING["question_03.txt"] = r'''# Flash SSD Debugging - Question 03
**Type:** LINE_IDENTIFICATION + FIX_IMPLEMENTATION
**Difficulty:** Medium
**Topics:** Flash SSD, Page State Transition
**Language:** C

**Context:**
The page programming function incorrectly allows programming INVALID pages.

**Buggy Code:**
```c
  1  #include <stdint.h>
  2  #include <stdbool.h>
  3
  4  typedef enum { ERASED, VALID, INVALID } PageState;
  5
  6  typedef struct {
  7      PageState *page_states;
  8      int id;
  9  } Block;
 10
 11  void nand_program(int block_id, int page_num, void *data);
 12
 13  bool program_page(Block *block, int page_num, void *data) {
 14      PageState state = block->page_states[page_num];
 15
 16      if (state == VALID) {                  /* LINE 16: BUG */
 17          return false;
 18      }
 19
 20      nand_program(block->id, page_num, data);
 21      block->page_states[page_num] = VALID;
 22      return true;
 23  }
 24
 25  bool invalidate_page(Block *block, int page_num) {
 26      if (block->page_states[page_num] != VALID) {
 27          return false;
 28      }
 29      block->page_states[page_num] = INVALID;
 30      return true;
 31  }
```

**Question 1:** Which line contains the bug?

**Expected Answer:** Line 16

**Question 2:** What is the correct fix?

**Expected Fix:**
```c
 16      if (state != ERASED) {
 17          return false;
 18      }
```

**Test Harness:**
```c
#include <stdio.h>
#include <stdint.h>
#include <stdbool.h>
#include <stdlib.h>

typedef enum { ERASED, VALID, INVALID } PageState;

typedef struct {
    PageState *page_states;
    int id;
    int pages_per_block;
} Block;

void nand_program(int block_id, int page_num, void *data) { }

/* Student's fixed implementation */
__STUDENT_CODE__

int main() {
    Block block;
    int passed = 0;
    block.pages_per_block = 4;
    block.page_states = calloc(4, sizeof(PageState));
    block.id = 0;

    if (program_page(&block, 0, "data") == true) {
        printf("Test 1 (program erased): PASS\n"); passed++;
    } else {
        printf("Test 1 (program erased): FAIL\n");
    }

    if (program_page(&block, 0, "data2") == false) {
        printf("Test 2 (no double program): PASS\n"); passed++;
    } else {
        printf("Test 2 (no double program): FAIL\n");
    }

    invalidate_page(&block, 0);

    if (program_page(&block, 0, "data3") == false) {
        printf("Test 3 (no program invalid): PASS\n"); passed++;
    } else {
        printf("Test 3 (no program invalid): FAIL\n");
    }

    if (program_page(&block, 1, "data4") == true) {
        printf("Test 4 (program fresh erased): PASS\n"); passed++;
    } else {
        printf("Test 4 (program fresh erased): FAIL\n");
    }

    free(block.page_states);
    printf("Score: %d/4\n", passed);
    return 0;
}
```

**Scoring:**
- Line identification: 30%
- Compilation: 20%
- Test cases: 50%
'''

DEBUGGING["question_04.txt"] = r'''# Flash SSD Debugging - Question 04
**Type:** LINE_IDENTIFICATION + FIX_IMPLEMENTATION
**Difficulty:** Medium
**Topics:** Flash SSD, Write Amplification
**Language:** C

**Context:**
The write amplification calculation is incorrect - GC writes are not counted.

**Buggy Code:**
```c
  1  #include <stdint.h>
  2  #include <stdbool.h>
  3
  4  typedef struct {
  5      uint64_t host_writes;
  6      uint64_t flash_writes;
  7      uint64_t gc_writes;
  8  } WAMonitor;
  9
 10  void record_host_write(WAMonitor *m, int pages) {
 11      m->host_writes += pages;
 12      m->flash_writes += pages;
 13  }
 14
 15  void record_gc_write(WAMonitor *m, int pages) {
 16      m->gc_writes += pages;
 17      /* LINE 17: BUG - GC writes not added to flash_writes! */
 18  }
 19
 20  double get_write_amplification(WAMonitor *m) {
 21      if (m->host_writes == 0) return 0;
 22      return (double)m->flash_writes / m->host_writes;
 23  }
```

**Question 1:** Which line contains the bug?

**Expected Answer:** Line 17 (or the record_gc_write function)

**Question 2:** Provide the corrected code.

**Test Harness:**
```c
#include <stdio.h>
#include <stdint.h>
#include <stdbool.h>
#include <math.h>

typedef struct {
    uint64_t host_writes;
    uint64_t flash_writes;
    uint64_t gc_writes;
} WAMonitor;

/* Student's fixed implementation */
__STUDENT_CODE__

int main() {
    WAMonitor m = {0, 0, 0};
    int passed = 0;

    record_host_write(&m, 100);
    double wa = get_write_amplification(&m);
    if (fabs(wa - 1.0) < 0.01) {
        printf("Test 1 (WA = 1.0): PASS\n"); passed++;
    } else {
        printf("Test 1 (WA = 1.0): FAIL (got %.2f)\n", wa);
    }

    record_gc_write(&m, 50);
    wa = get_write_amplification(&m);
    if (fabs(wa - 1.5) < 0.01) {
        printf("Test 2 (WA = 1.5): PASS\n"); passed++;
    } else {
        printf("Test 2 (WA = 1.5): FAIL (got %.2f)\n", wa);
    }

    record_host_write(&m, 100);
    record_gc_write(&m, 100);
    wa = get_write_amplification(&m);
    if (fabs(wa - 1.75) < 0.01) {
        printf("Test 3 (WA = 1.75): PASS\n"); passed++;
    } else {
        printf("Test 3 (WA = 1.75): FAIL (got %.2f)\n", wa);
    }

    printf("Score: %d/3\n", passed);
    return 0;
}
```

**Scoring:**
- Line identification: 30%
- Compilation: 20%
- Test cases: 50%
'''

DEBUGGING["question_05.txt"] = r'''# Flash SSD Debugging - Question 05
**Type:** LINE_IDENTIFICATION + FIX_IMPLEMENTATION
**Difficulty:** Medium
**Topics:** Flash SSD, Wear Leveling
**Language:** C

**Context:**
The wear leveling algorithm swaps blocks but doesn't consider data hotness.

**Buggy Code:**
```c
  1  #include <stdint.h>
  2  #include <stdbool.h>
  3
  4  typedef struct {
  5      uint32_t *erase_counts;
  6      int num_blocks;
  7      int threshold;
  8  } WearLeveler;
  9
 10  void swap_data(int block1, int block2);
 11
 12  void check_wear_leveling(WearLeveler *wl) {
 13      uint32_t max_ec = 0, min_ec = UINT32_MAX;
 14      int hot_block = 0, cold_block = 0;
 15
 16      for (int i = 0; i < wl->num_blocks; i++) {
 17          if (wl->erase_counts[i] > max_ec) {
 18              max_ec = wl->erase_counts[i];
 19              hot_block = i;
 20          }
 21          if (wl->erase_counts[i] < min_ec) {
 22              min_ec = wl->erase_counts[i];
 23              cold_block = i;
 24          }
 25      }
 26
 27      if (max_ec - min_ec < wl->threshold) {   /* LINE 27 */
 28          return;
 29      }
 30
 31      swap_data(hot_block, cold_block);        /* LINE 31: Problem area */
 32  }
```

**Question 1:** What is the problem with this wear leveling algorithm?

**Expected Answer:** The algorithm only looks at erase counts, not data hotness. After swapping, hot data ends up on the cold block, causing it to wear out quickly.

**Test Harness:**
```c
#include <stdio.h>
#include <stdint.h>
#include <stdbool.h>
#include <stdlib.h>

typedef struct {
    uint32_t *erase_counts;
    uint32_t *data_update_freq;
    int num_blocks;
    int threshold;
} WearLeveler;

static int swap_count = 0;

void swap_data(int block1, int block2) {
    swap_count++;
}

/* Student's fixed implementation */
__STUDENT_CODE__

int main() {
    WearLeveler wl;
    int passed = 0;
    wl.num_blocks = 4;
    wl.threshold = 100;
    wl.erase_counts = calloc(4, sizeof(uint32_t));
    wl.data_update_freq = calloc(4, sizeof(uint32_t));

    wl.erase_counts[0] = 500;
    wl.erase_counts[1] = 100;
    wl.erase_counts[2] = 200;
    wl.erase_counts[3] = 300;

    wl.data_update_freq[0] = 10;
    wl.data_update_freq[1] = 1000;
    wl.data_update_freq[2] = 5;
    wl.data_update_freq[3] = 20;

    swap_count = 0;
    check_wear_leveling(&wl);

    if (swap_count > 0) {
        printf("Test 1 (swap triggered): PASS\n"); passed++;
    } else {
        printf("Test 1 (swap triggered): FAIL\n");
    }

    wl.erase_counts[0] = 100;
    wl.erase_counts[1] = 105;
    wl.erase_counts[2] = 110;
    wl.erase_counts[3] = 115;

    swap_count = 0;
    check_wear_leveling(&wl);

    if (swap_count == 0) {
        printf("Test 2 (no swap needed): PASS\n"); passed++;
    } else {
        printf("Test 2 (no swap needed): FAIL\n");
    }

    free(wl.erase_counts);
    free(wl.data_update_freq);
    printf("Score: %d/2\n", passed);
    return 0;
}
```

**Scoring:**
- Line identification: 30%
- Compilation: 20%
- Test cases: 50%
'''

DEBUGGING["question_06.txt"] = r'''# Flash SSD Debugging - Question 06
**Type:** LINE_IDENTIFICATION + FIX_IMPLEMENTATION
**Difficulty:** Hard
**Topics:** Flash SSD, TRIM, Race Condition
**Language:** C

**Context:**
The TRIM handler has a race condition with concurrent writes.

**Buggy Code:**
```c
  1  #include <stdint.h>
  2  #include <stdbool.h>
  3
  4  #define INVALID_PPA -1
  5
  6  typedef struct {
  7      int64_t *l2p_map;
  8  } FTL;
  9
 10  void mark_page_invalid(FTL *ftl, int64_t ppa);
 11
 12  void handle_trim(FTL *ftl, uint64_t lba) {
 13      int64_t ppa = ftl->l2p_map[lba];         /* LINE 13: Read mapping */
 14
 15      if (ppa != INVALID_PPA) {
 16          /* Time gap - another thread could modify l2p_map[lba] */
 17          mark_page_invalid(ftl, ppa);          /* LINE 17 */
 18          ftl->l2p_map[lba] = INVALID_PPA;      /* LINE 18: BUG */
 19      }
 20  }
```

**Question 1:** What race condition exists?

**Expected Answer:** TRIM may invalidate a page from a concurrent write, losing new data.

**Question 2:** Provide a fix using atomic operations.

**Test Harness:**
```c
#include <stdio.h>
#include <stdint.h>
#include <stdbool.h>
#include <stdlib.h>

#define INVALID_PPA -1
#define NUM_PAGES 100

typedef struct {
    int64_t *l2p_map;
    int trim_success;
    int trim_skip;
} FTL;

void mark_page_invalid(FTL *ftl, int64_t ppa) { }

bool atomic_cas(int64_t *ptr, int64_t expected, int64_t desired) {
    if (*ptr == expected) {
        *ptr = desired;
        return true;
    }
    return false;
}

/* Student's fixed implementation */
__STUDENT_CODE__

int main() {
    FTL ftl;
    int passed = 0;
    ftl.l2p_map = calloc(NUM_PAGES, sizeof(int64_t));
    for (int i = 0; i < NUM_PAGES; i++) ftl.l2p_map[i] = INVALID_PPA;
    ftl.trim_success = 0;
    ftl.trim_skip = 0;

    ftl.l2p_map[5] = 100;
    handle_trim(&ftl, 5);

    if (ftl.l2p_map[5] == INVALID_PPA) {
        printf("Test 1 (trim works): PASS\n"); passed++;
    } else {
        printf("Test 1 (trim works): FAIL\n");
    }

    ftl.l2p_map[10] = 200;
    int64_t *ptr = &ftl.l2p_map[10];
    int64_t old = *ptr;
    *ptr = 300;

    if (!atomic_cas(ptr, old, INVALID_PPA)) {
        printf("Test 2 (CAS detects change): PASS\n"); passed++;
    } else {
        printf("Test 2 (CAS detects change): FAIL\n");
    }

    free(ftl.l2p_map);
    printf("Score: %d/2\n", passed);
    return 0;
}
```

**Scoring:**
- Line identification: 30%
- Compilation: 20%
- Test cases: 50%
'''

DEBUGGING["question_07.txt"] = r'''# Flash SSD Debugging - Question 07
**Type:** LINE_IDENTIFICATION + FIX_IMPLEMENTATION
**Difficulty:** Medium
**Topics:** Flash SSD, Erase Count Tracking
**Language:** C

**Context:**
The erase count is tracked for the wrong block.

**Buggy Code:**
```c
  1  #include <stdint.h>
  2  #include <stdbool.h>
  3
  4  typedef struct {
  5      uint32_t *erase_counts;
  6      int current_block;
  7      int num_blocks;
  8  } BlockManager;
  9
 10  void perform_erase(int block);
 11
 12  void erase_block(BlockManager *mgr, int block) {
 13      perform_erase(block);
 14      mgr->erase_counts[mgr->current_block]++;    /* LINE 14: BUG */
 15  }
 16
 17  int get_most_worn_block(BlockManager *mgr) {
 18      int max_idx = 0;
 19      for (int i = 1; i < mgr->num_blocks; i++) {
 20          if (mgr->erase_counts[i] > mgr->erase_counts[max_idx]) {
 21              max_idx = i;
 22          }
 23      }
 24      return max_idx;
 25  }
```

**Question 1:** Which line contains the bug?

**Expected Answer:** Line 14

**Test Harness:**
```c
#include <stdio.h>
#include <stdint.h>
#include <stdbool.h>
#include <stdlib.h>

typedef struct {
    uint32_t *erase_counts;
    int current_block;
    int num_blocks;
} BlockManager;

void perform_erase(int block) { }

/* Student's fixed implementation */
__STUDENT_CODE__

int main() {
    BlockManager mgr;
    int passed = 0;
    mgr.num_blocks = 8;
    mgr.current_block = 5;
    mgr.erase_counts = calloc(8, sizeof(uint32_t));

    erase_block(&mgr, 0);
    erase_block(&mgr, 1);
    erase_block(&mgr, 2);

    if (mgr.erase_counts[0] == 1 && mgr.erase_counts[1] == 1 && mgr.erase_counts[2] == 1) {
        printf("Test 1 (correct blocks): PASS\n"); passed++;
    } else {
        printf("Test 1 (correct blocks): FAIL\n");
    }

    if (mgr.erase_counts[5] == 0) {
        printf("Test 2 (current_block not incremented): PASS\n"); passed++;
    } else {
        printf("Test 2 (current_block not incremented): FAIL\n");
    }

    erase_block(&mgr, 0);
    erase_block(&mgr, 0);
    int most_worn = get_most_worn_block(&mgr);
    if (most_worn == 0) {
        printf("Test 3 (most worn correct): PASS\n"); passed++;
    } else {
        printf("Test 3 (most worn correct): FAIL (got %d)\n", most_worn);
    }

    free(mgr.erase_counts);
    printf("Score: %d/3\n", passed);
    return 0;
}
```

**Scoring:**
- Line identification: 30%
- Compilation: 20%
- Test cases: 50%
'''

DEBUGGING["question_08.txt"] = r'''# Flash SSD Debugging - Question 08
**Type:** LINE_IDENTIFICATION + FIX_IMPLEMENTATION
**Difficulty:** Hard
**Topics:** Flash SSD, Mapping Table Recovery
**Language:** C

**Context:**
The recovery code doesn't verify that the physical page still contains valid data.

**Buggy Code:**
```c
  1  #include <stdint.h>
  2  #include <stdbool.h>
  3
  4  typedef struct {
  5      int64_t *l2p_map;
  6      int num_pages;
  7  } FTL;
  8
  9  typedef struct {
 10      int type;
 11      uint64_t lba;
 12      int64_t new_ppa;
 13  } LogEntry;
 14
 15  #define MAPPING_UPDATE 1
 16
 17  void load_checkpoint(FTL *ftl);
 18  LogEntry* get_first_log_entry(FTL *ftl);
 19  LogEntry* get_next_log_entry(LogEntry *entry);
 20
 21  int recover_mapping_table(FTL *ftl) {
 22      load_checkpoint(ftl);
 23
 24      LogEntry *entry = get_first_log_entry(ftl);
 25      while (entry != NULL) {
 26          if (entry->type == MAPPING_UPDATE) {
 27              ftl->l2p_map[entry->lba] = entry->new_ppa;  /* LINE 27: BUG */
 28          }
 29          entry = get_next_log_entry(entry);
 30      }
 31      return 0;
 32  }
```

**Question 1:** What can go wrong during recovery?

**Expected Answer:** The new_ppa may have been erased/reused after the log entry was written.

**Test Harness:**
```c
#include <stdio.h>
#include <stdint.h>
#include <stdbool.h>
#include <stdlib.h>

#define MAPPING_UPDATE 1
#define NUM_PAGES 100

typedef struct {
    int64_t *l2p_map;
    int num_pages;
} FTL;

typedef struct {
    int type;
    uint64_t lba;
    int64_t new_ppa;
} LogEntry;

static LogEntry log_entries[10];
static int log_count = 0;
static int64_t page_lba[NUM_PAGES];
static bool page_valid[NUM_PAGES];

void load_checkpoint(FTL *ftl) {
    for (int i = 0; i < ftl->num_pages; i++) ftl->l2p_map[i] = -1;
}

LogEntry* get_first_log_entry(FTL *ftl) {
    return log_count > 0 ? &log_entries[0] : NULL;
}

LogEntry* get_next_log_entry(LogEntry *entry) {
    int idx = entry - log_entries;
    return (idx + 1 < log_count) ? &log_entries[idx + 1] : NULL;
}

int64_t read_lba_from_oob(int64_t ppa) {
    return page_lba[ppa];
}

bool is_page_valid(int64_t ppa) {
    return page_valid[ppa];
}

/* Student's fixed implementation */
__STUDENT_CODE__

int main() {
    FTL ftl;
    int passed = 0;
    ftl.num_pages = NUM_PAGES;
    ftl.l2p_map = calloc(NUM_PAGES, sizeof(int64_t));

    log_count = 1;
    log_entries[0] = (LogEntry){MAPPING_UPDATE, 5, 10};
    page_lba[10] = 5;
    page_valid[10] = true;

    recover_mapping_table(&ftl);
    if (ftl.l2p_map[5] == 10) {
        printf("Test 1 (valid recovery): PASS\n"); passed++;
    } else {
        printf("Test 1 (valid recovery): FAIL\n");
    }

    log_count = 1;
    log_entries[0] = (LogEntry){MAPPING_UPDATE, 7, 20};
    page_lba[20] = 99;
    page_valid[20] = true;

    load_checkpoint(&ftl);
    recover_mapping_table(&ftl);
    if (ftl.l2p_map[7] == -1) {
        printf("Test 2 (reject wrong lba): PASS\n"); passed++;
    } else {
        printf("Test 2 (reject wrong lba): FAIL\n");
    }

    free(ftl.l2p_map);
    printf("Score: %d/2\n", passed);
    return 0;
}
```

**Scoring:**
- Line identification: 30%
- Compilation: 20%
- Test cases: 50%
'''

DEBUGGING["question_09.txt"] = r'''# Flash SSD Debugging - Question 09
**Type:** LINE_IDENTIFICATION + FIX_IMPLEMENTATION
**Difficulty:** Hard
**Topics:** Flash SSD, Channel Deadlock
**Language:** C

**Context:**
The code can deadlock when GC needs a channel that's already locked.

**Buggy Code:**
```c
  1  #include <stdint.h>
  2  #include <stdbool.h>
  3  #include <pthread.h>
  4
  5  typedef struct {
  6      pthread_mutex_t *channel_locks;
  7      int num_channels;
  8  } FTL;
  9
 10  int get_channel(int64_t ppa);
 11  int get_block_channel(int victim);
 12  int select_victim_block(FTL *ftl);
 13  bool check_gc_needed(FTL *ftl);
 14  void execute_io(int channel, void *req);
 15
 16  void perform_gc(FTL *ftl) {
 17      int victim = select_victim_block(ftl);
 18      int victim_channel = get_block_channel(victim);
 19      pthread_mutex_lock(&ftl->channel_locks[victim_channel]);  /* LINE 19: BUG */
 20      /* GC operations */
 21      pthread_mutex_unlock(&ftl->channel_locks[victim_channel]);
 22  }
 23
 24  void submit_io(FTL *ftl, void *req, int64_t ppa) {
 25      int channel = get_channel(ppa);
 26      pthread_mutex_lock(&ftl->channel_locks[channel]);     /* LINE 26 */
 27
 28      if (check_gc_needed(ftl)) {
 29          perform_gc(ftl);  /* May need OTHER channels! */
 30      }
 31
 32      execute_io(channel, req);
 33      pthread_mutex_unlock(&ftl->channel_locks[channel]);
 34  }
```

**Question 1:** What concurrency bug exists?

**Expected Answer:** Deadlock when GC needs a channel that's already locked.

**Test Harness:**
```c
#include <stdio.h>
#include <stdint.h>
#include <stdbool.h>
#include <stdlib.h>

typedef struct {
    int *channel_locked;
    int num_channels;
    int deadlock_detected;
} FTL;

int get_channel(int64_t ppa) { return ppa % 4; }
int get_block_channel(int victim) { return victim % 4; }
int select_victim_block(FTL *ftl) { return 1; }

bool try_lock_channel(FTL *ftl, int channel) {
    if (ftl->channel_locked[channel]) {
        ftl->deadlock_detected = 1;
        return false;
    }
    ftl->channel_locked[channel] = 1;
    return true;
}

void unlock_channel(FTL *ftl, int channel) {
    ftl->channel_locked[channel] = 0;
}

/* Student's fixed implementation */
__STUDENT_CODE__

int main() {
    FTL ftl;
    int passed = 0;
    ftl.num_channels = 4;
    ftl.channel_locked = calloc(4, sizeof(int));
    ftl.deadlock_detected = 0;

    ftl.channel_locked[0] = 1;
    perform_gc(&ftl);

    if (ftl.deadlock_detected == 0) {
        printf("Test 1 (no deadlock): PASS\n"); passed++;
    } else {
        printf("Test 1 (no deadlock): FAIL\n");
    }

    ftl.deadlock_detected = 0;
    for (int i = 0; i < 4; i++) ftl.channel_locked[i] = 0;
    perform_gc(&ftl);

    if (ftl.deadlock_detected == 0) {
        printf("Test 2 (GC works): PASS\n"); passed++;
    } else {
        printf("Test 2 (GC works): FAIL\n");
    }

    free(ftl.channel_locked);
    printf("Score: %d/2\n", passed);
    return 0;
}
```

**Scoring:**
- Line identification: 30%
- Compilation: 20%
- Test cases: 50%
'''

DEBUGGING["question_10.txt"] = r'''# Flash SSD Debugging - Question 10
**Type:** LINE_IDENTIFICATION + FIX_IMPLEMENTATION
**Difficulty:** Medium
**Topics:** Flash SSD, Over-Provisioning Calculation
**Language:** C

**Context:**
The over-provisioning calculation is incorrect.

**Buggy Code:**
```c
  1  #include <stdint.h>
  2  #include <stdbool.h>
  3
  4  typedef struct {
  5      int total_blocks;
  6      int user_blocks;
  7      int reserved_blocks;
  8  } OPManager;
  9
 10  void op_init(OPManager *mgr, int total_blocks, double op_percent) {
 11      mgr->total_blocks = total_blocks;
 12      mgr->user_blocks = (int)(total_blocks * (1 - op_percent));  /* LINE 12: BUG */
 13      mgr->reserved_blocks = total_blocks - mgr->user_blocks;
 14  }
 15
 16  double get_op_ratio(OPManager *mgr) {
 17      return (double)mgr->reserved_blocks / mgr->user_blocks;
 18  }
```

**Question 1:** What is wrong with line 12?

**Expected Answer:** The OP percentage should be applied as division, not multiplication.

**Test Harness:**
```c
#include <stdio.h>
#include <stdint.h>
#include <stdbool.h>
#include <math.h>

typedef struct {
    int total_blocks;
    int user_blocks;
    int reserved_blocks;
} OPManager;

/* Student's fixed implementation */
__STUDENT_CODE__

int main() {
    OPManager mgr;
    int passed = 0;

    op_init(&mgr, 128, 0.28);

    if (mgr.user_blocks == 100) {
        printf("Test 1 (user blocks = 100): PASS\n"); passed++;
    } else {
        printf("Test 1 (user blocks = 100): FAIL (got %d)\n", mgr.user_blocks);
    }

    if (mgr.reserved_blocks == 28) {
        printf("Test 2 (reserved = 28): PASS\n"); passed++;
    } else {
        printf("Test 2 (reserved = 28): FAIL (got %d)\n", mgr.reserved_blocks);
    }

    double ratio = get_op_ratio(&mgr);
    if (fabs(ratio - 0.28) < 0.01) {
        printf("Test 3 (OP ratio = 0.28): PASS\n"); passed++;
    } else {
        printf("Test 3 (OP ratio = 0.28): FAIL (got %.2f)\n", ratio);
    }

    printf("Score: %d/3\n", passed);
    return 0;
}
```

**Scoring:**
- Line identification: 30%
- Compilation: 20%
- Test cases: 50%
'''

DEBUGGING["question_11.txt"] = r'''# Flash SSD Debugging - Question 11
**Type:** LINE_IDENTIFICATION + FIX_IMPLEMENTATION
**Difficulty:** Medium
**Topics:** Flash SSD, Read Disturb Counter Overflow
**Language:** C

**Context:**
The read counter can overflow, causing missed refresh thresholds.

**Buggy Code:**
```c
  1  #include <stdint.h>
  2  #include <stdbool.h>
  3
  4  #define READ_DISTURB_THRESHOLD 100000
  5
  6  typedef struct {
  7      uint16_t read_count;    /* LINE 7: BUG - Only 16 bits! */
  8      uint32_t last_erase;
  9  } BlockMetadata;
 10
 11  typedef struct {
 12      BlockMetadata *block_meta;
 13  } FTL;
 14
 15  void record_read(FTL *ftl, int block, int page) {
 16      ftl->block_meta[block].read_count++;
 17  }
 18
 19  bool needs_refresh(FTL *ftl, int block) {
 20      return ftl->block_meta[block].read_count > READ_DISTURB_THRESHOLD;
 21  }
```

**Question 1:** What bug exists with read_count tracking?

**Expected Answer:** Integer overflow - 16-bit counter wraps at 65536, missing threshold.

**Test Harness:**
```c
#include <stdio.h>
#include <stdint.h>
#include <stdbool.h>
#include <stdlib.h>

#define READ_DISTURB_THRESHOLD 100000

typedef struct {
    uint32_t read_count;
    uint32_t last_erase;
} BlockMetadata;

typedef struct {
    BlockMetadata *block_meta;
    int num_blocks;
} FTL;

/* Student's fixed implementation */
__STUDENT_CODE__

int main() {
    FTL ftl;
    int passed = 0;
    ftl.num_blocks = 4;
    ftl.block_meta = calloc(4, sizeof(BlockMetadata));

    for (int i = 0; i < 70000; i++) {
        record_read(&ftl, 0, 0);
    }

    if (ftl.block_meta[0].read_count == 70000) {
        printf("Test 1 (count = 70000): PASS\n"); passed++;
    } else {
        printf("Test 1 (count = 70000): FAIL (got %u)\n", ftl.block_meta[0].read_count);
    }

    for (int i = 0; i < 50000; i++) {
        record_read(&ftl, 0, 0);
    }

    if (needs_refresh(&ftl, 0) == true) {
        printf("Test 2 (needs refresh at 120000): PASS\n"); passed++;
    } else {
        printf("Test 2 (needs refresh at 120000): FAIL\n");
    }

    free(ftl.block_meta);
    printf("Score: %d/2\n", passed);
    return 0;
}
```

**Scoring:**
- Line identification: 30%
- Compilation: 20%
- Test cases: 50%
'''

DEBUGGING["question_12.txt"] = r'''# Flash SSD Debugging - Question 12
**Type:** LINE_IDENTIFICATION + FIX_IMPLEMENTATION
**Difficulty:** Medium
**Topics:** Flash SSD, Invalid Page Count
**Language:** C

**Context:**
The invalid count is not reset after erase.

**Buggy Code:**
```c
  1  #include <stdint.h>
  2  #include <stdbool.h>
  3
  4  typedef struct {
  5      int *invalid_counts;
  6      int pages_per_block;
  7      int num_blocks;
  8  } BlockManager;
  9
 10  void nand_erase(int block);
 11
 12  void invalidate_page(BlockManager *mgr, int block, int page) {
 13      mgr->invalid_counts[block]++;
 14  }
 15
 16  void erase_block(BlockManager *mgr, int block) {
 17      nand_erase(block);
 18      /* LINE 18: BUG - Invalid count not reset! */
 19  }
 20
 21  int get_invalid_count(BlockManager *mgr, int block) {
 22      return mgr->invalid_counts[block];
 23  }
 24
 25  int select_gc_victim(BlockManager *mgr) {
 26      int max_invalid = 0, victim = 0;
 27      for (int i = 0; i < mgr->num_blocks; i++) {
 28          if (mgr->invalid_counts[i] > max_invalid) {
 29              max_invalid = mgr->invalid_counts[i];
 30              victim = i;
 31          }
 32      }
 33      return victim;
 34  }
```

**Question 1:** What bug occurs after erasing a block?

**Expected Answer:** Invalid count not reset after erase, causing incorrect GC victim selection.

**Test Harness:**
```c
#include <stdio.h>
#include <stdint.h>
#include <stdbool.h>
#include <stdlib.h>

typedef struct {
    int *invalid_counts;
    int pages_per_block;
    int num_blocks;
} BlockManager;

void nand_erase(int block) { }

/* Student's fixed implementation */
__STUDENT_CODE__

int main() {
    BlockManager mgr;
    int passed = 0;
    mgr.num_blocks = 4;
    mgr.pages_per_block = 64;
    mgr.invalid_counts = calloc(4, sizeof(int));

    for (int i = 0; i < 200; i++) invalidate_page(&mgr, 0, i % 64);
    erase_block(&mgr, 0);

    if (get_invalid_count(&mgr, 0) == 0) {
        printf("Test 1 (reset after erase): PASS\n"); passed++;
    } else {
        printf("Test 1 (reset after erase): FAIL (got %d)\n", get_invalid_count(&mgr, 0));
    }

    for (int i = 0; i < 10; i++) invalidate_page(&mgr, 1, i);
    int victim = select_gc_victim(&mgr);
    if (victim == 1) {
        printf("Test 2 (correct victim): PASS\n"); passed++;
    } else {
        printf("Test 2 (correct victim): FAIL (got %d)\n", victim);
    }

    free(mgr.invalid_counts);
    printf("Score: %d/2\n", passed);
    return 0;
}
```

**Scoring:**
- Line identification: 30%
- Compilation: 20%
- Test cases: 50%
'''

def write_basic_impl():
    for filename, content in BASIC_IMPL.items():
        filepath = os.path.join(BASE_DIR, "basic_implementation", filename)
        with open(filepath, "w") as f:
            f.write(content)
        print(f"Wrote basic_implementation/{filename}")

def write_debugging():
    for filename, content in DEBUGGING.items():
        filepath = os.path.join(BASE_DIR, "debugging", filename)
        with open(filepath, "w") as f:
            f.write(content)
        print(f"Wrote debugging/{filename}")

if __name__ == "__main__":
    write_basic_impl()
    write_debugging()
    print("Done with basic_implementation and debugging!")
