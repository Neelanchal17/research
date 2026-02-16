# New Feature Development Question Template

## Overview
New feature development questions require students to design and implement new functionality for Linux kernel storage subsystems. Students must understand existing kernel patterns, propose an implementation approach, and provide working code that passes functional tests and meets performance requirements.

---

## Question Structure

### Section 1: Title and Metadata
```markdown
# New Feature Development Question N: [Descriptive Title] (Linux Kernel Module)

**Language:** C (Linux Kernel Module)
**Type:** FUNCTIONAL_TEST [+ PERFORMANCE | + INTEGRATION_TEST]
**Difficulty:** [Easy | Medium | Hard]
**Topics:** [Topic1], [Topic2], Feature Development, Kernel Development

## Background
[3-5 sentences explaining the feature context, why it's needed,
and how it relates to existing Linux kernel subsystems.
Reference specific kernel files and patterns.]

## Linux Source Files Reference
- [path/to/file1.c] - [description of relevant code]
- [path/to/file2.h] - [description of data structures]
```

### Section 2: Feature Request
Clearly describe what the student must implement:
```markdown
## Feature Request
[2-3 sentences describing the feature at a high level.]

## Requirements
- [Requirement 1: functional behavior]
- [Requirement 2: performance constraint]
- [Requirement 3: compatibility requirement]
- [Requirement 4: edge case handling]
```

### Section 3: Expected Design / Required Implementation
Provide the API and data structures the student must implement:
```markdown
## Expected Design

```c
#include <linux/types.h>
#include <linux/slab.h>

/* Core data structures */
struct feature_context {
    u32 field1;
    u64 field2;
    /* ... */
};

/* Required functions - student must implement */

/**
 * feature_init - Initialize the feature
 * @ctx: pointer to context structure
 * @param: initialization parameter
 *
 * Returns 0 on success, negative error code on failure.
 */
int feature_init(struct feature_context *ctx, u32 param);

/**
 * feature_operation - Main operation
 * @ctx: context
 * @data: input data
 * @len: length in bytes
 *
 * Returns bytes processed or negative error code.
 */
ssize_t feature_operation(struct feature_context *ctx, void *data, size_t len);

/**
 * feature_cleanup - Release resources
 * @ctx: context to clean up
 */
void feature_cleanup(struct feature_context *ctx);
```
```

### Section 4: Test Harness
```markdown
## Test Harness

Your implementation will be tested with the following harness. The placeholder `__STUDENT_CODE__` will be replaced with your implementation.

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
#define pr_info(...) printf(__VA_ARGS__)
#define pr_err(...) fprintf(stderr, __VA_ARGS__)

/* Negative error codes */
#define ENOMEM 12
#define EINVAL 22
#define EIO    5

/* Data structure definitions */
struct feature_context {
    /* ... */
};

/* Student's implementation */
__STUDENT_CODE__

int main(void) {
    int passed = 0;
    struct feature_context ctx;

    /* Test 1: Basic initialization */
    printf("Test 1: Feature initialization... ");
    {
        int ret = feature_init(&ctx, 0);
        if (ret == 0) {
            printf("PASS\n"); passed++;
        } else {
            printf("FAIL (ret=%d)\n", ret);
        }
    }

    /* Test 2: Core functionality */
    printf("Test 2: Core operation... ");
    {
        /* Setup test data */
        char data[256] = "test_data";
        ssize_t result = feature_operation(&ctx, data, sizeof(data));
        if (result > 0) {
            printf("PASS\n"); passed++;
        } else {
            printf("FAIL\n");
        }
    }

    /* Test 3: Edge case handling */
    printf("Test 3: Edge case (null input)... ");
    {
        ssize_t result = feature_operation(&ctx, NULL, 0);
        if (result == -EINVAL) {
            printf("PASS\n"); passed++;
        } else {
            printf("FAIL\n");
        }
    }

    /* Test 4: Resource cleanup */
    printf("Test 4: Cleanup... ");
    {
        feature_cleanup(&ctx);
        /* Verify no crash, resources freed */
        printf("PASS\n"); passed++;
    }

    printf("Score: %d/4\n", passed);
    return passed >= 3 ? 0 : 1;
}
```
```

### Section 5: Linux Source Reference (Optional)
For complex features, provide hints about existing kernel patterns:
```markdown
## Linux Source Files to Study

For reference, examine these implementations in the Linux kernel:
- `function1()` in `path/to/file.c` - [relevant pattern description]
- `struct similar_context` in `path/to/file.h` - [similar data structure]
- `existing_feature_init()` in `path/to/file.c` - [initialization pattern]
```

### Section 6: Evaluation Criteria
```markdown
## Evaluation Criteria

- Functional correctness: X%
- Error handling: Y%
- Performance overhead: Z%
- Code quality (kernel style): W%

## Performance Targets (if applicable)
- Operation throughput: > N ops/sec
- Memory overhead: < X bytes per object
- Latency: < Y microseconds per operation
```

### Section 7: Submission Format
```markdown
## Submission Format

Provide your implementation as C code that implements all required functions.
Your code will replace the `__STUDENT_CODE__` placeholder in the test harness.
Use kernel-compatible types (u8, u16, u32, u64, s32, s64) and patterns.
```

---

## Evaluation Process

### Step 1: Code Substitution
Replace `__STUDENT_CODE__` placeholder with student submission.

### Step 2: Compilation
```bash
gcc -std=c11 -Wall -o test combined.c
```
- Must compile without errors
- Warnings are noted but don't fail compilation (unlike basic_implementation)

### Step 3: Functional Test Execution
```bash
timeout 60s ./test
```
- 60-second timeout (longer than basic implementation for complex features)
- Captures stdout for score parsing

### Step 4: Performance Test (if applicable)
```python
def run_performance_test(executable: str, target: dict) -> dict:
    import time

    # Run timed operations
    start = time.perf_counter()
    result = subprocess.run([executable, "--perf"], capture_output=True, text=True)
    elapsed = time.perf_counter() - start

    # Check against targets
    meets_targets = True
    if "throughput" in target:
        actual = parse_throughput(result.stdout)
        meets_targets &= actual >= target["throughput"]

    if "latency_ms" in target:
        actual = parse_latency(result.stdout)
        meets_targets &= actual <= target["latency_ms"]

    return {"meets_targets": meets_targets, "elapsed": elapsed}
```

### Complete Evaluation
```python
import subprocess
import re

def evaluate_feature(student_code: str, harness: str, perf_targets: dict = None) -> dict:
    # Combine code
    full_code = harness.replace("__STUDENT_CODE__", student_code)

    # Compile
    compile_result = subprocess.run(
        ["gcc", "-std=c11", "-Wall", "-o", "/tmp/test", "-x", "c", "-"],
        input=full_code, capture_output=True, text=True
    )

    if compile_result.returncode != 0:
        return {"score": 0.0, "error": "Compilation failed",
                "details": compile_result.stderr}

    # Run functional tests
    try:
        run_result = subprocess.run(
            ["/tmp/test"], capture_output=True, text=True, timeout=60
        )
    except subprocess.TimeoutExpired:
        return {"score": 0.0, "error": "Timeout"}

    # Parse functional score
    match = re.search(r"Score:\s*(\d+)/(\d+)", run_result.stdout)
    if not match:
        return {"score": 0.0, "error": "Could not parse output"}

    passed, total = int(match.group(1)), int(match.group(2))
    func_score = passed / total

    # Performance test (if applicable)
    perf_score = 1.0
    if perf_targets:
        perf_result = run_performance_test("/tmp/test", perf_targets)
        perf_score = 1.0 if perf_result["meets_targets"] else 0.5

    # Weighted final score (typically 70% functional, 30% performance)
    if perf_targets:
        final_score = 0.7 * func_score + 0.3 * perf_score
    else:
        final_score = func_score

    return {
        "score": final_score,
        "functional_passed": passed,
        "functional_total": total,
        "perf_passed": perf_score == 1.0 if perf_targets else None,
        "output": run_result.stdout
    }
```

---

## Feature Categories

### 1. Storage Layer Features
- Block device enhancements (caching, tiering)
- Device mapper targets (compression, encryption, dedup)
- I/O scheduling policies

### 2. File System Features
- New allocation strategies
- Metadata enhancements
- Caching mechanisms
- Integrity additions

### 3. Crash Consistency Features
- Journaling enhancements
- Checkpointing mechanisms
- Recovery improvements

### 4. Performance Features
- Prefetching
- Batching optimizations
- Lock-free data structures

---

## Design Principles for Feature Questions

1. **Kernel Compatibility**: All code must use kernel types and patterns
2. **Error Handling**: Proper negative error codes (-ENOMEM, -EINVAL, -EIO)
3. **Resource Management**: Proper allocation/deallocation lifecycle
4. **Concurrency Awareness**: Consider locking requirements (even if simplified)
5. **Modularity**: Clean function interfaces with clear responsibilities

---

## Scoring Breakdown

### Typical Distribution:
| Component | Weight | Description |
|-----------|--------|-------------|
| Functional Tests | 50-60% | All required tests pass |
| Edge Cases | 15-20% | NULL checks, bounds, error conditions |
| Performance | 15-20% | Meets throughput/latency targets |
| Code Quality | 5-10% | Follows kernel style, readable |

### Pass Threshold:
- Typically 60% (3/5 tests or equivalent)
- Must pass all critical path tests

---

## Example Complete Question

See: `generated_questions/claude-code-parsed/data_integrity/new_feature_development/question_01/input.txt`

