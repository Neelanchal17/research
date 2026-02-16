#!/usr/bin/env python3
"""Script to fix crash_consistency debugging questions."""

import os

BASE = "/home/daixuan2/Storage-System-Design-Benchmark/synthetic_task_generation/generated_questions/claude-code-round0/crash_consistency"

debugging = {}

debugging["question_01.txt"] = '''## Task: Journal Commit Ordering Bug
**Language:** C
**Type:** LINE_IDENTIFICATION + FIX_IMPLEMENTATION
**Difficulty:** Hard
**Topics:** Crash Consistency, Journaling, Write Ordering

**Buggy Code:**

```c
#include <stdio.h>
#include <stdlib.h>
#include <stdbool.h>

typedef struct {
    int log_head;
    int log_start;
} Journal;

typedef struct {
    void *begin_block;
    void *blocks[64];
    int num_blocks;
    void *end_block;
    int *final_addrs;
} Transaction;

void write_block(int addr, void *data);
void wait_for_completion(void);

int journal_commit_transaction(Journal *j, Transaction *txn) {
    // Line 1: Write transaction begin and data
    write_block(j->log_head, txn->begin_block);
    for (int i = 0; i < txn->num_blocks; i++) {  // Line 2
        write_block(j->log_head + 1 + i, txn->blocks[i]);  // Line 3
    }
    write_block(j->log_head + 1 + txn->num_blocks, txn->end_block);  // Line 4: BUG HERE

    // Line 5: Checkpoint to final locations
    for (int i = 0; i < txn->num_blocks; i++) {  // Line 6
        write_block(txn->final_addrs[i], txn->blocks[i]);  // Line 7
    }
    return 0;  // Line 8
}
```

**Part 1 - LINE_IDENTIFICATION:**

Identify the line number where the bug occurs and explain why.

The bug is at Line 4. What is the critical issue?
A) Memory leak in transaction handling
B) Missing wait/barrier between journal writes and TxE write
C) Incorrect log head calculation
D) Missing checksum validation

**Expected Answer:** B

**Part 2 - FIX_IMPLEMENTATION:**

Provide the corrected implementation:

```c
__STUDENT_CODE__
```

**Test Harness:**

```c
#include <stdio.h>
#include <string.h>

int write_order[100];
int write_count = 0;
int barrier_positions[10];
int barrier_count = 0;

void write_block(int addr, void *data) { write_order[write_count++] = addr; }
void wait_for_completion(void) { barrier_positions[barrier_count++] = write_count; }

int main() {
    int passed = 0, total = 3;

    printf("Test 1: Barrier before TxE write... ");
    {
        write_count = 0; barrier_count = 0;
        Journal j = {0, 0};
        Transaction txn = {0};
        txn.num_blocks = 2;
        int addrs[] = {100, 101};
        txn.final_addrs = addrs;
        journal_commit_transaction(&j, &txn);
        // Check barrier exists before TxE (position 3 = after 3 writes: begin + 2 blocks)
        bool has_barrier = false;
        for (int i = 0; i < barrier_count; i++) {
            if (barrier_positions[i] == 3) has_barrier = true;
        }
        if (has_barrier) { printf("PASS\\n"); passed++; }
        else printf("FAIL (no barrier before TxE)\\n");
    }

    printf("Test 2: Barrier before checkpoint... ");
    {
        write_count = 0; barrier_count = 0;
        Journal j = {0, 0};
        Transaction txn = {0};
        txn.num_blocks = 2;
        int addrs[] = {100, 101};
        txn.final_addrs = addrs;
        journal_commit_transaction(&j, &txn);
        // Check barrier exists before checkpoint (after 4 writes: begin + 2 blocks + TxE)
        bool has_barrier = false;
        for (int i = 0; i < barrier_count; i++) {
            if (barrier_positions[i] == 4) has_barrier = true;
        }
        if (has_barrier || barrier_count >= 2) { printf("PASS\\n"); passed++; }
        else printf("FAIL (no barrier before checkpoint)\\n");
    }

    printf("Test 3: Correct write sequence... ");
    {
        write_count = 0; barrier_count = 0;
        Journal j = {0, 0};
        Transaction txn = {0};
        txn.num_blocks = 1;
        int addrs[] = {100};
        txn.final_addrs = addrs;
        journal_commit_transaction(&j, &txn);
        if (write_count >= 4) { printf("PASS\\n"); passed++; }
        else printf("FAIL (expected at least 4 writes)\\n");
    }

    printf("\\nScore: %d/%d\\n", passed, total);
    return 0;
}
```

**Answer Derivation:**
The code writes the transaction end block (TxE) immediately after the data blocks without waiting for the data writes to complete. The disk may reorder these writes, causing TxE to be written before all data blocks are on disk. After a crash, the transaction appears complete but has corrupted data.

The fix requires adding a barrier/flush between data writes and the TxE write, and another barrier before checkpointing.

**Scoring:** Total 3 points, Pass threshold 2/3 (67%)
'''

debugging["question_02.txt"] = '''## Task: Block Reuse Race Condition
**Language:** C
**Type:** LINE_IDENTIFICATION + FIX_IMPLEMENTATION
**Difficulty:** Hard
**Topics:** Crash Consistency, Journaling, Block Reuse

**Buggy Code:**

```c
#include <stdio.h>
#include <stdlib.h>
#include <stdbool.h>

typedef struct {
    int data_block;
    int num_blocks;
} Inode;

typedef struct {
    void *journal;
    int *block_bitmap;
} FS;

Inode* lookup(const char *path);
int alloc_block(FS *fs);
void free_block(FS *fs, int block);
Inode* alloc_inode(FS *fs);
void free_inode(FS *fs, Inode *inode);
void journal_write_metadata(void *journal, void *metadata);
void journal_commit(void *journal);
void write_block(int block, void *data);

// Line 1
void delete_and_create_file(FS *fs, char *old_path, char *new_path, void *new_data) {
    // Line 2: Delete old file
    Inode *old_inode = lookup(old_path);  // Line 3
    int freed_block = old_inode->data_block;  // Line 4
    free_block(fs, freed_block);  // Line 5
    free_inode(fs, old_inode);  // Line 6

    // Line 7: Create new file, might reuse the freed block
    Inode *new_inode = alloc_inode(fs);  // Line 8
    new_inode->data_block = alloc_block(fs);  // Line 9: Could return freed_block!

    // Line 10: Journal only contains metadata (not data for new file)
    journal_write_metadata(fs->journal, new_inode);  // Line 11: BUG
    journal_commit(fs->journal);  // Line 12

    // Line 13: Write new file data to the reused block
    write_block(new_inode->data_block, new_data);  // Line 14
}
```

**Part 1 - LINE_IDENTIFICATION:**

If a crash occurs during recovery replay, what problem can arise with block reuse?
A) The new file's data will be corrupted
B) Old directory metadata may overwrite new file data during replay
C) The freed block will be double-allocated
D) The journal will overflow

**Expected Answer:** B

**Part 2 - FIX_IMPLEMENTATION:**

Provide the corrected implementation with revoke records:

```c
__STUDENT_CODE__
```

**Test Harness:**

```c
#include <stdio.h>
#include <string.h>

int revoke_calls = 0;
int revoked_blocks[10];
int data_write_before_commit = 0;
int commit_called = 0;

void journal_add_revoke(void *journal, int block_id) { revoked_blocks[revoke_calls++] = block_id; }
void journal_write_metadata(void *journal, void *m) {}
void journal_commit(void *journal) { commit_called = 1; }
Inode* lookup(const char *p) { static Inode i = {50, 1}; return &i; }
int alloc_block(FS *fs) { return 50; }  // Returns same block
void free_block(FS *fs, int b) {}
Inode* alloc_inode(FS *fs) { static Inode i; return &i; }
void free_inode(FS *fs, Inode *i) {}
void write_block(int b, void *d) { if (!commit_called) data_write_before_commit = 1; }

int main() {
    int passed = 0, total = 3;

    printf("Test 1: Revoke record added... ");
    {
        revoke_calls = 0; commit_called = 0; data_write_before_commit = 0;
        FS fs = {0};
        delete_and_create_file(&fs, "old", "new", (void*)"data");
        if (revoke_calls > 0) { printf("PASS\\n"); passed++; }
        else printf("FAIL (no revoke record)\\n");
    }

    printf("Test 2: Freed block revoked... ");
    {
        revoke_calls = 0;
        FS fs = {0};
        delete_and_create_file(&fs, "old", "new", (void*)"data");
        bool found = false;
        for (int i = 0; i < revoke_calls; i++) if (revoked_blocks[i] == 50) found = true;
        if (found) { printf("PASS\\n"); passed++; }
        else printf("FAIL (block 50 not revoked)\\n");
    }

    printf("Test 3: Data written before commit... ");
    {
        revoke_calls = 0; commit_called = 0; data_write_before_commit = 0;
        FS fs = {0};
        delete_and_create_file(&fs, "old", "new", (void*)"data");
        if (data_write_before_commit) { printf("PASS\\n"); passed++; }
        else printf("FAIL (data not written before commit)\\n");
    }

    printf("\\nScore: %d/%d\\n", passed, total);
    return 0;
}
```

**Answer Derivation:**
In metadata journaling, the journal may contain the old directory's metadata. During recovery, replaying old metadata would overwrite the new file's data. The solution is to use revoke records when deleting blocks.

**Scoring:** Total 3 points, Pass threshold 2/3 (67%)
'''

debugging["question_03.txt"] = '''## Task: FSCK Inode Link Count Mismatch
**Language:** C
**Type:** LINE_IDENTIFICATION + FIX_IMPLEMENTATION
**Difficulty:** Medium
**Topics:** FSCK, File System Consistency

**Scenario:**
After a crash, fsck reports the following inconsistency:

```
Inode 42: link count is 3, should be 2
  Referenced by: /home/user/file1 (1 link)
                 /home/user/file2 -> inode 42 (hard link)
```

**Part 1 - LINE_IDENTIFICATION:**

Q1: What does this inconsistency indicate and what is the correct fix?
A) Inode 42 was partially updated; decrease link count to 2
B) A directory entry was lost; search for orphaned reference
C) The inode was corrupted; clear the inode
D) A hard link was created but not journaled

**Expected Answer:** A

Q2: What action should fsck take?
A) Delete the file
B) Update the link count in the inode to match actual references
C) Create a new hard link in lost+found
D) Mark the inode as read-only

**Expected Answer:** B

**Part 2 - FIX_IMPLEMENTATION:**

Implement the fsck link count fixer:

```c
__STUDENT_CODE__
```

**Provided Code Structure:**

```c
#include <stdio.h>
#include <stdbool.h>

#define MAX_INODES 256

typedef struct {
    int inode_id;
    int stored_link_count;
    int actual_refs;
    bool valid;
} InodeInfo;

typedef struct {
    InodeInfo inodes[MAX_INODES];
    int inode_count;
    int fixes_made;
} LinkCountChecker;

void link_checker_init(LinkCountChecker *lc);
void link_checker_set_stored_count(LinkCountChecker *lc, int inode_id, int count);
void link_checker_add_reference(LinkCountChecker *lc, int inode_id);
bool link_checker_check(LinkCountChecker *lc, int inode_id);
int link_checker_fix(LinkCountChecker *lc, int inode_id);
int link_checker_fix_all(LinkCountChecker *lc);
```

**Test Harness:**

```c
int main() {
    int passed = 0, total = 4;

    printf("Test 1: Detect mismatch (stored > actual)... ");
    {
        LinkCountChecker lc;
        link_checker_init(&lc);
        link_checker_set_stored_count(&lc, 42, 3);
        link_checker_add_reference(&lc, 42);
        link_checker_add_reference(&lc, 42);
        if (!link_checker_check(&lc, 42)) { printf("PASS\\n"); passed++; }
        else printf("FAIL\\n");
    }

    printf("Test 2: Fix updates link count... ");
    {
        LinkCountChecker lc;
        link_checker_init(&lc);
        link_checker_set_stored_count(&lc, 42, 3);
        link_checker_add_reference(&lc, 42);
        link_checker_add_reference(&lc, 42);
        int fixed = link_checker_fix(&lc, 42);
        if (fixed == 1 && link_checker_check(&lc, 42)) { printf("PASS\\n"); passed++; }
        else printf("FAIL\\n");
    }

    printf("Test 3: Consistent state passes... ");
    {
        LinkCountChecker lc;
        link_checker_init(&lc);
        link_checker_set_stored_count(&lc, 10, 2);
        link_checker_add_reference(&lc, 10);
        link_checker_add_reference(&lc, 10);
        if (link_checker_check(&lc, 10)) { printf("PASS\\n"); passed++; }
        else printf("FAIL\\n");
    }

    printf("Test 4: Fix all... ");
    {
        LinkCountChecker lc;
        link_checker_init(&lc);
        link_checker_set_stored_count(&lc, 1, 5);
        link_checker_add_reference(&lc, 1);
        link_checker_set_stored_count(&lc, 2, 3);
        link_checker_add_reference(&lc, 2);
        link_checker_add_reference(&lc, 2);
        link_checker_add_reference(&lc, 2);
        int total_fixed = link_checker_fix_all(&lc);
        if (total_fixed == 1) { printf("PASS\\n"); passed++; }
        else printf("FAIL (expected 1 fix, got %d)\\n", total_fixed);
    }

    printf("\\nScore: %d/%d\\n", passed, total);
    return 0;
}
```

**Answer Derivation:**
The inode's link count (3) is higher than actual references (2). FSCK trusts the directory tree scan and updates the inode's link count to 2.

**Scoring:** Total 4 points, Pass threshold 3/4 (75%)
'''

debugging["question_04.txt"] = '''## Task: Circular Log Wraparound Bug
**Language:** C
**Type:** LINE_IDENTIFICATION + FIX_IMPLEMENTATION
**Difficulty:** Hard
**Topics:** Journaling, Circular Log

**Buggy Code:**

```c
#include <stdio.h>
#include <stdlib.h>

#define BLOCK_SIZE 4096

typedef struct {
    int log_start;
    int log_size;
    int head;
    int tail;  // Missing in original!
} Journal;

void write_block(int addr, void *data);
void wait_for_checkpoint(Journal *j);

int journal_write(Journal *j, void *data, size_t size) {
    size_t blocks_needed = (size + BLOCK_SIZE - 1) / BLOCK_SIZE;

    // Line 1: Check if enough space (BUG: doesn't consider wraparound correctly)
    if (j->head + blocks_needed > j->log_size) {  // Line 2
        // Line 3: Wait for checkpoint to free space
        wait_for_checkpoint(j);  // Line 4
        j->head = 0;  // Line 5: Wrap around - BUG!
    }

    // Line 6: Write to log
    for (size_t i = 0; i < blocks_needed; i++) {  // Line 7
        write_block(j->log_start + j->head, (char*)data + i * BLOCK_SIZE);  // Line 8
        j->head++;  // Line 9
    }
    return 0;  // Line 10
}
```

**Part 1 - LINE_IDENTIFICATION:**

What is the bug in this circular log implementation?
A) The head pointer is not updated atomically
B) Wraparound may overwrite uncommitted transactions still in the log
C) Block size calculation is incorrect
D) Missing sync after writes

**Expected Answer:** B

**Part 2 - FIX_IMPLEMENTATION:**

Implement the corrected circular log with proper head/tail tracking:

```c
__STUDENT_CODE__
```

**Provided Code Structure:**

```c
#include <stdio.h>
#include <stdlib.h>
#include <stdbool.h>

#define BLOCK_SIZE 4096
#define LOG_SIZE 64

typedef struct {
    int log_start;
    int log_size;
    int head;
    int tail;
} Journal;

void journal_init(Journal *j, int log_start, int log_size);
int journal_space_available(Journal *j);
bool journal_can_write(Journal *j, int blocks_needed);
int journal_write(Journal *j, void *data, size_t size);
void journal_checkpoint(Journal *j, int new_tail);
```

**Test Harness:**

```c
#include <stdio.h>

int writes[100];
int write_count = 0;

void write_block(int addr, void *data) { writes[write_count++] = addr; }

int main() {
    int passed = 0, total = 4;

    printf("Test 1: Space available calculation... ");
    {
        Journal j;
        journal_init(&j, 0, 10);
        if (journal_space_available(&j) == 10) { printf("PASS\\n"); passed++; }
        else printf("FAIL\\n");
    }

    printf("Test 2: Tracks used space... ");
    {
        Journal j;
        journal_init(&j, 0, 10);
        uint8_t data[BLOCK_SIZE];
        journal_write(&j, data, BLOCK_SIZE);
        journal_write(&j, data, BLOCK_SIZE);
        if (journal_space_available(&j) == 8) { printf("PASS\\n"); passed++; }
        else printf("FAIL (expected 8, got %d)\\n", journal_space_available(&j));
    }

    printf("Test 3: Cannot write when full... ");
    {
        Journal j;
        journal_init(&j, 0, 2);
        uint8_t data[BLOCK_SIZE];
        journal_write(&j, data, BLOCK_SIZE);
        journal_write(&j, data, BLOCK_SIZE);
        if (!journal_can_write(&j, 1)) { printf("PASS\\n"); passed++; }
        else printf("FAIL\\n");
    }

    printf("Test 4: Checkpoint frees space... ");
    {
        Journal j;
        journal_init(&j, 0, 4);
        uint8_t data[BLOCK_SIZE];
        journal_write(&j, data, BLOCK_SIZE);
        journal_write(&j, data, BLOCK_SIZE);
        journal_checkpoint(&j, 2);  // Free first 2 blocks
        if (journal_can_write(&j, 2)) { printf("PASS\\n"); passed++; }
        else printf("FAIL\\n");
    }

    printf("\\nScore: %d/%d\\n", passed, total);
    return 0;
}
```

**Answer Derivation:**
The code resets head to 0 without checking if there are uncommitted transactions between positions 0 and tail. The fix requires tracking both head and tail pointers.

**Scoring:** Total 4 points, Pass threshold 3/4 (75%)
'''

debugging["question_05.txt"] = '''## Task: Data Block Written After Metadata
**Language:** C
**Type:** LINE_IDENTIFICATION + FIX_IMPLEMENTATION
**Difficulty:** Hard
**Topics:** Ordered Journaling, Crash Consistency

**Buggy Code:**

```c
#include <stdio.h>
#include <stdlib.h>

#define BLOCK_SIZE 4096

typedef struct {
    int size;
    int blocks[10];
    int num_blocks;
} Inode;

typedef struct {
    void *journal;
    void *block_bitmap;
} FS;

int alloc_block(FS *fs);
void journal_write_metadata(void *journal, void *metadata);
void journal_commit(void *journal);
void checkpoint_metadata(FS *fs);
void write_block(int block, void *data);

// Line 1: Ordered (metadata) journaling mode
int append_to_file(FS *fs, Inode *inode, void *data) {  // Line 2
    int new_block = alloc_block(fs);  // Line 3
    inode->size += BLOCK_SIZE;  // Line 4
    inode->blocks[inode->num_blocks++] = new_block;  // Line 5

    // Line 6: Journal and checkpoint metadata first
    journal_write_metadata(fs->journal, inode);  // Line 7
    journal_write_metadata(fs->journal, fs->block_bitmap);  // Line 8
    journal_commit(fs->journal);  // Line 9
    checkpoint_metadata(fs);  // Line 10

    // Line 11: Write data block AFTER metadata is committed
    write_block(new_block, data);  // Line 12: BUG - Wrong order!

    return 0;  // Line 13
}
```

**Part 1 - LINE_IDENTIFICATION:**

What crash consistency problem can occur with this code?
A) The journal will become corrupted
B) The block bitmap will be inconsistent
C) The inode may point to garbage/old data after a crash
D) The file size will be incorrect

**Expected Answer:** C

**Part 2 - FIX_IMPLEMENTATION:**

Implement the corrected ordered journaling with proper write ordering:

```c
__STUDENT_CODE__
```

**Test Harness:**

```c
#include <stdio.h>

int data_write_order = 0;
int metadata_commit_order = 0;
int order_counter = 0;

int alloc_block(FS *fs) { return 100; }
void journal_write_metadata(void *j, void *m) {}
void journal_commit(void *j) { metadata_commit_order = ++order_counter; }
void checkpoint_metadata(FS *fs) {}
void write_block(int b, void *d) { data_write_order = ++order_counter; }
void flush_data(void) {}

int main() {
    int passed = 0, total = 3;

    printf("Test 1: Data written before metadata commit... ");
    {
        order_counter = 0; data_write_order = 0; metadata_commit_order = 0;
        FS fs = {0};
        Inode inode = {0};
        append_to_file(&fs, &inode, (void*)"data");
        if (data_write_order < metadata_commit_order) { printf("PASS\\n"); passed++; }
        else printf("FAIL (data=%d, metadata=%d)\\n", data_write_order, metadata_commit_order);
    }

    printf("Test 2: Inode updated... ");
    {
        FS fs = {0};
        Inode inode = {0};
        append_to_file(&fs, &inode, (void*)"data");
        if (inode.num_blocks == 1 && inode.size == BLOCK_SIZE) { printf("PASS\\n"); passed++; }
        else printf("FAIL\\n");
    }

    printf("Test 3: Block allocated... ");
    {
        FS fs = {0};
        Inode inode = {0};
        append_to_file(&fs, &inode, (void*)"data");
        if (inode.blocks[0] == 100) { printf("PASS\\n"); passed++; }
        else printf("FAIL\\n");
    }

    printf("\\nScore: %d/%d\\n", passed, total);
    return 0;
}
```

**Answer Derivation:**
In ordered journaling, data blocks must be written BEFORE the metadata that references them. If metadata is committed first and a crash occurs before data is written, the inode points to garbage.

**Scoring:** Total 3 points, Pass threshold 2/3 (67%)
'''

debugging["question_06.txt"] = '''## Task: Missing Transaction Checksum
**Language:** C
**Type:** LINE_IDENTIFICATION + FIX_IMPLEMENTATION
**Difficulty:** Medium
**Topics:** Journaling, Data Integrity

**Buggy Code:**

```c
#include <stdio.h>
#include <stdlib.h>
#include <stdbool.h>
#include <stdint.h>

typedef struct {
    uint32_t txn_id;
    uint32_t num_blocks;
    // No checksum field!
} TxnBeginBlock;

typedef struct {
    uint32_t txn_id;
    // No checksum field!
} TxnEndBlock;

void *read_block(int addr);

bool is_transaction_valid(void *journal, int txn_start) {
    TxnBeginBlock *begin = (TxnBeginBlock*)read_block(txn_start);
    TxnEndBlock *end = (TxnEndBlock*)read_block(txn_start + begin->num_blocks + 1);

    // Only check if IDs match - BUG: Insufficient validation!
    return begin->txn_id == end->txn_id;
}
```

**Part 1 - LINE_IDENTIFICATION:**

What problem can occur during recovery with this validation approach?
A) Valid transactions may be skipped
B) Partially written transactions may be incorrectly replayed
C) Transaction IDs may overflow
D) The journal may run out of space

**Expected Answer:** B

**Part 2 - FIX_IMPLEMENTATION:**

Implement proper transaction validation with checksums:

```c
__STUDENT_CODE__
```

**Provided Code Structure:**

```c
#include <stdio.h>
#include <stdlib.h>
#include <stdbool.h>
#include <stdint.h>

#define MAX_BLOCKS 64
#define BLOCK_SIZE 256

typedef struct {
    uint32_t txn_id;
    uint32_t num_blocks;
    uint32_t checksum;
} TxnBeginBlock;

typedef struct {
    uint32_t txn_id;
    uint32_t checksum;
} TxnEndBlock;

typedef struct {
    uint8_t blocks[MAX_BLOCKS][BLOCK_SIZE];
    int block_count;
} MockJournal;

void journal_init(MockJournal *j);
uint32_t calculate_checksum(uint8_t *data, size_t len);
bool write_transaction(MockJournal *j, uint32_t txn_id, uint8_t data[][BLOCK_SIZE], int num_blocks);
bool is_transaction_valid(MockJournal *j, int txn_start);
```

**Test Harness:**

```c
int main() {
    int passed = 0, total = 3;

    printf("Test 1: Valid transaction passes... ");
    {
        MockJournal j;
        journal_init(&j);
        uint8_t data[2][BLOCK_SIZE] = {0};
        memset(data[0], 'A', BLOCK_SIZE);
        memset(data[1], 'B', BLOCK_SIZE);
        write_transaction(&j, 1, data, 2);
        if (is_transaction_valid(&j, 0)) { printf("PASS\\n"); passed++; }
        else printf("FAIL\\n");
    }

    printf("Test 2: Corrupted data detected... ");
    {
        MockJournal j;
        journal_init(&j);
        uint8_t data[2][BLOCK_SIZE] = {0};
        write_transaction(&j, 1, data, 2);
        // Corrupt middle block
        j.blocks[1][0] = 0xFF;
        if (!is_transaction_valid(&j, 0)) { printf("PASS\\n"); passed++; }
        else printf("FAIL\\n");
    }

    printf("Test 3: Mismatched IDs detected... ");
    {
        MockJournal j;
        journal_init(&j);
        uint8_t data[1][BLOCK_SIZE] = {0};
        write_transaction(&j, 1, data, 1);
        // Change txn_id in end block
        TxnEndBlock *end = (TxnEndBlock*)&j.blocks[2];
        end->txn_id = 2;
        if (!is_transaction_valid(&j, 0)) { printf("PASS\\n"); passed++; }
        else printf("FAIL\\n");
    }

    printf("\\nScore: %d/%d\\n", passed, total);
    return 0;
}
```

**Answer Derivation:**
Without checksums, a partially written transaction can appear valid if TxnBegin and TxnEnd blocks are written but middle data blocks contain garbage.

**Scoring:** Total 3 points, Pass threshold 2/3 (67%)
'''

# Continue with questions 7-12...
debugging["question_07.txt"] = '''## Task: FSCK Bitmap Inconsistency
**Language:** C
**Type:** LINE_IDENTIFICATION + FIX_IMPLEMENTATION
**Difficulty:** Medium
**Topics:** FSCK, Bitmap Consistency

**Scenario:**
FSCK reports:
```
Block 1024: marked as FREE in bitmap, but referenced by inode 15
Block 2048: marked as ALLOCATED in bitmap, but not referenced by any inode
```

**Part 1 - LINE_IDENTIFICATION:**

For Block 1024, what is the correct action?
A) Free the block and remove reference from inode 15
B) Mark block 1024 as allocated in the bitmap (trust the inode)
C) Delete inode 15
D) Move inode 15 to lost+found

**Expected Answer:** B

For Block 2048, what is the correct action?
A) Mark block 2048 as free in the bitmap
B) Create a new file in lost+found pointing to block 2048
C) Leave it as allocated to prevent data corruption
D) Zero out the block

**Expected Answer:** A

**Part 2 - FIX_IMPLEMENTATION:**

```c
__STUDENT_CODE__
```

**Provided Code Structure:**

```c
#include <stdio.h>
#include <stdbool.h>

#define MAX_BLOCKS 256

typedef struct {
    bool bitmap[MAX_BLOCKS];
    bool referenced[MAX_BLOCKS];
    int ref_inode[MAX_BLOCKS];
} BitmapFixer;

void fixer_init(BitmapFixer *f);
void fixer_set_bitmap(BitmapFixer *f, int block, bool alloc);
void fixer_add_reference(BitmapFixer *f, int block, int inode);
int fixer_find_leaks(BitmapFixer *f, int *leak_blocks, int max);
int fixer_find_orphans(BitmapFixer *f, int *orphan_blocks, int max);
int fixer_fix_all(BitmapFixer *f);
```

**Test Harness:**

```c
int main() {
    int passed = 0, total = 4;

    printf("Test 1: Find space leak... ");
    {
        BitmapFixer f;
        fixer_init(&f);
        fixer_set_bitmap(&f, 1024, false);
        fixer_add_reference(&f, 1024, 15);
        int leaks[10];
        if (fixer_find_leaks(&f, leaks, 10) == 1 && leaks[0] == 1024) { printf("PASS\\n"); passed++; }
        else printf("FAIL\\n");
    }

    printf("Test 2: Find orphan... ");
    {
        BitmapFixer f;
        fixer_init(&f);
        fixer_set_bitmap(&f, 2048, true);
        int orphans[10];
        if (fixer_find_orphans(&f, orphans, 10) == 1 && orphans[0] == 2048) { printf("PASS\\n"); passed++; }
        else printf("FAIL\\n");
    }

    printf("Test 3: Fix leak (set allocated)... ");
    {
        BitmapFixer f;
        fixer_init(&f);
        fixer_set_bitmap(&f, 100, false);
        fixer_add_reference(&f, 100, 5);
        fixer_fix_all(&f);
        if (f.bitmap[100] == true) { printf("PASS\\n"); passed++; }
        else printf("FAIL\\n");
    }

    printf("Test 4: Fix orphan (set free)... ");
    {
        BitmapFixer f;
        fixer_init(&f);
        fixer_set_bitmap(&f, 200, true);
        fixer_fix_all(&f);
        if (f.bitmap[200] == false) { printf("PASS\\n"); passed++; }
        else printf("FAIL\\n");
    }

    printf("\\nScore: %d/%d\\n", passed, total);
    return 0;
}
```

**Scoring:** Total 4 points, Pass threshold 3/4 (75%)
'''

debugging["question_08.txt"] = '''## Task: Recovery Replay Order Bug
**Language:** C
**Type:** LINE_IDENTIFICATION + FIX_IMPLEMENTATION
**Difficulty:** Hard
**Topics:** Journal Recovery

**Buggy Code:**

```c
#include <stdio.h>

#define MAX_TXNS 64

typedef struct {
    int txn_id;
    void *data;
} Transaction;

Transaction* find_committed_transactions(void *journal, Transaction *txns);
void replay_transaction(Transaction *txn);

void recover_journal(void *journal, int *head, int *tail) {
    Transaction txns[MAX_TXNS];
    int num_txns = (int)(size_t)find_committed_transactions(journal, txns);

    // BUG: Replay in reverse order!
    for (int i = num_txns - 1; i >= 0; i--) {
        replay_transaction(&txns[i]);
    }

    *head = *tail = 0;
}
```

**Part 1 - LINE_IDENTIFICATION:**

What is wrong with replaying transactions in reverse order?
A) It will cause the journal to overflow
B) Later transactions may depend on earlier ones; replaying in reverse breaks causality
C) The journal head pointer will be incorrect
D) Checksums will fail validation

**Expected Answer:** B

**Part 2 - FIX_IMPLEMENTATION:**

```c
__STUDENT_CODE__
```

**Provided Code Structure:**

```c
#include <stdio.h>
#include <stdbool.h>

#define MAX_TXNS 32
#define MAX_WRITES 64

typedef struct {
    int block_id;
    int value;
} WriteOp;

typedef struct {
    int txn_id;
    WriteOp writes[MAX_WRITES];
    int write_count;
    bool committed;
} Transaction;

typedef struct {
    Transaction txns[MAX_TXNS];
    int txn_count;
    int blocks[256];
} RecoveryState;

void recovery_init(RecoveryState *rs);
void recovery_add_txn(RecoveryState *rs, int txn_id, bool committed);
void recovery_add_write(RecoveryState *rs, int txn_id, int block_id, int value);
void recovery_replay(RecoveryState *rs);
int recovery_get_block(RecoveryState *rs, int block_id);
```

**Test Harness:**

```c
int main() {
    int passed = 0, total = 3;

    printf("Test 1: Forward replay order... ");
    {
        RecoveryState rs;
        recovery_init(&rs);
        recovery_add_txn(&rs, 1, true);
        recovery_add_write(&rs, 1, 0, 10);
        recovery_add_txn(&rs, 2, true);
        recovery_add_write(&rs, 2, 0, 20);
        recovery_replay(&rs);
        if (recovery_get_block(&rs, 0) == 20) { printf("PASS\\n"); passed++; }
        else printf("FAIL (expected 20, got %d)\\n", recovery_get_block(&rs, 0));
    }

    printf("Test 2: Only committed replayed... ");
    {
        RecoveryState rs;
        recovery_init(&rs);
        recovery_add_txn(&rs, 1, true);
        recovery_add_write(&rs, 1, 0, 10);
        recovery_add_txn(&rs, 2, false);
        recovery_add_write(&rs, 2, 0, 99);
        recovery_replay(&rs);
        if (recovery_get_block(&rs, 0) == 10) { printf("PASS\\n"); passed++; }
        else printf("FAIL\\n");
    }

    printf("Test 3: Multiple blocks... ");
    {
        RecoveryState rs;
        recovery_init(&rs);
        recovery_add_txn(&rs, 1, true);
        recovery_add_write(&rs, 1, 0, 1);
        recovery_add_write(&rs, 1, 1, 2);
        recovery_replay(&rs);
        if (recovery_get_block(&rs, 0) == 1 && recovery_get_block(&rs, 1) == 2) { printf("PASS\\n"); passed++; }
        else printf("FAIL\\n");
    }

    printf("\\nScore: %d/%d\\n", passed, total);
    return 0;
}
```

**Answer Derivation:**
Transactions must be replayed in commit order because later transactions may modify blocks that earlier ones also modified.

**Scoring:** Total 3 points, Pass threshold 2/3 (67%)
'''

debugging["question_09.txt"] = '''## Task: Write Cache Ignore Bug
**Language:** C
**Type:** LINE_IDENTIFICATION + FIX_IMPLEMENTATION
**Difficulty:** Medium
**Topics:** Crash Consistency, Disk Write Caching

**Buggy Code:**

```c
#include <stdio.h>

typedef struct {
    int log;
    int head;
} Journal;

typedef struct {
    void *blocks[64];
    int num_blocks;
    void *commit_block;
} Transaction;

void write_block(int addr, void *data);
void sync(void);  // BUG: sync() may not flush disk write cache

int journal_commit(Journal *j, Transaction *txn) {
    for (int i = 0; i < txn->num_blocks; i++) {
        write_block(j->log + j->head + i, txn->blocks[i]);
    }

    sync();  // BUG: May not flush hardware cache!

    write_block(j->log + j->head + txn->num_blocks, txn->commit_block);
    sync();

    return 0;
}
```

**Part 1 - LINE_IDENTIFICATION:**

Why might sync() be insufficient for crash consistency?
A) sync() only flushes the OS buffer cache, not the disk's internal write cache
B) sync() is asynchronous and returns immediately
C) sync() doesn't update the journal superblock
D) sync() can only flush one file at a time

**Expected Answer:** A

**Part 2 - FIX_IMPLEMENTATION:**

```c
__STUDENT_CODE__
```

**Provided Code Structure:**

```c
#include <stdio.h>
#include <stdbool.h>

typedef struct {
    int log_start;
    int head;
} Journal;

typedef struct {
    void *blocks[64];
    int num_blocks;
    void *commit_block;
} Transaction;

void write_block(int addr, void *data);
void fsync_with_cache_flush(void);  // Proper flush including hardware cache
int journal_commit(Journal *j, Transaction *txn);
```

**Test Harness:**

```c
#include <stdio.h>

int write_count = 0;
int flush_count = 0;
int flush_positions[10];

void write_block(int addr, void *data) { write_count++; }
void fsync_with_cache_flush(void) { flush_positions[flush_count++] = write_count; }

int main() {
    int passed = 0, total = 3;

    printf("Test 1: Flush after data writes... ");
    {
        write_count = 0; flush_count = 0;
        Journal j = {0, 0};
        Transaction txn = {0};
        txn.num_blocks = 2;
        journal_commit(&j, &txn);
        if (flush_count > 0 && flush_positions[0] == 2) { printf("PASS\\n"); passed++; }
        else printf("FAIL\\n");
    }

    printf("Test 2: Flush after commit block... ");
    {
        write_count = 0; flush_count = 0;
        Journal j = {0, 0};
        Transaction txn = {0};
        txn.num_blocks = 2;
        journal_commit(&j, &txn);
        if (flush_count >= 2) { printf("PASS\\n"); passed++; }
        else printf("FAIL (expected 2+ flushes, got %d)\\n", flush_count);
    }

    printf("Test 3: Correct write count... ");
    {
        write_count = 0; flush_count = 0;
        Journal j = {0, 0};
        Transaction txn = {0};
        txn.num_blocks = 3;
        journal_commit(&j, &txn);
        if (write_count == 4) { printf("PASS\\n"); passed++; }
        else printf("FAIL (expected 4 writes, got %d)\\n", write_count);
    }

    printf("\\nScore: %d/%d\\n", passed, total);
    return 0;
}
```

**Answer Derivation:**
sync() only flushes OS buffers, not disk's internal write cache. Use fsync() with cache flush commands.

**Scoring:** Total 3 points, Pass threshold 2/3 (67%)
'''

debugging["question_10.txt"] = '''## Task: FSCK Directory Entry Corruption
**Language:** C
**Type:** LINE_IDENTIFICATION + FIX_IMPLEMENTATION
**Difficulty:** Medium
**Topics:** FSCK, Directory Integrity

**Scenario:**
FSCK reports:
```
Directory /home/user (inode 100):
  Entry "." points to inode 100 (correct)
  Entry ".." points to inode 50 (expected: inode 2, parent of /home)
  Entry "file.txt" points to inode 999 (inode 999 is FREE)
```

**Part 1 - LINE_IDENTIFICATION:**

Q1: What should FSCK do about the incorrect ".." entry?
A) Delete the /home/user directory
B) Update ".." to point to the correct parent inode
C) Leave it unchanged as ".." is rarely used
D) Move the directory to lost+found

**Expected Answer:** B

Q2: What should FSCK do about the entry pointing to free inode 999?
A) Allocate inode 999 and create an empty file
B) Remove the directory entry "file.txt"
C) Mark inode 999 as allocated
D) Ignore the entry

**Expected Answer:** B

**Part 2 - FIX_IMPLEMENTATION:**

```c
__STUDENT_CODE__
```

**Provided Code Structure:**

```c
#include <stdio.h>
#include <stdbool.h>
#include <string.h>

#define MAX_ENTRIES 64
#define NAME_LEN 32

typedef struct {
    char name[NAME_LEN];
    int inode;
    bool valid;
} DirEntry;

typedef struct {
    int inode_id;
    int parent_inode;
    DirEntry entries[MAX_ENTRIES];
    int entry_count;
    bool inode_allocated[1024];
} DirectoryChecker;

void dir_checker_init(DirectoryChecker *dc, int inode_id, int parent);
void dir_checker_add_entry(DirectoryChecker *dc, const char *name, int inode);
void dir_checker_set_inode_state(DirectoryChecker *dc, int inode, bool allocated);
int dir_checker_check(DirectoryChecker *dc);
int dir_checker_fix(DirectoryChecker *dc);
```

**Test Harness:**

```c
int main() {
    int passed = 0, total = 4;

    printf("Test 1: Detect wrong parent... ");
    {
        DirectoryChecker dc;
        dir_checker_init(&dc, 100, 2);
        dir_checker_add_entry(&dc, "..", 50);
        if (dir_checker_check(&dc) > 0) { printf("PASS\\n"); passed++; }
        else printf("FAIL\\n");
    }

    printf("Test 2: Detect entry to free inode... ");
    {
        DirectoryChecker dc;
        dir_checker_init(&dc, 100, 2);
        dir_checker_add_entry(&dc, "..", 2);
        dir_checker_add_entry(&dc, "file.txt", 999);
        dir_checker_set_inode_state(&dc, 999, false);
        if (dir_checker_check(&dc) > 0) { printf("PASS\\n"); passed++; }
        else printf("FAIL\\n");
    }

    printf("Test 3: Fix parent pointer... ");
    {
        DirectoryChecker dc;
        dir_checker_init(&dc, 100, 2);
        dir_checker_add_entry(&dc, "..", 50);
        dir_checker_fix(&dc);
        bool found_correct = false;
        for (int i = 0; i < dc.entry_count; i++) {
            if (strcmp(dc.entries[i].name, "..") == 0 && dc.entries[i].inode == 2)
                found_correct = true;
        }
        if (found_correct) { printf("PASS\\n"); passed++; }
        else printf("FAIL\\n");
    }

    printf("Test 4: Remove invalid entry... ");
    {
        DirectoryChecker dc;
        dir_checker_init(&dc, 100, 2);
        dir_checker_add_entry(&dc, "bad.txt", 888);
        dir_checker_set_inode_state(&dc, 888, false);
        dir_checker_fix(&dc);
        bool found = false;
        for (int i = 0; i < dc.entry_count; i++) {
            if (strcmp(dc.entries[i].name, "bad.txt") == 0 && dc.entries[i].valid)
                found = true;
        }
        if (!found) { printf("PASS\\n"); passed++; }
        else printf("FAIL\\n");
    }

    printf("\\nScore: %d/%d\\n", passed, total);
    return 0;
}
```

**Scoring:** Total 4 points, Pass threshold 3/4 (75%)
'''

debugging["question_11.txt"] = '''## Task: Transaction Batching Memory Leak
**Language:** C
**Type:** LINE_IDENTIFICATION + FIX_IMPLEMENTATION
**Difficulty:** Medium
**Topics:** Journaling, Transaction Batching

**Buggy Code:**

```c
#include <stdio.h>
#include <stdlib.h>
#include <stdbool.h>

#define MAX_BLOCKS 64

typedef struct {
    void *data;
    int block_id;
} Block;

typedef struct {
    Block *dirty_blocks[MAX_BLOCKS];
    int num_dirty;
    bool committed;
} GlobalTransaction;

GlobalTransaction *current_txn;

void journal_write_all(Block **blocks, int count);
void journal_commit(void);

void mark_dirty(Block *block) {
    // BUG 1: No check if block is already in the list
    current_txn->dirty_blocks[current_txn->num_dirty++] = block;
}

void commit_transaction(void) {
    journal_write_all(current_txn->dirty_blocks, current_txn->num_dirty);
    journal_commit();

    // BUG 2: Old transaction not freed!
    current_txn = malloc(sizeof(GlobalTransaction));
    current_txn->num_dirty = 0;
}
```

**Part 1 - LINE_IDENTIFICATION:**

What are the TWO bugs in this transaction batching code?
A) Duplicate blocks in dirty list and memory leak
B) Missing mutex lock and buffer overflow
C) Incorrect commit order and null pointer
D) Race condition and integer overflow

**Expected Answer:** A

**Part 2 - FIX_IMPLEMENTATION:**

```c
__STUDENT_CODE__
```

**Provided Code Structure:**

```c
#include <stdio.h>
#include <stdlib.h>
#include <stdbool.h>

#define MAX_BLOCKS 64

typedef struct {
    void *data;
    int block_id;
} Block;

typedef struct {
    Block *dirty_blocks[MAX_BLOCKS];
    int num_dirty;
    bool committed;
} GlobalTransaction;

void txn_init(GlobalTransaction *txn);
bool txn_mark_dirty(GlobalTransaction *txn, Block *block);
bool txn_is_block_dirty(GlobalTransaction *txn, int block_id);
void txn_commit(GlobalTransaction *txn);
void txn_reset(GlobalTransaction *txn);
```

**Test Harness:**

```c
int main() {
    int passed = 0, total = 4;

    printf("Test 1: Mark block dirty... ");
    {
        GlobalTransaction txn;
        txn_init(&txn);
        Block b = {NULL, 10};
        txn_mark_dirty(&txn, &b);
        if (txn.num_dirty == 1) { printf("PASS\\n"); passed++; }
        else printf("FAIL\\n");
    }

    printf("Test 2: No duplicates... ");
    {
        GlobalTransaction txn;
        txn_init(&txn);
        Block b = {NULL, 10};
        txn_mark_dirty(&txn, &b);
        txn_mark_dirty(&txn, &b);
        if (txn.num_dirty == 1) { printf("PASS\\n"); passed++; }
        else printf("FAIL (expected 1, got %d)\\n", txn.num_dirty);
    }

    printf("Test 3: Check if dirty... ");
    {
        GlobalTransaction txn;
        txn_init(&txn);
        Block b = {NULL, 20};
        txn_mark_dirty(&txn, &b);
        if (txn_is_block_dirty(&txn, 20)) { printf("PASS\\n"); passed++; }
        else printf("FAIL\\n");
    }

    printf("Test 4: Reset clears list... ");
    {
        GlobalTransaction txn;
        txn_init(&txn);
        Block b = {NULL, 30};
        txn_mark_dirty(&txn, &b);
        txn_reset(&txn);
        if (txn.num_dirty == 0) { printf("PASS\\n"); passed++; }
        else printf("FAIL\\n");
    }

    printf("\\nScore: %d/%d\\n", passed, total);
    return 0;
}
```

**Answer Derivation:**
Two bugs: (1) Same block can be added multiple times, wasting space; (2) Old transaction not freed = memory leak.

**Scoring:** Total 4 points, Pass threshold 3/4 (75%)
'''

debugging["question_12.txt"] = '''## Task: Incomplete Checkpoint Detection
**Language:** C
**Type:** LINE_IDENTIFICATION + FIX_IMPLEMENTATION
**Difficulty:** Hard
**Topics:** Journaling, Checkpoint

**Buggy Code:**

```c
#include <stdio.h>
#include <stdbool.h>

typedef struct {
    int superblock_addr;
    int oldest_txn;
    void *superblock;
} Journal;

typedef struct {
    void *blocks[64];
    int final_addrs[64];
    int num_blocks;
    bool checkpointed;
} Transaction;

void write_block(int addr, void *data);
void flush(void);

void checkpoint_transaction(Journal *j, Transaction *txn) {
    // Write blocks to final locations
    for (int i = 0; i < txn->num_blocks; i++) {
        write_block(txn->final_addrs[i], txn->blocks[i]);
    }

    txn->checkpointed = true;

    // BUG: No flush before updating journal superblock!
    j->oldest_txn++;
    write_block(j->superblock_addr, j->superblock);
}
```

**Part 1 - LINE_IDENTIFICATION:**

What can happen if a crash occurs during this checkpoint operation?
A) The transaction data will be corrupted
B) The transaction may be freed before checkpoint completes, causing data loss on re-recovery
C) The journal will become full
D) Duplicate data will exist on disk

**Expected Answer:** B

**Part 2 - FIX_IMPLEMENTATION:**

```c
__STUDENT_CODE__
```

**Provided Code Structure:**

```c
#include <stdio.h>
#include <stdbool.h>

typedef struct {
    int superblock_addr;
    int oldest_txn;
} Journal;

typedef struct {
    int blocks[64];
    int final_addrs[64];
    int num_blocks;
    bool checkpointed;
} Transaction;

void checkpoint_init(void);
void write_block(int addr, int data);
void flush_cache(void);
bool checkpoint_transaction(Journal *j, Transaction *txn);
```

**Test Harness:**

```c
#include <stdio.h>

int write_count = 0;
int flush_count = 0;
int sb_write_position = -1;
int last_flush_position = -1;

void write_block(int addr, int data) {
    if (addr == 0) sb_write_position = write_count;
    write_count++;
}
void flush_cache(void) { last_flush_position = write_count; flush_count++; }

int main() {
    int passed = 0, total = 3;

    printf("Test 1: Flush before superblock update... ");
    {
        write_count = 0; flush_count = 0; sb_write_position = -1; last_flush_position = -1;
        Journal j = {0, 0};
        Transaction txn = {0};
        txn.num_blocks = 2;
        txn.final_addrs[0] = 100;
        txn.final_addrs[1] = 101;
        checkpoint_transaction(&j, &txn);
        if (last_flush_position != -1 && last_flush_position < sb_write_position) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL (flush=%d, sb=%d)\\n", last_flush_position, sb_write_position);
    }

    printf("Test 2: All blocks written... ");
    {
        write_count = 0; flush_count = 0;
        Journal j = {0, 0};
        Transaction txn = {0};
        txn.num_blocks = 3;
        checkpoint_transaction(&j, &txn);
        if (write_count >= 4) { printf("PASS\\n"); passed++; }
        else printf("FAIL (expected 4+, got %d)\\n", write_count);
    }

    printf("Test 3: Transaction marked checkpointed... ");
    {
        Journal j = {0, 0};
        Transaction txn = {0};
        txn.num_blocks = 1;
        checkpoint_transaction(&j, &txn);
        if (txn.checkpointed) { printf("PASS\\n"); passed++; }
        else printf("FAIL\\n");
    }

    printf("\\nScore: %d/%d\\n", passed, total);
    return 0;
}
```

**Answer Derivation:**
The journal superblock is updated before ensuring all checkpoint writes are durable. A crash could leave blocks not written but the transaction marked as checkpointed, causing data loss.

**Scoring:** Total 3 points, Pass threshold 2/3 (67%)
'''

# Write all debugging files
for name, content in debugging.items():
    path = os.path.join(BASE, "debugging", name)
    with open(path, 'w') as f:
        f.write(content)
    print(f"Written: debugging/{name}")

print("\nAll debugging questions fixed!")
