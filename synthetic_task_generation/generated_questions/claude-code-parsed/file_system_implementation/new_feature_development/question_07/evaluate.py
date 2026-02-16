#!/usr/bin/env python3
"""Evaluation script for: New Feature Development Question 07"""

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
#include <time.h>
#include <stdint.h>
#include <stdbool.h>
#include <string.h>


/* Kernel-style types */
typedef uint8_t u8;
typedef uint16_t u16;
typedef uint32_t u32;
typedef uint64_t u64;
typedef int8_t s8;
typedef int16_t s16;
typedef int32_t s32;
typedef int64_t s64;
#define MAX_ACL_ENTRIES 16
#define PERM_READ 0x04
#define PERM_WRITE 0x02
#define PERM_EXEC 0x01

typedef enum {
    ACL_USER,
    ACL_GROUP,
    ACL_OTHER
} ACLType;

struct acl_entry {
    ACLType type;
    uint32_t id;
    uint8_t perms;
    bool valid;
};

struct file_acl {
    struct acl_entry entries[MAX_ACL_ENTRIES];
    int count;
    uint8_t default_perms;
};

__STUDENT_CODE__

int main() {
    struct file_acl acl;
    int passed = 0;
    int total = 9;

    acl_init(&acl);

    /* Test 1: Add user permission */
    acl_add(&acl, ACL_USER, 1000, PERM_READ | PERM_WRITE);
    if (acl_get_perms(&acl, ACL_USER, 1000) == (PERM_READ | PERM_WRITE)) {
        printf("Test 1 (add user): PASS\\n"); passed++;
    } else { printf("Test 1 (add user): FAIL\\n"); }

    /* Test 2: Check permission */
    if (acl_check(&acl, 1000, 0, PERM_READ)) {
        printf("Test 2 (check read): PASS\\n"); passed++;
    } else { printf("Test 2 (check read): FAIL\\n"); }

    /* Test 3: Deny permission */
    if (!acl_check(&acl, 1000, 0, PERM_EXEC)) {
        printf("Test 3 (deny exec): PASS\\n"); passed++;
    } else { printf("Test 3 (deny exec): FAIL\\n"); }

    /* Test 4: Remove ACL entry */
    acl_remove(&acl, ACL_USER, 1000);
    if (acl_get_perms(&acl, ACL_USER, 1000) < 0) {
        printf("Test 4 (remove): PASS\\n"); passed++;
    } else { printf("Test 4 (remove): FAIL\\n"); }

    /* Test 5: Stress - 500 ACL operations on single type */
    struct file_acl acl_stress;
    acl_init(&acl_stress);
    int stress_ok = 1;
    for (int i = 0; i < 500; i++) {
        /* Reset every 16 operations to avoid table full */
        if (i % 16 == 0) acl_init(&acl_stress);
        uint32_t id = (i % MAX_ACL_ENTRIES) + 1000;
        uint8_t perms = (i % 7) + 1;
        acl_add(&acl_stress, ACL_USER, id, perms);
        int got = acl_get_perms(&acl_stress, ACL_USER, id);
        if (got != perms) stress_ok = 0;
    }
    if (stress_ok) { printf("Test 5 (stress): PASS\\n"); passed++; }
    else { printf("Test 5 (stress): FAIL\\n"); }

    /* Test 6: Fill ACL table to capacity */
    struct file_acl acl_full;
    acl_init(&acl_full);
    int full_ok = 1;
    for (int i = 0; i < MAX_ACL_ENTRIES; i++) {
        int ret = acl_add(&acl_full, ACL_USER, 2000 + i, PERM_READ);
        if (ret != 0) full_ok = 0;
    }
    /* Should fail - table full */
    int ret = acl_add(&acl_full, ACL_USER, 9999, PERM_READ);
    if (ret == 0) full_ok = 0;
    if (full_ok && acl_full.count == MAX_ACL_ENTRIES) { printf("Test 6 (capacity): PASS\\n"); passed++; }
    else { printf("Test 6 (capacity): FAIL\\n"); }

    /* Test 7: Update existing entry (should not add new) */
    struct file_acl acl_upd;
    acl_init(&acl_upd);
    acl_add(&acl_upd, ACL_USER, 5000, PERM_READ);
    acl_add(&acl_upd, ACL_USER, 5000, PERM_READ | PERM_WRITE | PERM_EXEC);
    if (acl_upd.count == 1 && acl_get_perms(&acl_upd, ACL_USER, 5000) == (PERM_READ | PERM_WRITE | PERM_EXEC)) {
        printf("Test 7 (update): PASS\\n"); passed++;
    } else { printf("Test 7 (update): FAIL\\n"); }

    /* Test 8: All permission combinations */
    struct file_acl acl_combo;
    acl_init(&acl_combo);
    int combo_ok = 1;
    for (int p = 0; p <= 7; p++) {
        acl_add(&acl_combo, ACL_USER, 6000 + p, p);
        if (acl_get_perms(&acl_combo, ACL_USER, 6000 + p) != p) combo_ok = 0;
        /* Check individual bits */
        if (p & PERM_READ) {
            if (!acl_check(&acl_combo, 6000 + p, 0, PERM_READ)) combo_ok = 0;
        } else {
            if (acl_check(&acl_combo, 6000 + p, 0, PERM_READ)) combo_ok = 0;
        }
    }
    if (combo_ok) { printf("Test 8 (combos): PASS\\n"); passed++; }
    else { printf("Test 8 (combos): FAIL\\n"); }

    /* Test 9: Remove and re-add (slot reuse) */
    struct file_acl acl_reuse;
    acl_init(&acl_reuse);
    for (int i = 0; i < MAX_ACL_ENTRIES; i++) {
        acl_add(&acl_reuse, ACL_USER, 7000 + i, PERM_READ);
    }
    for (int i = 0; i < MAX_ACL_ENTRIES; i++) {
        acl_remove(&acl_reuse, ACL_USER, 7000 + i);
    }
    int reuse_ok = (acl_reuse.count == 0);
    for (int i = 0; i < MAX_ACL_ENTRIES && reuse_ok; i++) {
        if (acl_add(&acl_reuse, ACL_GROUP, 8000 + i, PERM_WRITE) != 0) reuse_ok = 0;
    }
    if (reuse_ok && acl_reuse.count == MAX_ACL_ENTRIES) { printf("Test 9 (reuse): PASS\\n"); passed++; }
    else { printf("Test 9 (reuse): FAIL\\n"); }

    printf("Score: %d/%d\\n", passed, total);

    /* Performance measurement */
    struct timespec perf_ts_start, perf_ts_end;
        clock_gettime(CLOCK_MONOTONIC, &perf_ts_start);
    for (int perf_i = 0; perf_i < 5000; perf_i++) {
        struct file_acl perf_acl;
        acl_init(&perf_acl);
        for (int j = 0; j < MAX_ACL_ENTRIES; j++) {
            acl_add(&perf_acl, ACL_USER, 1000 + j, PERM_READ | PERM_WRITE);
        }
        for (int j = 0; j < MAX_ACL_ENTRIES; j++) {
            acl_check(&perf_acl, 1000 + j, 0, PERM_READ);
            acl_get_perms(&perf_acl, ACL_USER, 1000 + j);
        }
        for (int j = 0; j < MAX_ACL_ENTRIES / 2; j++) {
            acl_remove(&perf_acl, ACL_USER, 1000 + j);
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
