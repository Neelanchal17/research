#!/usr/bin/env python3
"""Evaluation script for: New Feature Development Question 10"""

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
#define MAX_VERSIONS 5
#define MAX_FILES 16
#define DATA_SIZE 64

struct file_version {
    uint8_t data[DATA_SIZE];
    uint32_t size;
    uint32_t timestamp;
    bool valid;
};

struct versioned_file {
    struct file_version versions[MAX_VERSIONS];
    int version_count;
    int current_version;
};

__STUDENT_CODE__

int main() {
    struct versioned_file vf;
    uint8_t buf[DATA_SIZE];
    int passed = 0;
    int total = 9;

    version_init(&vf);

    /* Test 1: Save first version */
    version_save(&vf, "Version 1", 9, 1000);
    if (version_count(&vf) == 1 && version_get_current(&vf) == 0) {
        printf("Test 1 (first version): PASS\\n"); passed++;
    } else { printf("Test 1 (first version): FAIL\\n"); }

    /* Test 2: Save multiple versions */
    version_save(&vf, "Version 2", 9, 2000);
    version_save(&vf, "Version 3", 9, 3000);
    if (version_count(&vf) == 3) {
        printf("Test 2 (multi version): PASS\\n"); passed++;
    } else { printf("Test 2 (multi version): FAIL\\n"); }

    /* Test 3: Restore old version */
    int len = version_restore(&vf, 0, buf, sizeof(buf));
    if (len == 9 && memcmp(buf, "Version 1", 9) == 0) {
        printf("Test 3 (restore): PASS\\n"); passed++;
    } else { printf("Test 3 (restore): FAIL\\n"); }

    /* Test 4: Current version is latest */
    len = version_restore(&vf, version_get_current(&vf), buf, sizeof(buf));
    if (memcmp(buf, "Version 3", 9) == 0) {
        printf("Test 4 (current): PASS\\n"); passed++;
    } else { printf("Test 4 (current): FAIL\\n"); }

    /* Test 5: Stress - 100 version saves (tests overflow handling) */
    struct versioned_file vf_stress;
    version_init(&vf_stress);
    int stress_ok = 1;
    for (int i = 0; i < 100; i++) {
        char data[32];
        snprintf(data, 32, "Stress%d", i);
        version_save(&vf_stress, data, strlen(data), 1000 + i);
    }
    /* Should have at most MAX_VERSIONS versions */
    if (version_count(&vf_stress) <= MAX_VERSIONS && version_count(&vf_stress) > 0) {
        printf("Test 5 (stress): PASS\\n"); passed++;
    } else { printf("Test 5 (stress): FAIL\\n"); }

    /* Test 6: Restore invalid version should fail */
    int ret = version_restore(&vf, -1, buf, sizeof(buf));
    int ret2 = version_restore(&vf, 100, buf, sizeof(buf));
    if (ret == -1 && ret2 == -1) {
        printf("Test 6 (invalid restore): PASS\\n"); passed++;
    } else { printf("Test 6 (invalid restore): FAIL\\n"); }

    /* Test 7: Binary data with nulls */
    struct versioned_file vf_bin;
    version_init(&vf_bin);
    char binary[16] = {0x00, 0x01, 0xFF, 0x00, 0xAB, 0xCD, 0x00, 0xEF, 0x12, 0x34, 0x00, 0x56, 0x78, 0x9A, 0xBC, 0xDE};
    version_save(&vf_bin, binary, 16, 5000);
    char bin_buf[DATA_SIZE];
    len = version_restore(&vf_bin, 0, bin_buf, DATA_SIZE);
    int bin_ok = (len == 16);
    for (int i = 0; i < 16 && bin_ok; i++) {
        if (bin_buf[i] != binary[i]) bin_ok = 0;
    }
    if (bin_ok) { printf("Test 7 (binary): PASS\\n"); passed++; }
    else { printf("Test 7 (binary): FAIL\\n"); }

    /* Test 8: Fill to MAX_VERSIONS and verify oldest gets removed */
    struct versioned_file vf_overflow;
    version_init(&vf_overflow);
    for (int i = 0; i < MAX_VERSIONS + 2; i++) {
        char data[32];
        snprintf(data, 32, "Ver%d", i);
        version_save(&vf_overflow, data, strlen(data), 1000 + i);
    }
    /* Should have exactly MAX_VERSIONS */
    if (version_count(&vf_overflow) == MAX_VERSIONS) {
        printf("Test 8 (overflow): PASS\\n"); passed++;
    } else { printf("Test 8 (overflow): FAIL (count=%d)\\n", version_count(&vf_overflow)); }

    /* Test 9: Max data size */
    struct versioned_file vf_max;
    version_init(&vf_max);
    char max_data[DATA_SIZE];
    memset(max_data, 'X', DATA_SIZE);
    version_save(&vf_max, max_data, DATA_SIZE, 9999);
    char max_buf[DATA_SIZE];
    len = version_restore(&vf_max, 0, max_buf, DATA_SIZE);
    if (len == DATA_SIZE && memcmp(max_buf, max_data, DATA_SIZE) == 0) {
        printf("Test 9 (max size): PASS\\n"); passed++;
    } else { printf("Test 9 (max size): FAIL\\n"); }

    printf("Score: %d/%d\\n", passed, total);

    /* Performance measurement */
    struct timespec perf_ts_start, perf_ts_end;
        clock_gettime(CLOCK_MONOTONIC, &perf_ts_start);
    for (int perf_i = 0; perf_i < 5000; perf_i++) {
        struct versioned_file perf_vf;
        version_init(&perf_vf);
        for (int j = 0; j < MAX_VERSIONS + 2; j++) {
            char pdata[32];
            snprintf(pdata, 32, "version%d_%d", perf_i % 100, j);
            version_save(&perf_vf, pdata, strlen(pdata), 1000 + j);
        }
        char pbuf[DATA_SIZE];
        for (int j = 0; j < MAX_VERSIONS; j++) {
            version_restore(&perf_vf, j, pbuf, DATA_SIZE);
        }
        version_count(&perf_vf);
        version_get_current(&perf_vf);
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
