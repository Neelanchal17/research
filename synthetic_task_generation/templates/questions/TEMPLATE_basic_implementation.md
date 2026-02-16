# Basic Implementation Question Template

## Overview
Basic implementation questions require students to implement Linux kernel-compatible C functions from scratch. Students receive function signatures, data structures, and a test harness that validates their implementation.

---

## Question Structure

### Section 1: Title and Metadata
```markdown
# [Descriptive Title]

## Background
[2-4 sentences explaining the concept, its importance in storage systems,
and how it relates to real Linux kernel code. Mention specific subsystem.]

This task focuses on implementing [specific functionality] similar to
patterns found in [kernel file path].

**Language:** C (Linux Kernel Style)
**Difficulty:** [Easy | Medium | Hard]
**Topics:** [Topic1], [Topic2], [Topic3]

[One sentence describing what to implement]

## Linux Source Files to Reference
- [path/to/file1.c] - [brief description]
- [path/to/file2.h] - [brief description]
```

### Section 2: Provided Code Structure
This section provides the kernel compatibility layer and data structures:

```markdown
## Provided Code Structure

```c
/* Kernel compatibility layer for userspace testing */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdbool.h>
#include <stdint.h>

/* Linux kernel type definitions */
typedef uint8_t  u8;
typedef uint16_t u16;
typedef uint32_t u32;
typedef uint64_t u64;
typedef int32_t  s32;
typedef int64_t  s64;

/* Kernel memory allocation simulation */
#define GFP_KERNEL 0
static inline void *kmalloc(size_t size, int flags) { return malloc(size); }
static inline void *kzalloc(size_t size, int flags) { return calloc(1, size); }
static inline void kfree(void *ptr) { free(ptr); }

/* [Additional kernel primitives as needed: list_head, spinlock_t, etc.] */

/* Data structures */
struct example_struct {
    u32 field1;
    u64 field2;
    /* ... */
};

/* Function prototypes - what student must implement */
void function1(struct example_struct *s);
int function2(struct example_struct *s, u32 param);
/* ... */
```
```

### Section 3: Task Description
```markdown
## Your Task

Implement the following functions following [subsystem] patterns:
- `function1`: [Brief description of what it should do]
- `function2`: [Brief description of what it should do]
- `function3`: [Brief description of what it should do]
```

### Section 4: Test Harness
```markdown
## Test Harness

```c
int main(void) {
    int passed = 0, total = N;

    printf("Test 1: [Description]... ");
    {
        /* Setup */
        /* Call student function */
        /* Verify result */
        if (condition) {
            printf("PASS\n"); passed++;
        } else printf("FAIL\n");
    }

    /* Additional tests... */

    printf("\nScore: %d/%d\n", passed, total);
    return 0;
}
```
```

### Section 5: Scoring
```markdown
## Scoring

Total N points, Pass threshold M/N (X%)
```

---

## Evaluation Process

### Step 1: Code Substitution
The evaluation system replaces `__STUDENT_CODE__` in the test harness with the student's submission:

```python
full_code = provided_code + "\n" + student_code + "\n" + test_harness_main
```

### Step 2: Compilation
```bash
gcc -std=c11 -Wall -Werror -o test combined.c -lm
```
- Must compile without errors
- Warnings treated as errors (-Werror)

### Step 3: Execution
```bash
timeout 30s ./test
```
- 30-second timeout prevents infinite loops
- Captures stdout for score parsing

### Step 4: Score Extraction
```python
import re
import subprocess

def evaluate(student_code: str, harness: str) -> dict:
    # Combine code
    full_code = harness.replace("__STUDENT_CODE__", student_code)

    # Write to temp file and compile
    with open("/tmp/test.c", "w") as f:
        f.write(full_code)

    compile_result = subprocess.run(
        ["gcc", "-std=c11", "-Wall", "-Werror", "-o", "/tmp/test", "/tmp/test.c"],
        capture_output=True, text=True
    )

    if compile_result.returncode != 0:
        return {"score": 0.0, "error": "Compilation failed",
                "details": compile_result.stderr}

    # Run with timeout
    try:
        run_result = subprocess.run(
            ["/tmp/test"], capture_output=True, text=True, timeout=30
        )
    except subprocess.TimeoutExpired:
        return {"score": 0.0, "error": "Timeout"}

    # Parse "Score: X/Y" from output
    match = re.search(r"Score:\s*(\d+)/(\d+)", run_result.stdout)
    if match:
        passed, total = int(match.group(1)), int(match.group(2))
        return {
            "score": passed / total,
            "passed": passed,
            "total": total,
            "output": run_result.stdout
        }

    return {"score": 0.0, "error": "Could not parse output"}
```
