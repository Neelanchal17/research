# Performance Optimization Question Template

## Overview
Performance optimization questions provide unoptimized code and require students to improve specific metrics (throughput, latency, CPU usage, etc.) while maintaining correctness. The test harness measures both correctness and performance.

---

## Question Structure

### Section 1: Title and Metadata
```markdown
# Performance Optimization Question N: [Descriptive Title] (Linux Kernel Compatible)

## Background
[2-4 sentences explaining the concept, current performance issues,
and why optimization matters. Reference kernel subsystem.]

**Linux Source Files Reference:**
- [path/to/file1.c] - [description of optimized patterns]
- [path/to/file2.c] - [description]
```

### Section 2: Task
```markdown
## Task

Optimize the [component] function to achieve better [metric] using kernel-compatible patterns.
```

### Section 3: Required Implementation
```markdown
## Required Implementation

You must implement the following functions in C using kernel-compatible types:

```c
#include <linux/types.h>
#include <linux/bitops.h>

#define SOME_CONSTANT 8192

struct optimized_struct {
    unsigned long bitmap[SIZE];
    u32 hint;           /* Optimization: remember last position */
    u32 cache;          /* Optimization: cache frequently accessed data */
};

void opt_init(struct optimized_struct *s);
s32 opt_operation(struct optimized_struct *s);
void opt_cleanup(struct optimized_struct *s, u32 param);
```
```

### Section 4: Test Harness with Performance Measurement
```markdown
## Test Harness

Your implementation will be tested with the following harness. The placeholder `__STUDENT_CODE__` will be replaced with your implementation.

```c
#include <stdio.h>
#include <string.h>
#include <stdbool.h>
#include <time.h>

/* Kernel API compatibility macros */
typedef unsigned char u8;
typedef unsigned short u16;
typedef unsigned int u32;
typedef unsigned long long u64;
typedef signed int s32;
typedef signed long long s64;

#define BITS_PER_LONG (sizeof(unsigned long) * 8)

/* Kernel-style helper macros */
static inline void set_bit(int nr, unsigned long *addr) { /* ... */ }
static inline void clear_bit(int nr, unsigned long *addr) { /* ... */ }
static inline int test_bit(int nr, const unsigned long *addr) { /* ... */ }

struct optimized_struct {
    /* ... */
};

__STUDENT_CODE__

int main(void) {
    struct optimized_struct s;
    int passed = 0;

    /* Test 1: Correctness - basic functionality */
    printf("Test 1 (correctness): ");
    opt_init(&s);
    s32 r1 = opt_operation(&s);
    s32 r2 = opt_operation(&s);
    if (r1 >= 0 && r2 >= 0 && r1 != r2) {
        printf("PASS\n"); passed++;
    } else {
        printf("FAIL\n");
    }

    /* Test 2: Correctness - edge case */
    printf("Test 2 (edge case): ");
    opt_cleanup(&s, r1);
    s32 r3 = opt_operation(&s);
    if (r3 == r1) {
        printf("PASS\n"); passed++;
    } else {
        printf("FAIL\n");
    }

    /* Test 3: PERFORMANCE - Sequential operations */
    printf("Test 3 (speed): ");
    opt_init(&s);
    clock_t start = clock();
    for (int i = 0; i < 5000; i++) {
        opt_operation(&s);
    }
    clock_t end = clock();
    double time_ms = (double)(end - start) * 1000.0 / CLOCKS_PER_SEC;
    if (time_ms < 50) {  /* Target: < 50ms */
        printf("PASS (%.2f ms)\n", time_ms);
        passed++;
    } else {
        printf("FAIL (%.2f ms, target < 50ms)\n", time_ms);
    }

    /* Test 4: PERFORMANCE - Mixed operations pattern */
    printf("Test 4 (mixed pattern): ");
    opt_init(&s);
    start = clock();
    for (int i = 0; i < 1000; i++) {
        s32 b = opt_operation(&s);
        if (i % 2 == 0) opt_cleanup(&s, b);
    }
    end = clock();
    time_ms = (double)(end - start) * 1000.0 / CLOCKS_PER_SEC;
    if (time_ms < 20) {  /* Target: < 20ms */
        printf("PASS (%.2f ms)\n", time_ms);
        passed++;
    } else {
        printf("FAIL (%.2f ms, target < 20ms)\n", time_ms);
    }

    printf("Score: %d/4\n", passed);
    return passed >= 3 ? 0 : 1;
}
```
```

### Section 5: Optimization Hints
```markdown
## Linux Source Files to Study

For reference, examine these functions in the Linux kernel source:
- `function1()` in `path/to/file.c` - [optimization technique used]
- `function2()` in `path/to/file.c` - [optimization technique used]

## Potential Optimization Techniques
- [Technique 1]: [Brief description]
- [Technique 2]: [Brief description]
- [Technique 3]: [Brief description]
```

### Section 6: Submission Format
```markdown
## Submission Format

Provide your implementation as C code that implements all required functions.
Your code will replace the `__STUDENT_CODE__` placeholder in the test harness.
Use kernel-compatible types and optimize for [specific pattern].
```

---

## Evaluation Process

### Step 1: Correctness Tests (50%)
First verify the optimized code is still correct:

```python
def check_correctness(output: str) -> tuple:
    """Extract correctness test results."""
    correctness_tests = []
    for line in output.split('\n'):
        if 'correctness' in line.lower() or 'edge case' in line.lower():
            correctness_tests.append('PASS' in line)
    return sum(correctness_tests), len(correctness_tests)
```

### Step 2: Performance Tests (50%)
Then measure performance metrics:

```python
def check_performance(output: str) -> tuple:
    """Extract performance test results and timings."""
    perf_tests = []
    timings = []

    for line in output.split('\n'):
        if 'speed' in line.lower() or 'pattern' in line.lower():
            perf_tests.append('PASS' in line)
            # Extract timing if present
            match = re.search(r'(\d+\.?\d*)\s*ms', line)
            if match:
                timings.append(float(match.group(1)))

    return sum(perf_tests), len(perf_tests), timings
```

### Complete Evaluation
```python
def evaluate_performance(student_code: str, harness: str) -> dict:
    # Compile
    full_code = harness.replace("__STUDENT_CODE__", student_code)
    compile_result = subprocess.run(
        ["gcc", "-O2", "-std=c11", "-o", "/tmp/test", "-x", "c", "-"],
        input=full_code, capture_output=True, text=True
    )

    if compile_result.returncode != 0:
        return {"score": 0.0, "error": "Compilation failed"}

    # Run multiple times for stable measurement
    best_result = None
    for _ in range(3):
        result = subprocess.run(
            ["/tmp/test"], capture_output=True, text=True, timeout=60
        )
        if best_result is None or 'PASS' in result.stdout:
            best_result = result

    output = best_result.stdout

    # Parse score
    match = re.search(r"Score:\s*(\d+)/(\d+)", output)
    if match:
        passed, total = int(match.group(1)), int(match.group(2))
        return {
            "score": passed / total,
            "passed": passed,
            "total": total,
            "output": output
        }

    return {"score": 0.0, "error": "Could not parse output"}
```

---

## Performance Metric Categories

1. **Throughput**: Operations per second
   - Target: X ops/sec or Y% improvement over baseline

2. **Latency**: Time per operation
   - Target: < X ms per operation

3. **CPU Efficiency**: CPU cycles or utilization
   - Target: < X% CPU during idle wait

4. **Memory Efficiency**: Memory usage
   - Target: < X bytes per operation

5. **Cache Hit Rate**: Cache performance
   - Target: > X% hit rate

---

## Common Optimization Techniques

1. **Locality Hints**: Remember last allocation position
2. **Word-Level Operations**: Process 64 bits at once instead of 1
3. **Caching**: Cache frequently accessed computations
4. **Batching**: Amortize overhead across multiple operations
5. **Lock-Free**: Use atomic operations instead of locks
6. **Prefetching**: Hint CPU about upcoming memory accesses
7. **Branch Prediction**: Use likely()/unlikely() macros

---

## Example Complete Question

See: `generated_questions/claude-code-parsed/file_system_implementation/performance_optimizations/question_01/input.txt`
