#!/usr/bin/env python3
"""Evaluation script for: New Feature Development Question 05"""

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
#define MAX_INODES 64
#define MAX_PATH 128
#define MAX_SYMLINK_DEPTH 8

struct inode {
    bool is_symlink;
    char link_target[MAX_PATH];
    uint32_t size;
};

struct symlink_fs {
    struct inode inodes[MAX_INODES];
    int inode_count;
};

__STUDENT_CODE__

int main() {
    struct symlink_fs fs;
    char buf[MAX_PATH];
    int passed = 0;
    int total = 9;

    symlink_init(&fs);
    symlink_create(&fs, 10, "/home/user/file.txt");

    if (symlink_is_link(&fs, 10)) {
        printf("Test 1 (create symlink): PASS\\n"); passed++;
    } else { printf("Test 1 (create symlink): FAIL\\n"); }

    int len = symlink_readlink(&fs, 10, buf, sizeof(buf));
    if (len > 0 && strcmp(buf, "/home/user/file.txt") == 0) {
        printf("Test 2 (readlink): PASS\\n"); passed++;
    } else { printf("Test 2 (readlink): FAIL\\n"); }

    if (!symlink_is_link(&fs, 5)) {
        printf("Test 3 (not symlink): PASS\\n"); passed++;
    } else { printf("Test 3 (not symlink): FAIL\\n"); }

    symlink_create(&fs, 20, "/other/path");
    len = symlink_readlink(&fs, 20, buf, sizeof(buf));
    if (strcmp(buf, "/other/path") == 0) {
        printf("Test 4 (second symlink): PASS\\n"); passed++;
    } else { printf("Test 4 (second symlink): FAIL\\n"); }

    /* Test 5: Stress - create 500 symlinks across 64 inodes */
    struct symlink_fs fs_stress;
    symlink_init(&fs_stress);
    int stress_ok = 1;
    for (int i = 0; i < 500; i++) {
        int inode_idx = i % MAX_INODES;
        char target[MAX_PATH];
        snprintf(target, MAX_PATH, "/stress/path%d/file%d", i % 20, i);
        symlink_create(&fs_stress, inode_idx, target);
        char verify[MAX_PATH];
        int vlen = symlink_readlink(&fs_stress, inode_idx, verify, MAX_PATH);
        if (vlen != (int)strlen(target) || strcmp(verify, target) != 0) stress_ok = 0;
        if (!symlink_is_link(&fs_stress, inode_idx)) stress_ok = 0;
    }
    if (stress_ok) { printf("Test 5 (stress): PASS\\n"); passed++; }
    else { printf("Test 5 (stress): FAIL\\n"); }

    /* Test 6: Max path length */
    struct symlink_fs fs_max;
    symlink_init(&fs_max);
    char max_target[MAX_PATH];
    memset(max_target, 'x', MAX_PATH - 1);
    max_target[MAX_PATH - 1] = '\\0';
    symlink_create(&fs_max, 0, max_target);
    len = symlink_readlink(&fs_max, 0, buf, MAX_PATH);
    if (len == MAX_PATH - 1) { printf("Test 6 (max path): PASS\\n"); passed++; }
    else { printf("Test 6 (max path): FAIL\\n"); }

    /* Test 7: Boundary inode - first and last */
    struct symlink_fs fs_bound;
    symlink_init(&fs_bound);
    symlink_create(&fs_bound, 0, "/first");
    symlink_create(&fs_bound, MAX_INODES - 1, "/last");
    char buf0[MAX_PATH], buf63[MAX_PATH];
    int len0 = symlink_readlink(&fs_bound, 0, buf0, MAX_PATH);
    int len63 = symlink_readlink(&fs_bound, MAX_INODES - 1, buf63, MAX_PATH);
    if (len0 > 0 && strcmp(buf0, "/first") == 0 && len63 > 0 && strcmp(buf63, "/last") == 0) {
        printf("Test 7 (boundary): PASS\\n"); passed++;
    } else { printf("Test 7 (boundary): FAIL\\n"); }

    /* Test 8: Overwrite symlink 100 times */
    struct symlink_fs fs_ow;
    symlink_init(&fs_ow);
    for (int i = 0; i < 100; i++) {
        char target[64];
        snprintf(target, 64, "/overwrite/v%d", i);
        symlink_create(&fs_ow, 30, target);
    }
    len = symlink_readlink(&fs_ow, 30, buf, MAX_PATH);
    if (len == 14 && strcmp(buf, "/overwrite/v99") == 0 && fs_ow.inodes[30].size == 14) {
        printf("Test 8 (overwrite): PASS\\n"); passed++;
    } else { printf("Test 8 (overwrite): FAIL\\n"); }

    /* Test 9: Out of bounds inode check */
    struct symlink_fs fs_oob;
    symlink_init(&fs_oob);
    int oob_ok = 1;
    if (symlink_is_link(&fs_oob, -1)) oob_ok = 0;
    if (symlink_is_link(&fs_oob, MAX_INODES)) oob_ok = 0;
    if (symlink_is_link(&fs_oob, MAX_INODES + 100)) oob_ok = 0;
    char oob_buf[MAX_PATH];
    if (symlink_readlink(&fs_oob, -1, oob_buf, MAX_PATH) >= 0) oob_ok = 0;
    if (symlink_readlink(&fs_oob, MAX_INODES, oob_buf, MAX_PATH) >= 0) oob_ok = 0;
    if (oob_ok) { printf("Test 9 (out of bounds): PASS\\n"); passed++; }
    else { printf("Test 9 (out of bounds): FAIL\\n"); }

    printf("Score: %d/%d\\n", passed, total);

    /* Performance measurement */
    struct timespec perf_ts_start, perf_ts_end;
        clock_gettime(CLOCK_MONOTONIC, &perf_ts_start);
    for (int perf_i = 0; perf_i < 30000; perf_i++) {
        struct symlink_fs perf_fs;
        symlink_init(&perf_fs);
        for (int j = 0; j < 10; j++) {
            char target[64];
            snprintf(target, 64, "/perf/path%d", j);
            symlink_create(&perf_fs, j, target);
            symlink_readlink(&perf_fs, j, buf, MAX_PATH);
            symlink_is_link(&perf_fs, j);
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
