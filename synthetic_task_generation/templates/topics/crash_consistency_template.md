# Crash Consistency Topic Template

## Overview
This template defines the structure for crash consistency questions covering Linux kernel jbd2 journaling, transaction management, and write ordering for filesystem integrity.

---

## Question Structure

### Section 1: Header
```markdown
# [Question Type] Question N: [Descriptive Title] (Linux Kernel Module)

**Language:** C (Linux Kernel Module)
**Type:** [UNIT_TEST | LINE_IDENTIFICATION + FIX_IMPLEMENTATION]
**Difficulty:** [Easy | Medium | Hard]
**Topics:** Crash Consistency, [Journaling | Write Ordering | Transaction Management], Kernel Development
```

### Section 2: Background
Explain the crash consistency concept and its Linux kernel context:
```markdown
## Background
[2-4 sentences explaining the concept, why it matters for crash consistency,
and how it relates to real Linux kernel code]

This implementation follows Linux kernel coding conventions similar to
[specific subsystem, e.g., "the jbd2 journaling layer"].

## Linux Source Files Reference
- fs/jbd2/transaction.c - [description]
- fs/jbd2/commit.c - [description]
- include/linux/jbd2.h - [description]
```

### Section 3: Task Description
For **basic_implementation**:
```markdown
## Task
Implement [specific functionality] using Linux kernel conventions.

## Required Implementation
```c
#include <linux/types.h>
#include <linux/slab.h>

struct transaction_handle {
    u32 t_tid;              /* Transaction ID */
    struct journal *j;       /* Parent journal */
    int t_nblocks;          /* Reserved blocks */
    struct list_head t_buffers;
};

/* Function signatures with kernel-doc comments */
int journal_start(struct journal *j, int nblocks);
int journal_stop(struct transaction_handle *handle);
int journal_commit(struct journal *j);
```

For **debugging**:
```markdown
## Context
[1-2 sentences describing the symptom/problem]

## Buggy Code
```c
  1  #include <linux/types.h>
  2  ...
 15      write_block(data_block, data);
 16      write_block(commit_block, commit);  /* BUG: Missing flush! */
 17  ...
```

1. Identify the line(s) containing the bug
2. Provide the corrected implementation
```

### Section 4: Test Harness
```markdown
## Test Harness

```c
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdbool.h>

/* Kernel API compatibility macros for userspace testing */
typedef unsigned char u8;
typedef unsigned short u16;
typedef unsigned int u32;
typedef unsigned long long u64;
typedef signed char s8;
typedef signed short s16;
typedef signed int s32;
typedef signed long long s64;

#define GFP_KERNEL 0
#define kmalloc(size, flags) malloc(size)
#define kzalloc(size, flags) calloc(1, size)
#define kfree(ptr) free(ptr)
#define pr_info(...) printf(__VA_ARGS__)

/* Crash simulation helpers */
static int crash_point = -1;
static int write_count = 0;

void simulate_crash_after(int n) { crash_point = n; }

void write_block(u64 block, void *data) {
    if (crash_point >= 0 && ++write_count > crash_point) {
        /* Simulate crash - write not completed */
        return;
    }
    /* Normal write */
}

void flush_disk(void) {
    /* Barrier - all prior writes become durable */
}

/* Student implementation inserted here */
__STUDENT_CODE__

int main(void) {
    int passed = 0;

    /* Test 1: Committed transaction persists after crash */
    /* Test 2: Uncommitted transaction rolls back */
    /* Test 3: Write ordering is correct */

    printf("Score: %d/3\n", passed);
    return 0;
}
```

---

## Evaluation Process

### Step 1: Code Substitution
Replace `__STUDENT_CODE__` placeholder with student submission.

### Step 2: Compilation
```bash
gcc -std=c11 -Wall -Werror -o test harness.c
```

### Step 3: Execution
```bash
./test
```

### Step 4: Scoring
```python
def evaluate(submission_code: str) -> dict:
    # Insert student code into harness
    full_code = test_harness.replace("__STUDENT_CODE__", submission_code)

    # Compile
    compile_result = subprocess.run(
        ["gcc", "-std=c11", "-Wall", "-o", "test", "-x", "c", "-"],
        input=full_code, capture_output=True, text=True
    )

    if compile_result.returncode != 0:
        return {"score": 0, "error": "Compilation failed"}

    # Run tests
    run_result = subprocess.run(["./test"], capture_output=True, text=True, timeout=30)

    # Parse output for "Score: X/Y"
    match = re.search(r"Score: (\d+)/(\d+)", run_result.stdout)
    if match:
        passed, total = int(match.group(1)), int(match.group(2))
        return {"score": passed / total, "passed": passed, "total": total}

    return {"score": 0, "error": "Could not parse output"}
```

---

## Key Crash Consistency Concepts to Test

1. **Write Ordering**: Commit records must only be written after all data
2. **Flush Barriers**: `flush_disk()` ensures durability before proceeding
3. **Transaction Atomicity**: All-or-nothing semantics
4. **Recovery**: Replay committed transactions, discard uncommitted
5. **Checksum Verification**: Detect incomplete writes

---

## Example Question

```markdown
# Basic Implementation Question 1: JBD2 Transaction Handle

## Background
The Linux kernel's jbd2 subsystem provides crash consistency for ext4. The core
abstraction is the transaction handle (handle_t), which tracks atomic operations.
When a filesystem starts a metadata update, it calls jbd2_journal_start() to get
a handle, then uses jbd2_journal_get_write_access() to mark buffers for journaling.

## Linux Source Files Reference
- fs/jbd2/transaction.c - Transaction and handle management
- include/linux/jbd2.h - Data structure definitions

## Task
Implement a simplified transaction handle manager.

## Required Implementation
[... function signatures ...]

## Test Harness
[... test code ...]

## Scoring
Total 5 points, Pass threshold 3/5 (60%)
```
