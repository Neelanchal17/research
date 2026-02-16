#!/usr/bin/env python3
"""Evaluation script for: New Feature Development Question 03"""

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
#define MAX_USERS 100

struct quota_info { uint32_t uid; uint64_t block_limit; uint64_t block_used; uint32_t inode_limit; uint32_t inode_used; };
struct quota_table { struct quota_info users[MAX_USERS]; int count; };

__STUDENT_CODE__

int main() {
    struct quota_table qt;
    int passed = 0;
    int total = 11;

    /* Test 1: Basic quota set */
    quota_init(&qt);
    int ret = quota_set(&qt, 1000, 1000, 100);
    if (ret == 0 && qt.count == 1) { printf("Test 1: PASS\\n"); passed++; }
    else { printf("Test 1: FAIL\\n"); }

    /* Test 2: Check quota within limit */
    if (quota_check_block(&qt, 1000, 500)) { printf("Test 2: PASS\\n"); passed++; }
    else { printf("Test 2: FAIL\\n"); }

    /* Test 3: Check quota at limit */
    quota_update(&qt, 1000, 999, 99);
    if (!quota_check_block(&qt, 1000, 5)) { printf("Test 3: PASS\\n"); passed++; }
    else { printf("Test 3: FAIL\\n"); }

    /* Test 4: Edge case - check quota for non-existent user (should allow) */
    if (quota_check_block(&qt, 9999, 1000000)) { printf("Test 4: PASS\\n"); passed++; }
    else { printf("Test 4: FAIL\\n"); }

    /* Test 5: Edge case - fill quota table to MAX_USERS limit */
    struct quota_table qt2;
    quota_init(&qt2);
    int i;
    for (i = 0; i < MAX_USERS; i++) {
        ret = quota_set(&qt2, i + 1, 1000, 100);
    }
    /* Try to add one more user beyond limit */
    ret = quota_set(&qt2, MAX_USERS + 100, 1000, 100);
    if (ret == -1) { printf("Test 5: PASS\\n"); passed++; }
    else { printf("Test 5: FAIL\\n"); }

    /* Test 6: Edge case - update quota for existing user (should update, not add new) */
    quota_set(&qt, 1000, 2000, 200);  /* Update existing user's quota */
    if (qt.count == 1) { printf("Test 6: PASS\\n"); passed++; }
    else { printf("Test 6: FAIL\\n"); }

    /* Test 7: Stress test - 500 quota operations (set, check, update) */
    struct quota_table qt_stress;
    quota_init(&qt_stress);
    int stress_ok = 1;
    for (int op = 0; op < 500; op++) {
        uint32_t uid = (op % 50) + 1;
        uint64_t limit = 1000 + (op * 10);
        quota_set(&qt_stress, uid, limit, limit / 10);
        quota_update(&qt_stress, uid, op % limit, (op % limit) / 10);
        if (!quota_check_block(&qt_stress, uid, 1)) {
            /* Should still have room since we update to op % limit */
        }
    }
    if (qt_stress.count == 50) { printf("Test 7: PASS\\n"); passed++; }
    else { printf("Test 7: FAIL (count=%d)\\n", qt_stress.count); }

    /* Test 8: Boundary - exactly at limit should pass, one over should fail */
    struct quota_table qt_boundary;
    quota_init(&qt_boundary);
    quota_set(&qt_boundary, 5000, 1000, 100);
    quota_update(&qt_boundary, 5000, 999, 50);
    int at_limit = quota_check_block(&qt_boundary, 5000, 1);  /* 999 + 1 = 1000, should pass */
    int over_limit = quota_check_block(&qt_boundary, 5000, 2);  /* 999 + 2 = 1001, should fail */
    if (at_limit && !over_limit) { printf("Test 8: PASS\\n"); passed++; }
    else { printf("Test 8: FAIL\\n"); }

    /* Test 9: Large values - near uint64 max */
    struct quota_table qt_large;
    quota_init(&qt_large);
    uint64_t large_limit = 0xFFFFFFFFFFFF0000ULL;
    quota_set(&qt_large, 9000, large_limit, 1000);
    quota_update(&qt_large, 9000, large_limit - 100, 500);
    int large_ok = quota_check_block(&qt_large, 9000, 50);
    int large_fail = quota_check_block(&qt_large, 9000, 200);
    if (large_ok && !large_fail) { printf("Test 9: PASS\\n"); passed++; }
    else { printf("Test 9: FAIL\\n"); }

    /* Test 10: Multiple users with interleaved operations */
    struct quota_table qt_multi;
    quota_init(&qt_multi);
    for (int u = 0; u < 20; u++) {
        quota_set(&qt_multi, 2000 + u, 500 + u * 100, 50 + u * 10);
    }
    int multi_ok = 1;
    for (int u = 0; u < 20; u++) {
        uint64_t expected_limit = 500 + u * 100;
        quota_update(&qt_multi, 2000 + u, expected_limit / 2, (50 + u * 10) / 2);
        if (!quota_check_block(&qt_multi, 2000 + u, expected_limit / 2 - 1)) multi_ok = 0;
        if (quota_check_block(&qt_multi, 2000 + u, expected_limit / 2 + 10)) multi_ok = 0;
    }
    if (multi_ok && qt_multi.count == 20) { printf("Test 10: PASS\\n"); passed++; }
    else { printf("Test 10: FAIL\\n"); }

    /* Test 11: Lookup efficiency - access same user 200 times */
    struct quota_table qt_lookup;
    quota_init(&qt_lookup);
    for (int u = 0; u < MAX_USERS; u++) {
        quota_set(&qt_lookup, 3000 + u, 10000, 1000);
    }
    int lookup_ok = 1;
    for (int iter = 0; iter < 200; iter++) {
        uint32_t target_uid = 3000 + (iter % MAX_USERS);
        if (!quota_check_block(&qt_lookup, target_uid, 5000)) lookup_ok = 0;
        quota_update(&qt_lookup, target_uid, iter % 5000, iter % 500);
    }
    if (lookup_ok) { printf("Test 11: PASS\\n"); passed++; }
    else { printf("Test 11: FAIL\\n"); }

    printf("Score: %d/%d\\n", passed, total);

    /* Performance measurement */
    struct timespec perf_ts_start, perf_ts_end;
    volatile int perf_result = 0;
    clock_gettime(CLOCK_MONOTONIC, &perf_ts_start);
    for (int perf_i = 0; perf_i < 20000; perf_i++) {
        struct quota_table perf_qt;
        quota_init(&perf_qt);
        for (int j = 0; j < 20; j++) {
            perf_result += quota_set(&perf_qt, j + 1, 1000 + j, 100 + j);
            perf_result += quota_check_block(&perf_qt, j + 1, 500);
            quota_update(&perf_qt, j + 1, 400, 40);
        }
    }
    clock_gettime(CLOCK_MONOTONIC, &perf_ts_end);
    double perf_time = (perf_ts_end.tv_sec - perf_ts_start.tv_sec) + (perf_ts_end.tv_nsec - perf_ts_start.tv_nsec) / 1e9;
    printf("PERF_TIME: %f\\n", perf_time);
    (void)perf_result;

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
