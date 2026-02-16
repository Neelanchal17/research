#!/usr/bin/env python3
"""Evaluation script for: New Feature Development Question 04"""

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
#define MAX_XATTRS 16
#define MAX_NAME_LEN 64
#define MAX_VALUE_LEN 256

struct xattr {
    char name[MAX_NAME_LEN];
    char value[MAX_VALUE_LEN];
    int value_len;
    bool valid;
};

struct xattr_table {
    struct xattr attrs[MAX_XATTRS];
    int count;
};

__STUDENT_CODE__

int main() {
    struct xattr_table xt;
    char buf[256];
    int passed = 0;
    int total = 12;

    /* Test 1: Basic set/get */
    xattr_init(&xt);
    xattr_set(&xt, "user.author", "John", 4);
    int len = xattr_get(&xt, "user.author", buf, sizeof(buf));
    if (len == 4 && memcmp(buf, "John", 4) == 0) {
        printf("Test 1 (set/get): PASS\\n"); passed++;
    } else { printf("Test 1 (set/get): FAIL\\n"); }

    /* Test 2: Multiple attributes */
    xattr_set(&xt, "user.version", "1.0", 3);
    xattr_set(&xt, "user.date", "2024", 4);
    if (xt.count == 3) {
        printf("Test 2 (multiple): PASS\\n"); passed++;
    } else { printf("Test 2 (multiple): FAIL\\n"); }

    /* Test 3: Remove attribute */
    xattr_remove(&xt, "user.version");
    len = xattr_get(&xt, "user.version", buf, sizeof(buf));
    if (len < 0 && xt.count == 2) {
        printf("Test 3 (remove): PASS\\n"); passed++;
    } else { printf("Test 3 (remove): FAIL\\n"); }

    /* Test 4: List attributes */
    len = xattr_list(&xt, buf, sizeof(buf));
    if (len > 0 && strstr(buf, "user.author") != NULL) {
        printf("Test 4 (list): PASS\\n"); passed++;
    } else { printf("Test 4 (list): FAIL\\n"); }

    /* Test 5: Edge case - get non-existent attribute */
    len = xattr_get(&xt, "user.nonexistent", buf, sizeof(buf));
    if (len < 0) {
        printf("Test 5 (get nonexistent): PASS\\n"); passed++;
    } else { printf("Test 5 (get nonexistent): FAIL\\n"); }

    /* Test 6: Edge case - fill table to MAX_XATTRS limit */
    struct xattr_table xt2;
    xattr_init(&xt2);
    char name[MAX_NAME_LEN];
    for (int i = 0; i < MAX_XATTRS; i++) {
        snprintf(name, MAX_NAME_LEN, "user.attr%d", i);
        xattr_set(&xt2, name, "val", 3);
    }
    /* Try to add one more beyond limit */
    int ret = xattr_set(&xt2, "user.overflow", "data", 4);
    if (ret == -1) {
        printf("Test 6 (overflow): PASS\\n"); passed++;
    } else { printf("Test 6 (overflow): FAIL\\n"); }

    /* Test 7: Edge case - update existing attribute (should not increase count) */
    xattr_set(&xt, "user.author", "Jane", 4);
    len = xattr_get(&xt, "user.author", buf, sizeof(buf));
    if (xt.count == 2 && len == 4 && memcmp(buf, "Jane", 4) == 0) {
        printf("Test 7 (update): PASS\\n"); passed++;
    } else { printf("Test 7 (update): FAIL\\n"); }

    /* Test 8: Stress test - 500 operations (set, get, remove, list) */
    struct xattr_table xt_stress;
    xattr_init(&xt_stress);
    int stress_ok = 1;
    for (int op = 0; op < 500; op++) {
        char attr_name[MAX_NAME_LEN];
        char attr_val[32];
        int attr_idx = op % MAX_XATTRS;
        snprintf(attr_name, MAX_NAME_LEN, "user.stress%d", attr_idx);
        snprintf(attr_val, 32, "val%d", op);
        xattr_set(&xt_stress, attr_name, attr_val, strlen(attr_val));
        char verify[256];
        int vlen = xattr_get(&xt_stress, attr_name, verify, 256);
        if (vlen != (int)strlen(attr_val)) stress_ok = 0;
        if (op % 50 == 49) {
            char list_buf[1024];
            xattr_list(&xt_stress, list_buf, 1024);
        }
    }
    if (stress_ok && xt_stress.count == MAX_XATTRS) { printf("Test 8 (stress): PASS\\n"); passed++; }
    else { printf("Test 8 (stress): FAIL\\n"); }

    /* Test 9: Binary data with embedded nulls */
    struct xattr_table xt_bin;
    xattr_init(&xt_bin);
    char binary[16] = {0x00, 0x01, 0xFF, 0x00, 0xAB, 0xCD, 0x00, 0xEF, 0x12, 0x34, 0x00, 0x56, 0x78, 0x9A, 0xBC, 0xDE};
    xattr_set(&xt_bin, "user.binary", binary, 16);
    char bin_buf[256];
    len = xattr_get(&xt_bin, "user.binary", bin_buf, 256);
    int bin_ok = (len == 16);
    for (int i = 0; i < 16 && bin_ok; i++) {
        if (bin_buf[i] != binary[i]) bin_ok = 0;
    }
    if (bin_ok) { printf("Test 9 (binary): PASS\\n"); passed++; }
    else { printf("Test 9 (binary): FAIL\\n"); }

    /* Test 10: Fill, remove all, refill - test slot reuse */
    struct xattr_table xt_reuse;
    xattr_init(&xt_reuse);
    for (int i = 0; i < MAX_XATTRS; i++) {
        char n[MAX_NAME_LEN];
        snprintf(n, MAX_NAME_LEN, "user.fill%d", i);
        xattr_set(&xt_reuse, n, "data", 4);
    }
    for (int i = 0; i < MAX_XATTRS; i++) {
        char n[MAX_NAME_LEN];
        snprintf(n, MAX_NAME_LEN, "user.fill%d", i);
        xattr_remove(&xt_reuse, n);
    }
    if (xt_reuse.count != 0) { printf("Test 10 (reuse): FAIL - count not 0\\n"); }
    else {
        int refill_ok = 1;
        for (int i = 0; i < MAX_XATTRS; i++) {
            char n[MAX_NAME_LEN];
            snprintf(n, MAX_NAME_LEN, "user.refill%d", i);
            if (xattr_set(&xt_reuse, n, "new", 3) != 0) refill_ok = 0;
        }
        if (refill_ok && xt_reuse.count == MAX_XATTRS) { printf("Test 10 (reuse): PASS\\n"); passed++; }
        else { printf("Test 10 (reuse): FAIL\\n"); }
    }

    /* Test 11: Max length name and value */
    struct xattr_table xt_max;
    xattr_init(&xt_max);
    char max_name[MAX_NAME_LEN];
    char max_val[MAX_VALUE_LEN];
    memset(max_name, 'x', MAX_NAME_LEN - 1);
    max_name[MAX_NAME_LEN - 1] = '\\0';
    memset(max_val, 'y', MAX_VALUE_LEN - 1);
    xattr_set(&xt_max, max_name, max_val, MAX_VALUE_LEN - 1);
    len = xattr_get(&xt_max, max_name, buf, sizeof(buf));
    if (len == MAX_VALUE_LEN - 1) { printf("Test 11 (max len): PASS\\n"); passed++; }
    else { printf("Test 11 (max len): FAIL\\n"); }

    /* Test 12: Remove non-existent, then remove same twice */
    struct xattr_table xt_rm;
    xattr_init(&xt_rm);
    xattr_set(&xt_rm, "user.toremove", "val", 3);
    int rm1 = xattr_remove(&xt_rm, "user.toremove");
    int rm2 = xattr_remove(&xt_rm, "user.toremove");  /* Already removed */
    int rm3 = xattr_remove(&xt_rm, "user.never_existed");
    if (rm1 == 0 && rm2 == -1 && rm3 == -1 && xt_rm.count == 0) { printf("Test 12 (remove checks): PASS\\n"); passed++; }
    else { printf("Test 12 (remove checks): FAIL\\n"); }

    printf("Score: %d/%d\\n", passed, total);

    /* Performance measurement */
    struct timespec perf_ts_start, perf_ts_end;
        clock_gettime(CLOCK_MONOTONIC, &perf_ts_start);
    for (int perf_i = 0; perf_i < 20000; perf_i++) {
        struct xattr_table perf_xt;
        xattr_init(&perf_xt);
        for (int j = 0; j < 10; j++) {
            char pname[MAX_NAME_LEN], pval[32];
            snprintf(pname, MAX_NAME_LEN, "user.perf%d", j);
            snprintf(pval, 32, "val%d", j);
            xattr_set(&perf_xt, pname, pval, strlen(pval));
            xattr_get(&perf_xt, pname, buf, 256);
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
