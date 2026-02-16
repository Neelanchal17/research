#!/usr/bin/env python3
import sys
import os

# Add current directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from output_structure import Response_structure

"""
Evaluation script for: Performance Optimization Question 3: DMA Buffer Alignment Optimization
Compiles and runs the student's C code with the test harness.
"""

import subprocess
import tempfile
import re


def get_reference_code():
    """Load reference code from ref_answer.py"""
    ref_answer_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'ref_answer', 'ref_answer.py')
    import importlib.util
    spec = importlib.util.spec_from_file_location("ref_answer", ref_answer_path)
    ref_module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(ref_module)
    return ref_module.get_reference_answer()


def parse_perf_time(output: str) -> float:
    match = re.search(r'PERF_TIME:\s*([\d.]+)', output)
    if match:
        return float(match.group(1))
    return float('inf')


HEADER_CODE = '''
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <stdbool.h>
#include <stddef.h>
#include <string.h>
#include <time.h>

struct free_block {
    size_t size;
    struct free_block *next;
};

struct dma_allocator {
    uint8_t *pool;
    size_t pool_size;
    size_t page_size;
    struct free_block *free_list;
    size_t allocated_bytes;
    size_t wasted_bytes;
    size_t allocation_count;
};

/* Student's implementation */
'''

TEST_HARNESS = '''
int main() {
    int passed = 0;
    uint8_t pool[1024 * 1024];  /* 1MB pool */

/* Kernel compatibility definitions */
#ifndef EINVAL
#define EINVAL 22
#endif
#ifndef ERANGE
#define ERANGE 34
#endif
#ifndef ENOMEM
#define ENOMEM 12
#endif
#ifndef ENOENT
#define ENOENT 2
#endif
#ifndef EIO
#define EIO 5
#endif
#ifndef ENOSPC
#define ENOSPC 28
#endif
#ifndef EEXIST
#define EEXIST 17
#endif

/* Kernel-style types */
typedef uint8_t u8;
typedef uint16_t u16;
typedef uint32_t u32;
typedef uint64_t u64;
typedef int8_t s8;
typedef int16_t s16;
typedef int32_t s32;
typedef int64_t s64;

/* 1MB pool */
    struct dma_allocator a;

    /* Test 1: Alignment correctness */
    dma_alloc_init(&a, pool, sizeof(pool), 4096);
    size_t alignments[] = {64, 128, 256, 512, 4096};
    int all_aligned = 1;
    void *ptrs[5];
    for (int i = 0; i < 5; i++) {
        ptrs[i] = dma_alloc(&a, 1024, alignments[i]);
        if (ptrs[i] == NULL || ((uintptr_t)ptrs[i] % alignments[i]) != 0) {
            all_aligned = 0;
        }
    }
    if (all_aligned) {
        printf("Test 1 (alignment): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (alignment): FAIL\\n");
    }

    /* Free allocations */
    for (int i = 0; i < 5; i++) {
        if (ptrs[i]) dma_free(&a, ptrs[i], 1024);
    }

    /* Test 2: Fragmentation control */
    dma_alloc_init(&a, pool, sizeof(pool), 4096);
    void *allocs[100];
    for (int i = 0; i < 100; i++) {
        size_t sz = 64 + (i % 8) * 64;  /* 64-512 bytes */
        allocs[i] = dma_alloc(&a, sz, 64);
    }
    /* Free every other allocation */
    for (int i = 0; i < 100; i += 2) {
        if (allocs[i]) {
            size_t sz = 64 + (i % 8) * 64;
            dma_free(&a, allocs[i], sz);
        }
    }
    double frag = dma_get_fragmentation(&a);
    if (frag < 0.20) {
        printf("Test 2 (fragmentation %.2f): PASS\\n", frag);
        passed++;
    } else {
        printf("Test 2 (fragmentation %.2f): FAIL (target: <0.20)\\n", frag);
    }

    /* Test 3: Utilization */
    double util = dma_get_utilization(&a);
    if (util > 0.01 && util < 1.0) {  /* Should have some allocation */
        printf("Test 3 (utilization %.2f): PASS\\n", util);
        passed++;
    } else {
        printf("Test 3 (utilization %.2f): FAIL\\n", util);
    }

    /* Test 4: Reuse freed memory */
    dma_alloc_init(&a, pool, sizeof(pool), 4096);
    void *p1 = dma_alloc(&a, 4096, 4096);
    dma_free(&a, p1, 4096);
    void *p2 = dma_alloc(&a, 4096, 4096);
    if (p2 != NULL) {  /* Should succeed, reusing freed space */
        printf("Test 4 (memory reuse): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (memory reuse): FAIL\\n");
    }

    /* Test 5: Large allocation */
    dma_alloc_init(&a, pool, sizeof(pool), 4096);
    void *large = dma_alloc(&a, 512 * 1024, 4096);  /* 512KB */
    if (large != NULL && ((uintptr_t)large % 4096) == 0) {
        printf("Test 5 (large allocation): PASS\\n");
        passed++;
    } else {
        printf("Test 5 (large allocation): FAIL\\n");
    }

    printf("Score: %d/5\\n", passed);

    /* Performance test */
    struct timespec perf_ts_start, perf_ts_end;
        clock_gettime(CLOCK_MONOTONIC, &perf_ts_start);
    for (int perf_i = 0; perf_i < 10000; perf_i++) {
        dma_alloc_init(&a, pool, sizeof(pool), 4096);
        void *p1 = dma_alloc(&a, 1024, 64);
        void *p2 = dma_alloc(&a, 2048, 128);
        void *p3 = dma_alloc(&a, 4096, 256);
        if (p1) dma_free(&a, p1, 1024);
        if (p2) dma_free(&a, p2, 2048);
        if (p3) dma_free(&a, p3, 4096);
        dma_get_fragmentation(&a);
        dma_get_utilization(&a);
    }
    clock_gettime(CLOCK_MONOTONIC, &perf_ts_end);
    double perf_time = (perf_ts_end.tv_sec - perf_ts_start.tv_sec) + (perf_ts_end.tv_nsec - perf_ts_start.tv_nsec) / 1e9;
    printf("PERF_TIME: %f\\n", perf_time);

    return passed >= 4 ? 0 : 1;
}
'''

def extract_c_code(response: str) -> str:
    """Extract C code from markdown code blocks or raw text."""
    pattern = r'```c\s*(.*?)```'
    matches = re.findall(pattern, response, re.DOTALL)
    if matches:
        return '\n'.join(matches)

    pattern = r'```\s*(.*?)```'
    matches = re.findall(pattern, response, re.DOTALL)
    if matches:
        return '\n'.join(matches)

    return response


def parse_test_results(output: str) -> dict:
    """Parse test output to extract individual test results."""
    passed_tests = []
    failed_tests = []
    
    for line in output.split('\n'):
        # Match patterns like "Test 1 (basic write): PASS" or "Test 1: PASS"
        match = re.match(r'Test\s+(\d+)(?:\s*\(([^)]+)\))?:\s*(PASS|FAIL)', line)
        if match:
            test_num = match.group(1)
            test_name = match.group(2) if match.group(2) else f"test_{test_num}"
            result = match.group(3)
            
            test_info = f"{test_name}"
            if result == 'PASS':
                passed_tests.append(test_info)
            else:
                failed_tests.append(test_info)
    
    return {"passed_tests": passed_tests, "failed_tests": failed_tests}


def compile_and_run_code(code: str, tmpdir: str) -> tuple:
    """Compile and run C code, return (success, output, error)."""
    src_file = os.path.join(tmpdir, 'solution.c')
    exe_file = os.path.join(tmpdir, 'solution')

    with open(src_file, 'w') as f:
        f.write(code)

    compile_result = subprocess.run(
        ['gcc', '-o', exe_file, src_file, '-lm'],
        capture_output=True,
        text=True,
        timeout=30
    )

    if compile_result.returncode != 0:
        return (False, None, compile_result.stderr)

    try:
        run_result = subprocess.run(
            [exe_file],
            capture_output=True,
            text=True,
            timeout=60
        )
        return (True, run_result.stdout, None)
    except subprocess.TimeoutExpired:
        return (False, None, "Execution timed out")
    except Exception as e:
        return (False, None, str(e))


def evaluate_llm_response(response: Response_structure) -> tuple:
    """Evaluate the student's C code implementation."""
    # Extract the response field
    response_text = response.code

    student_code = extract_c_code(response_text)

    full_student_code = HEADER_CODE + '\n' + student_code + '\n' + TEST_HARNESS

    # Get reference code
    ref_code = get_reference_code()
    full_ref_code = HEADER_CODE + '\n' + ref_code + '\n' + TEST_HARNESS

    with tempfile.TemporaryDirectory() as tmpdir:
        # Run reference code first
        ref_success, ref_output, ref_error = compile_and_run_code(full_ref_code, tmpdir)
        ref_time = parse_perf_time(ref_output) if ref_success and ref_output else float('inf')

        # Run student code
        success, output, error = compile_and_run_code(full_student_code, tmpdir)

        if not success:
            _score = 0.0
            _passed = _score >= 0.5
            _result = {
                "score": 0.0,
                "compiled": False,
                "error": error
            }
            return (_passed, _result, _score, None)

        # Parse correctness score
        score_match = re.search(r'Score:\s*(\d+)/(\d+)', output)
        if score_match:
            passed = int(score_match.group(1))
            total = int(score_match.group(2))
            correctness_score = passed / total
        else:
            correctness_score = 0.0

        # Parse performance time
        student_time = parse_perf_time(output)

        # Calculate performance score
        if ref_time > 0 and student_time < float('inf'):
            ratio = student_time / ref_time
            if ratio <= 1.5:
                perf_score = 1.0
            elif ratio <= 2.0:
                perf_score = 0.75
            elif ratio <= 3.0:
                perf_score = 0.5
            else:
                perf_score = 0.0
        else:
            perf_score = 0.0
            ratio = float('inf')

        # Final score: 70% correctness + 30% performance
        _score = 0.7 * correctness_score + 0.3 * perf_score
        _passed = _score >= 0.5
        _result = {
            "score": _score,
            "correctness_score": correctness_score,
            "performance_score": perf_score,
            "student_time": student_time,
            "reference_time": ref_time,
            "time_ratio": ratio,
            "compiled": True,
            "output": output
        }
        return (_passed, _result, _score, None)


if __name__ == "__main__":
    test_response = Response_structure(code="test")
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")
