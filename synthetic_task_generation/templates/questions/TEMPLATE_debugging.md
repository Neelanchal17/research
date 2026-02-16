# Debugging Question Template

## Overview
Debugging questions present buggy Linux kernel-style C code. Students must identify the buggy line(s) and provide a corrected implementation. The fix is validated by compiling and running against a test harness.

---

## Question Structure

### Section 1: Title and Metadata
```markdown
# Task: [Descriptive Bug Title] (Linux Kernel Module)

**Language:** C (Linux Kernel Module)
**Type:** LINE_IDENTIFICATION + FIX_IMPLEMENTATION
**Difficulty:** [Easy | Medium | Hard]
**Topics:** [Topic1], [Topic2], [Bug Category], Kernel Development

## Background
[2-4 sentences explaining the concept and why the bug matters.
Explain what correct behavior should be.]

This implementation follows Linux kernel coding conventions similar to
[specific subsystem].

## Linux Source Files Reference
- [path/to/file1.c] - [description]
- [path/to/file2.c] - [description]
```

### Section 2: Context
```markdown
## Context
[1-2 sentences describing the symptom or failure mode.
Example: "The system crashes when processing paths with '..' components."]
```

### Section 3: Buggy Code
Present code with line numbers. Mark the bug location with a comment:

```markdown
## Buggy Code

```c
  1  #include <linux/types.h>
  2  #include <linux/slab.h>
  3
  4  struct example {
  5      u32 count;
  6      u32 *data;
  7  };
  8
  9  void process(struct example *ex, int idx) {
 10      ex->data[idx]++;           /* LINE 10: No bounds check! */
 11  }
 12
 13  int compute(struct example *ex) {
 14      int sum;                   /* LINE 14: Uninitialized! */
 15      for (int i = 0; i < ex->count; i++) {
 16          sum += ex->data[i];
 17      }
 18      return sum;
 19  }
```
```

### Section 4: Questions
```markdown
## Part 1 - LINE_IDENTIFICATION

Identify the line number where the bug occurs and explain why.

What is the critical issue?

A) Memory leak in the implementation
B) Missing synchronization or data persistence
C) Incorrect calculation or index
D) Missing boundary check

**Expected Answer:** [Letter]

## Part 2 - FIX_IMPLEMENTATION

Provide the corrected implementation.
```

### Section 5: Test Harness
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
typedef signed int s32;
typedef signed long long s64;

#define GFP_KERNEL 0
#define kmalloc(size, flags) malloc(size)
#define kzalloc(size, flags) calloc(1, size)
#define kfree(ptr) free(ptr)

/* Fixed structures if needed */
struct example {
    u32 count;
    u32 *data;
};

/* Student's fixed implementation */
__STUDENT_CODE__

int main(void) {
    int passed = 0;

    /* Test 1: Normal case should work */
    printf("Test 1: [description]... ");
    {
        /* Setup and test */
        if (condition) { printf("PASS\n"); passed++; }
        else { printf("FAIL\n"); }
    }

    /* Test 2: Edge case that triggers bug */
    printf("Test 2: [description]... ");
    {
        /* Test the specific bug scenario */
        if (condition) { printf("PASS\n"); passed++; }
        else { printf("FAIL\n"); }
    }

    /* Test 3: Another edge case */
    printf("Test 3: [description]... ");
    {
        if (condition) { printf("PASS\n"); passed++; }
        else { printf("FAIL\n"); }
    }

    printf("Score: %d/3\n", passed);
    return passed >= 2 ? 0 : 1;
}
```
```

### Section 6: Scoring
```markdown
## Scoring

Total 5 points, Pass threshold 3/5 (60%)
- Line identification: 2 points
- Correct fix compiles: 1 point
- All tests pass: 2 points
```

---

## Evaluation Process

### Step 1: Parse Student Response
Extract two parts from student submission:
1. Line identification answer
2. Fixed code implementation

### Step 2: Score Line Identification (30%)
```python
def score_line_id(student_answer: str, expected_lines: list) -> float:
    # Check if student identified correct line(s)
    for line in expected_lines:
        if str(line) in student_answer:
            return 1.0
    # Partial credit for nearby lines with good explanation
    return 0.0
```

### Step 3: Compile Fixed Code (20%)
```python
def compile_fix(student_code: str, harness: str) -> tuple:
    full_code = harness.replace("__STUDENT_CODE__", student_code)

    result = subprocess.run(
        ["gcc", "-std=c11", "-Wall", "-o", "/tmp/test", "-x", "c", "-"],
        input=full_code, capture_output=True, text=True
    )

    return result.returncode == 0, result.stderr
```

### Step 4: Run Tests (50%)
```python
def run_tests(executable: str) -> dict:
    result = subprocess.run(
        [executable], capture_output=True, text=True, timeout=30
    )

    match = re.search(r"Score:\s*(\d+)/(\d+)", result.stdout)
    if match:
        return {"passed": int(match.group(1)), "total": int(match.group(2))}
    return {"passed": 0, "total": 1}
```

### Complete Evaluation
```python
def evaluate_debugging(line_answer: str, fixed_code: str, harness: str,
                       expected_lines: list) -> dict:
    score = 0.0

    # Line identification (30%)
    line_score = score_line_id(line_answer, expected_lines)
    score += 0.3 * line_score

    # Compilation (20%)
    compiled, errors = compile_fix(fixed_code, harness)
    if compiled:
        score += 0.2

        # Test execution (50%)
        test_result = run_tests("/tmp/test")
        score += 0.5 * (test_result["passed"] / test_result["total"])

    return {
        "score": score,
        "line_correct": line_score > 0,
        "compiled": compiled,
        "tests_passed": test_result["passed"] if compiled else 0,
        "tests_total": test_result["total"] if compiled else 0
    }
```

---

## Common Bug Categories

1. **Bounds Checking**: Missing array/buffer bounds validation
2. **Uninitialized Variables**: Variables used before initialization
3. **Race Conditions**: Missing locks or atomic operations
4. **Memory Leaks**: Allocated memory not freed
5. **Write Ordering**: Missing flush barriers for crash consistency
6. **Off-by-One**: Incorrect loop bounds or index calculations
7. **Integer Overflow**: Arithmetic overflow not handled
8. **Null Pointer**: Missing NULL checks
9. **Deadlock**: Incorrect lock ordering
10. **Resource Starvation**: Unfair scheduling or allocation

---

## Example Complete Question

See: `generated_questions/claude-code-parsed/raid/debugging/question_01/input.txt`
