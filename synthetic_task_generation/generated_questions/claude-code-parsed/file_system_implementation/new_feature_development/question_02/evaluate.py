#!/usr/bin/env python3
"""Evaluation script for: New Feature Development Question 02"""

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
#define MAX_PATH 256
#define S_IFLNK 0120000

struct symlink_inode { uint32_t mode; uint32_t size; char target[MAX_PATH]; };

__STUDENT_CODE__

int main() {
    struct symlink_inode si;
    int passed = 0;
    int total = 11;

    /* Test 1: Basic symlink mode */
    symlink_init(&si, "/home/user/file.txt");
    if ((si.mode & S_IFLNK) == S_IFLNK) { printf("Test 1: PASS\\n"); passed++; }
    else { printf("Test 1: FAIL\\n"); }

    /* Test 2: Size matches target length */
    if (si.size == strlen("/home/user/file.txt")) { printf("Test 2: PASS\\n"); passed++; }
    else { printf("Test 2: FAIL\\n"); }

    /* Test 3: Basic symlink read */
    char buf[256];
    int len = symlink_read(&si, buf, 256);
    if (len > 0 && strcmp(buf, "/home/user/file.txt") == 0) { printf("Test 3: PASS\\n"); passed++; }
    else { printf("Test 3: FAIL\\n"); }

    /* Test 4: Edge case - small buffer (boundary condition) */
    char small_buf[10];
    len = symlink_read(&si, small_buf, 10);
    if (len <= 9 && len > 0) { printf("Test 4: PASS\\n"); passed++; }
    else { printf("Test 4: FAIL\\n"); }

    /* Test 5: Edge case - empty target */
    struct symlink_inode si_empty;
    symlink_init(&si_empty, "");
    if (si_empty.size == 0) { printf("Test 5: PASS\\n"); passed++; }
    else { printf("Test 5: FAIL\\n"); }

    /* Test 6: Edge case - target at MAX_PATH boundary */
    char long_target[MAX_PATH];
    memset(long_target, 'a', MAX_PATH - 1);
    long_target[MAX_PATH - 1] = '\\0';
    struct symlink_inode si_long;
    symlink_init(&si_long, long_target);
    if (si_long.size == MAX_PATH - 1 && strlen(si_long.target) == MAX_PATH - 1) { printf("Test 6: PASS\\n"); passed++; }
    else { printf("Test 6: FAIL\\n"); }

    /* Test 7: Stress test - create 500 symlinks with varying targets */
    struct symlink_inode stress_links[50];
    int stress_ok = 1;
    for (int i = 0; i < 500; i++) {
        int idx = i % 50;
        char target[MAX_PATH];
        snprintf(target, MAX_PATH, "/deep/path/level%d/dir%d/file%d.txt", i % 10, i % 20, i);
        symlink_init(&stress_links[idx], target);
        if (stress_links[idx].size != strlen(target)) stress_ok = 0;
        char verify[MAX_PATH];
        int vlen = symlink_read(&stress_links[idx], verify, MAX_PATH);
        if (vlen != (int)strlen(target) || strcmp(verify, target) != 0) stress_ok = 0;
    }
    if (stress_ok) { printf("Test 7: PASS\\n"); passed++; }
    else { printf("Test 7: FAIL\\n"); }

    /* Test 8: Deep nested path (very long path components) */
    char deep_path[MAX_PATH];
    int pos = 0;
    for (int i = 0; i < 20 && pos < MAX_PATH - 12; i++) {
        pos += snprintf(deep_path + pos, MAX_PATH - pos, "/level%d", i);
    }
    struct symlink_inode si_deep;
    symlink_init(&si_deep, deep_path);
    char deep_verify[MAX_PATH];
    len = symlink_read(&si_deep, deep_verify, MAX_PATH);
    if (len == (int)strlen(deep_path) && strcmp(deep_verify, deep_path) == 0) { printf("Test 8: PASS\\n"); passed++; }
    else { printf("Test 8: FAIL\\n"); }

    /* Test 9: Special characters in path */
    struct symlink_inode si_special;
    symlink_init(&si_special, "/path/with spaces/and-dashes/file_name.ext");
    char special_buf[MAX_PATH];
    len = symlink_read(&si_special, special_buf, MAX_PATH);
    if (len > 0 && strcmp(special_buf, "/path/with spaces/and-dashes/file_name.ext") == 0) { printf("Test 9: PASS\\n"); passed++; }
    else { printf("Test 9: FAIL\\n"); }

    /* Test 10: Buffer exactly target size + 1 */
    struct symlink_inode si_exact;
    symlink_init(&si_exact, "/exact");
    char exact_buf[7];  /* strlen("/exact") + 1 */
    len = symlink_read(&si_exact, exact_buf, 7);
    if (len == 6 && strcmp(exact_buf, "/exact") == 0) { printf("Test 10: PASS\\n"); passed++; }
    else { printf("Test 10: FAIL\\n"); }

    /* Test 11: Overwrite same symlink 100 times, verify final state */
    struct symlink_inode si_overwrite;
    for (int i = 0; i < 100; i++) {
        char target[64];
        snprintf(target, 64, "/target/v%d", i);
        symlink_init(&si_overwrite, target);
    }
    char final_buf[MAX_PATH];
    len = symlink_read(&si_overwrite, final_buf, MAX_PATH);
    if (len == 11 && strcmp(final_buf, "/target/v99") == 0 && si_overwrite.size == 11) { printf("Test 11: PASS\\n"); passed++; }
    else { printf("Test 11: FAIL\\n"); }

    printf("Score: %d/%d\\n", passed, total);

    /* Performance measurement */
    struct timespec perf_ts_start, perf_ts_end;
        clock_gettime(CLOCK_MONOTONIC, &perf_ts_start);
    for (int perf_i = 0; perf_i < 30000; perf_i++) {
        struct symlink_inode perf_si;
        char perf_target[64];
        snprintf(perf_target, 64, "/perf/path%d/file.txt", perf_i % 100);
        symlink_init(&perf_si, perf_target);
        symlink_read(&perf_si, buf, 256);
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
