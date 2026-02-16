#!/usr/bin/env python3
"""Evaluation script for: Performance Optimizations Question 08"""

import subprocess
import tempfile
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from output_structure import Response_structure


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

TEST_HARNESS = """
#include <stdio.h>
#include <stdint.h>
#include <stdbool.h>
#include <string.h>
#include <time.h>


/* Kernel-style types */
typedef uint8_t u8;
typedef uint16_t u16;
typedef uint32_t u32;
typedef uint64_t u64;
typedef int8_t s8;
typedef int16_t s16;
typedef int32_t s32;
typedef int64_t s64;
#define CACHE_SIZE 64
#define MAX_NAME 32

struct dentry {
    char name[MAX_NAME];
    uint32_t parent_inum;
    uint32_t inum;
    bool valid;
    bool negative;  /* Entry known to not exist */
};

struct dentry_cache {
    struct dentry entries[CACHE_SIZE];
    int count;
    int hits;
    int misses;
};

__STUDENT_CODE__

int main() {
    struct dentry_cache dc;
    int passed = 0;

    dcache_init(&dc);

    /* Test 1: Insert and lookup */
    dcache_insert(&dc, "file.txt", 1, 100);  /* parent=1, inum=100 */
    uint32_t inum = dcache_lookup(&dc, "file.txt", 1);
    if (inum == 100) {
        printf("Test 1 (lookup): PASS\\n"); passed++;
    } else { printf("Test 1 (lookup): FAIL\\n"); }

    /* Test 2: Same name different parent */
    dcache_insert(&dc, "file.txt", 2, 200);
    uint32_t inum1 = dcache_lookup(&dc, "file.txt", 1);
    uint32_t inum2 = dcache_lookup(&dc, "file.txt", 2);
    if (inum1 == 100 && inum2 == 200) {
        printf("Test 2 (parent scope): PASS\\n"); passed++;
    } else { printf("Test 2 (parent scope): FAIL\\n"); }

    /* Test 3: Negative entry caching */
    dcache_insert_negative(&dc, "nofile.txt", 1);
    int neg = dcache_is_negative(&dc, "nofile.txt", 1);
    if (neg) {
        printf("Test 3 (negative): PASS\\n"); passed++;
    } else { printf("Test 3 (negative): FAIL\\n"); }

    /* Test 4: Invalidation */
    dcache_invalidate(&dc, "file.txt", 1);
    inum = dcache_lookup(&dc, "file.txt", 1);
    if (inum == 0) {
        printf("Test 4 (invalidate): PASS\\n"); passed++;
    } else { printf("Test 4 (invalidate): FAIL\\n"); }

    printf("Score: %d/4\\n", passed);

    /* Performance measurement */
    struct timespec perf_ts_start, perf_ts_end;
        clock_gettime(CLOCK_MONOTONIC, &perf_ts_start);
    for (int perf_i = 0; perf_i < 20000; perf_i++) {
        dcache_init(&dc);
        for (int j = 0; j < 30; j++) {
            char name[32];
            snprintf(name, 32, "file%d.txt", j);
            dcache_insert(&dc, name, 1, 100 + j);
            dcache_lookup(&dc, name, 1);
        }
    }
    clock_gettime(CLOCK_MONOTONIC, &perf_ts_end);
    double perf_time = (perf_ts_end.tv_sec - perf_ts_start.tv_sec) + (perf_ts_end.tv_nsec - perf_ts_start.tv_nsec) / 1e9;
    printf("PERF_TIME: %f\\n", perf_time);

    return passed >= 3 ? 0 : 1;
}
"""


def run_code(code: str, tmpdir: str, suffix: str = "") -> tuple:
    """Compile and run code, return (success, output, error)"""
    full_code = TEST_HARNESS.replace("__STUDENT_CODE__", code)
    src_file = os.path.join(tmpdir, f'solution{suffix}.c')
    exe_file = os.path.join(tmpdir, f'solution{suffix}')

    with open(src_file, 'w') as f:
        f.write(full_code)

    try:
        compile_result = subprocess.run(
            ['gcc', '-o', exe_file, src_file, '-lm', '-w', '-O2'],
            capture_output=True, text=True, timeout=30
        )
    except subprocess.TimeoutExpired:
        return (False, "", "Compilation timed out")

    if compile_result.returncode != 0:
        return (False, "", compile_result.stderr[:500])

    try:
        run_result = subprocess.run([exe_file], capture_output=True, text=True, timeout=60)
        return (True, run_result.stdout, "")
    except subprocess.TimeoutExpired:
        return (False, "", "Execution timed out")
    except Exception as e:
        return (False, "", str(e))


def evaluate_llm_response(response: Response_structure) -> tuple:
    student_code = response.code

    if not student_code.strip():
        return (False, {"score": 0.0, "compiled": False, "error": "No code found"}, 0.0, None)

    with tempfile.TemporaryDirectory() as tmpdir:
        # Run reference code first
        ref_code = get_reference_code()
        ref_success, ref_output, ref_error = run_code(ref_code, tmpdir, "_ref")
        ref_time = parse_perf_time(ref_output) if ref_success else float('inf')

        # Run student code
        student_success, student_output, student_error = run_code(student_code, tmpdir, "_student")

        if not student_success:
            return (False, {"score": 0.0, "compiled": False, "error": student_error}, 0.0, None)

        # Parse correctness score
        score_match = re.search(r'Score:\s*(\d+)/(\d+)', student_output)
        if not score_match:
            return (False, {"score": 0.0, "compiled": True, "error": "Could not parse score", "output": student_output}, 0.0, None)

        passed_tests = int(score_match.group(1))
        total = int(score_match.group(2))
        correctness_score = passed_tests / total if total > 0 else 0.0

        # Parse performance time
        student_time = parse_perf_time(student_output)

        # Calculate performance score based on ratio to reference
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

        # Final score: 70% correctness + 30% performance
        final_score = 0.7 * correctness_score + 0.3 * perf_score
        passed = final_score >= 0.5

        return (passed, {
            "score": final_score,
            "correctness_score": correctness_score,
            "performance_score": perf_score,
            "student_time": student_time,
            "ref_time": ref_time,
            "time_ratio": student_time / ref_time if ref_time > 0 else float('inf'),
            "compiled": True,
            "passed": passed_tests,
            "total": total,
            "output": student_output
        }, final_score, None)


if __name__ == "__main__":
    test_response = Response_structure(code="// Sample code")
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")
