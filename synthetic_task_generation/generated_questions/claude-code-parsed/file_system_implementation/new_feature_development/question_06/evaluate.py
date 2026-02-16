#!/usr/bin/env python3
"""Evaluation script for: New Feature Development Question 06"""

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
#define MAX_LOCKS 32
#define MAX_FILES 64

typedef enum {
    LOCK_NONE,
    LOCK_SHARED,
    LOCK_EXCLUSIVE
} LockType;

struct file_lock {
    int file_id;
    int owner;
    LockType type;
    bool valid;
};

struct lock_table {
    struct file_lock locks[MAX_LOCKS];
    int lock_count;
};

__STUDENT_CODE__

int main() {
    struct lock_table lt;
    int passed = 0;
    int total = 9;

    lock_init(&lt);

    /* Test 1: Acquire shared lock */
    int ret = lock_acquire(&lt, 10, 100, LOCK_SHARED);
    if (ret == 0) {
        printf("Test 1 (shared lock): PASS\\n"); passed++;
    } else { printf("Test 1 (shared lock): FAIL\\n"); }

    /* Test 2: Multiple shared locks allowed */
    ret = lock_acquire(&lt, 10, 200, LOCK_SHARED);
    if (ret == 0 && lock_count_holders(&lt, 10) == 2) {
        printf("Test 2 (multi shared): PASS\\n"); passed++;
    } else { printf("Test 2 (multi shared): FAIL\\n"); }

    /* Test 3: Exclusive lock blocked by shared */
    ret = lock_acquire(&lt, 10, 300, LOCK_EXCLUSIVE);
    if (ret != 0) {
        printf("Test 3 (excl blocked): PASS\\n"); passed++;
    } else { printf("Test 3 (excl blocked): FAIL\\n"); }

    /* Test 4: Release and acquire exclusive */
    lock_release(&lt, 10, 100);
    lock_release(&lt, 10, 200);
    ret = lock_acquire(&lt, 10, 300, LOCK_EXCLUSIVE);
    if (ret == 0 && lock_count_holders(&lt, 10) == 1) {
        printf("Test 4 (exclusive): PASS\\n"); passed++;
    } else { printf("Test 4 (exclusive): FAIL\\n"); }

    /* Test 5: Stress - 500 lock/unlock cycles on multiple files */
    struct lock_table lt_stress;
    lock_init(&lt_stress);
    int stress_ok = 1;
    for (int i = 0; i < 500; i++) {
        int file = i % 10;
        int owner = i % 20;
        LockType type = (i % 3 == 0) ? LOCK_EXCLUSIVE : LOCK_SHARED;
        /* Clear all locks first for simplicity */
        if (i % 25 == 0) {
            lock_init(&lt_stress);
        }
        ret = lock_acquire(&lt_stress, file, owner, type);
        if (ret == 0) {
            lock_release(&lt_stress, file, owner);
        }
    }
    if (stress_ok) { printf("Test 5 (stress): PASS\\n"); passed++; }
    else { printf("Test 5 (stress): FAIL\\n"); }

    /* Test 6: Fill lock table to capacity */
    struct lock_table lt_full;
    lock_init(&lt_full);
    int full_ok = 1;
    for (int i = 0; i < MAX_LOCKS; i++) {
        ret = lock_acquire(&lt_full, i, i + 1000, LOCK_SHARED);
        if (ret != 0) full_ok = 0;
    }
    /* Should fail - table full */
    ret = lock_acquire(&lt_full, 999, 9999, LOCK_SHARED);
    if (ret == 0) full_ok = 0;
    if (full_ok && lt_full.lock_count == MAX_LOCKS) { printf("Test 6 (capacity): PASS\\n"); passed++; }
    else { printf("Test 6 (capacity): FAIL\\n"); }

    /* Test 7: Exclusive blocks shared */
    struct lock_table lt_excl;
    lock_init(&lt_excl);
    lock_acquire(&lt_excl, 50, 1000, LOCK_EXCLUSIVE);
    ret = lock_acquire(&lt_excl, 50, 2000, LOCK_SHARED);
    if (ret != 0) { printf("Test 7 (excl blocks shared): PASS\\n"); passed++; }
    else { printf("Test 7 (excl blocks shared): FAIL\\n"); }

    /* Test 8: Release non-existent lock */
    struct lock_table lt_rel;
    lock_init(&lt_rel);
    lock_acquire(&lt_rel, 60, 500, LOCK_SHARED);
    ret = lock_release(&lt_rel, 60, 999);  /* Wrong owner */
    int ret2 = lock_release(&lt_rel, 99, 500);  /* Wrong file */
    if (ret != 0 && ret2 != 0 && lt_rel.lock_count == 1) { printf("Test 8 (release checks): PASS\\n"); passed++; }
    else { printf("Test 8 (release checks): FAIL\\n"); }

    /* Test 9: Many shared holders on same file */
    struct lock_table lt_many;
    lock_init(&lt_many);
    int many_ok = 1;
    for (int i = 0; i < MAX_LOCKS; i++) {
        ret = lock_acquire(&lt_many, 77, 5000 + i, LOCK_SHARED);
        if (ret != 0) many_ok = 0;
    }
    if (lock_count_holders(&lt_many, 77) != MAX_LOCKS) many_ok = 0;
    /* All holders - should block exclusive */
    ret = lock_acquire(&lt_many, 77, 9999, LOCK_EXCLUSIVE);
    if (ret == 0) many_ok = 0;
    if (many_ok) { printf("Test 9 (many shared): PASS\\n"); passed++; }
    else { printf("Test 9 (many shared): FAIL\\n"); }

    printf("Score: %d/%d\\n", passed, total);

    /* Performance measurement */
    struct timespec perf_ts_start, perf_ts_end;
        clock_gettime(CLOCK_MONOTONIC, &perf_ts_start);
    for (int perf_i = 0; perf_i < 20000; perf_i++) {
        struct lock_table perf_lt;
        lock_init(&perf_lt);
        for (int j = 0; j < 10; j++) {
            lock_acquire(&perf_lt, j, perf_i + j, LOCK_SHARED);
            lock_count_holders(&perf_lt, j);
            lock_release(&perf_lt, j, perf_i + j);
        }
    }
    clock_gettime(CLOCK_MONOTONIC, &perf_ts_end);
    double perf_time = (perf_ts_end.tv_sec - perf_ts_start.tv_sec) + (perf_ts_end.tv_nsec - perf_ts_start.tv_nsec) / 1e9;
    printf("PERF_TIME: %f\\n", perf_time);

    return passed == total ? 0 : 1;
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
