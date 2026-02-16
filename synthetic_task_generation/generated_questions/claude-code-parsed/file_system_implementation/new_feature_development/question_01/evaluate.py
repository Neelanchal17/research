#!/usr/bin/env python3
"""Evaluation script for: New Feature Development Question 01"""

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
#define MAX_XATTR_NAME 64
#define MAX_XATTR_VALUE 256
#define MAX_XATTRS 16

struct xattr { char name[MAX_XATTR_NAME]; char value[MAX_XATTR_VALUE]; int value_len; int valid; };
struct inode_xattr { uint32_t inum; struct xattr attrs[MAX_XATTRS]; int count; };

__STUDENT_CODE__

int main() {
    struct inode_xattr ix;
    int passed = 0;
    int total = 10;

    /* Test 1: Basic initialization */
    xattr_init(&ix, 100);
    if (ix.inum == 100 && ix.count == 0) { printf("Test 1: PASS\\n"); passed++; }
    else { printf("Test 1: FAIL\\n"); }

    /* Test 2: Basic set and get */
    xattr_set(&ix, "user.author", "john", 4);
    char buf[256];
    int ret = xattr_get(&ix, "user.author", buf, 256);
    if (ret == 4) { printf("Test 2: PASS\\n"); passed++; }
    else { printf("Test 2: FAIL\\n"); }

    /* Test 3: Edge case - get non-existent attribute */
    ret = xattr_get(&ix, "user.nonexistent", buf, 256);
    if (ret == -1) { printf("Test 3: PASS\\n"); passed++; }
    else { printf("Test 3: FAIL\\n"); }

    /* Test 4: Edge case - fill up all xattr slots and verify limit */
    struct inode_xattr ix2;
    xattr_init(&ix2, 200);
    char name[MAX_XATTR_NAME];
    for (int i = 0; i < MAX_XATTRS; i++) {
        snprintf(name, MAX_XATTR_NAME, "user.attr%d", i);
        xattr_set(&ix2, name, "val", 3);
    }
    /* Try to add one more - should fail */
    ret = xattr_set(&ix2, "user.overflow", "data", 4);
    if (ret == -1) { printf("Test 4: PASS\\n"); passed++; }
    else { printf("Test 4: FAIL\\n"); }

    /* Test 5: Edge case - update existing attribute */
    xattr_set(&ix, "user.author", "jane", 4);
    ret = xattr_get(&ix, "user.author", buf, 256);
    buf[ret] = '\\0';
    if (ret == 4 && strcmp(buf, "jane") == 0) { printf("Test 5: PASS\\n"); passed++; }
    else { printf("Test 5: FAIL\\n"); }

    /* Test 6: Stress test - 500 set/get operations across multiple inodes */
    struct inode_xattr stress_inodes[10];
    int stress_ok = 1;
    for (int i = 0; i < 10; i++) {
        xattr_init(&stress_inodes[i], 1000 + i);
    }
    for (int op = 0; op < 500; op++) {
        int inode_idx = op % 10;
        int attr_idx = (op / 10) % MAX_XATTRS;
        char attr_name[MAX_XATTR_NAME];
        char attr_val[32];
        snprintf(attr_name, MAX_XATTR_NAME, "user.stress%d", attr_idx);
        snprintf(attr_val, 32, "value%d", op);
        xattr_set(&stress_inodes[inode_idx], attr_name, attr_val, strlen(attr_val));
        char verify_buf[256];
        int vret = xattr_get(&stress_inodes[inode_idx], attr_name, verify_buf, 256);
        if (vret != (int)strlen(attr_val)) stress_ok = 0;
    }
    if (stress_ok) { printf("Test 6: PASS\\n"); passed++; }
    else { printf("Test 6: FAIL\\n"); }

    /* Test 7: Binary data with null bytes in value */
    struct inode_xattr ix_bin;
    xattr_init(&ix_bin, 300);
    char binary_data[16] = {0x00, 0x01, 0x02, 0x00, 0xFF, 0xFE, 0x00, 0x00, 0x10, 0x20, 0x00, 0x30, 0x40, 0x50, 0x60, 0x70};
    xattr_set(&ix_bin, "user.binary", binary_data, 16);
    char bin_buf[256];
    ret = xattr_get(&ix_bin, "user.binary", bin_buf, 256);
    int bin_ok = (ret == 16);
    for (int i = 0; i < 16 && bin_ok; i++) {
        if (bin_buf[i] != binary_data[i]) bin_ok = 0;
    }
    if (bin_ok) { printf("Test 7: PASS\\n"); passed++; }
    else { printf("Test 7: FAIL\\n"); }

    /* Test 8: Maximum length attribute name and value */
    struct inode_xattr ix_max;
    xattr_init(&ix_max, 400);
    char max_name[MAX_XATTR_NAME];
    char max_value[MAX_XATTR_VALUE];
    memset(max_name, 'n', MAX_XATTR_NAME - 1);
    max_name[MAX_XATTR_NAME - 1] = '\\0';
    memset(max_value, 'v', MAX_XATTR_VALUE - 1);
    xattr_set(&ix_max, max_name, max_value, MAX_XATTR_VALUE - 1);
    ret = xattr_get(&ix_max, max_name, buf, 256);
    if (ret == MAX_XATTR_VALUE - 1) { printf("Test 8: PASS\\n"); passed++; }
    else { printf("Test 8: FAIL\\n"); }

    /* Test 9: Rapid update same attribute 100 times, verify final value */
    struct inode_xattr ix_rapid;
    xattr_init(&ix_rapid, 500);
    for (int i = 0; i < 100; i++) {
        char rapid_val[32];
        snprintf(rapid_val, 32, "rapid%d", i);
        xattr_set(&ix_rapid, "user.rapid", rapid_val, strlen(rapid_val));
    }
    ret = xattr_get(&ix_rapid, "user.rapid", buf, 256);
    buf[ret] = '\\0';
    if (ret == 7 && strcmp(buf, "rapid99") == 0 && ix_rapid.count == 1) { printf("Test 9: PASS\\n"); passed++; }
    else { printf("Test 9: FAIL\\n"); }

    /* Test 10: Fill, verify all, then update all with different values */
    struct inode_xattr ix_full;
    xattr_init(&ix_full, 600);
    for (int i = 0; i < MAX_XATTRS; i++) {
        char fn[MAX_XATTR_NAME], fv[32];
        snprintf(fn, MAX_XATTR_NAME, "user.full%d", i);
        snprintf(fv, 32, "orig%d", i);
        xattr_set(&ix_full, fn, fv, strlen(fv));
    }
    int full_ok = (ix_full.count == MAX_XATTRS);
    for (int i = 0; i < MAX_XATTRS; i++) {
        char fn[MAX_XATTR_NAME], fv[32];
        snprintf(fn, MAX_XATTR_NAME, "user.full%d", i);
        snprintf(fv, 32, "updated%d", i);
        xattr_set(&ix_full, fn, fv, strlen(fv));
    }
    if (ix_full.count != MAX_XATTRS) full_ok = 0;
    for (int i = 0; i < MAX_XATTRS && full_ok; i++) {
        char fn[MAX_XATTR_NAME], expected[32];
        snprintf(fn, MAX_XATTR_NAME, "user.full%d", i);
        snprintf(expected, 32, "updated%d", i);
        ret = xattr_get(&ix_full, fn, buf, 256);
        buf[ret] = '\\0';
        if (strcmp(buf, expected) != 0) full_ok = 0;
    }
    if (full_ok) { printf("Test 10: PASS\\n"); passed++; }
    else { printf("Test 10: FAIL\\n"); }

    printf("Score: %d/%d\\n", passed, total);

    /* Performance measurement */
    struct timespec perf_ts_start, perf_ts_end;
        clock_gettime(CLOCK_MONOTONIC, &perf_ts_start);
    for (int perf_i = 0; perf_i < 20000; perf_i++) {
        struct inode_xattr perf_ix;
        xattr_init(&perf_ix, perf_i);
        for (int j = 0; j < 10; j++) {
            char pname[MAX_XATTR_NAME], pval[32];
            snprintf(pname, MAX_XATTR_NAME, "user.perf%d", j);
            snprintf(pval, 32, "val%d", j);
            xattr_set(&perf_ix, pname, pval, strlen(pval));
            xattr_get(&perf_ix, pname, buf, 256);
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
