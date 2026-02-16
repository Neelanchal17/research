#!/usr/bin/env python3
"""
Evaluation script for: Performance Optimizations Question 1: Hardware CRC Acceleration
Evaluates C implementation of CRC32 with hardware acceleration support.
Uses 70% correctness + 30% performance scoring.
"""

import sys
import os
import subprocess
import tempfile
import re

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from output_structure import Response_structure


HEADER_CODE = """
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdbool.h>
#include <stdint.h>
#include <time.h>

/* CRC32 polynomial (standard Ethernet/ZIP polynomial, reflected) */
#define CRC32_POLYNOMIAL 0xEDB88320

/* Function prototypes - student must implement these */
uint32_t compute_crc32_table(const uint8_t *data, size_t len);
bool crc32_has_hardware_support(void);
uint32_t compute_crc32(const uint8_t *data, size_t len);

"""

TEST_HARNESS = """
__STUDENT_CODE__

/* Reference CRC32 for verification */
static uint32_t reference_crc32(const uint8_t *data, size_t len) {
    if (data == NULL || len == 0) return 0;

    uint32_t crc = 0xFFFFFFFF;
    for (size_t i = 0; i < len; i++) {
        crc ^= data[i];
        for (int j = 0; j < 8; j++) {
            if (crc & 1)
                crc = (crc >> 1) ^ 0xEDB88320;
            else
                crc = crc >> 1;
        }
    }
    return crc ^ 0xFFFFFFFF;
}

int main() {
    int passed = 0;
    int total = 7;

    /* Test 1: Empty/NULL handling */
    if (compute_crc32(NULL, 10) == 0 && compute_crc32_table(NULL, 10) == 0) {
        printf("Test 1 PASSED: NULL pointer handling\\n");
        passed++;
    } else {
        printf("Test 1 FAILED: NULL pointer should return 0\\n");
    }

    /* Test 2: Zero length handling */
    uint8_t dummy[1] = {0};
    if (compute_crc32(dummy, 0) == 0 && compute_crc32_table(dummy, 0) == 0) {
        printf("Test 2 PASSED: Zero length handling\\n");
        passed++;
    } else {
        printf("Test 2 FAILED: Zero length should return 0\\n");
    }

    /* Test 3: Known test vector - "123456789" */
    const char *test3 = "123456789";
    uint32_t expected3 = 0xCBF43926;  /* Standard CRC32 of "123456789" */
    uint32_t result3 = compute_crc32_table((const uint8_t *)test3, 9);
    if (result3 == expected3) {
        printf("Test 3 PASSED: CRC32 of '123456789' = 0x%08X\\n", result3);
        passed++;
    } else {
        printf("Test 3 FAILED: Expected 0x%08X, got 0x%08X\\n", expected3, result3);
    }

    /* Test 4: Single byte */
    uint8_t single = 0x00;
    uint32_t ref4 = reference_crc32(&single, 1);
    uint32_t result4 = compute_crc32_table(&single, 1);
    if (result4 == ref4) {
        printf("Test 4 PASSED: Single byte CRC32\\n");
        passed++;
    } else {
        printf("Test 4 FAILED: Expected 0x%08X, got 0x%08X\\n", ref4, result4);
    }

    /* Test 5: Longer data block */
    uint8_t block[256];
    for (int i = 0; i < 256; i++) block[i] = (uint8_t)i;
    uint32_t ref5 = reference_crc32(block, 256);
    uint32_t result5 = compute_crc32_table(block, 256);
    if (result5 == ref5) {
        printf("Test 5 PASSED: 256-byte block CRC32\\n");
        passed++;
    } else {
        printf("Test 5 FAILED: Expected 0x%08X, got 0x%08X\\n", ref5, result5);
    }

    /* Test 6: Hardware detection returns boolean */
    bool hw_support = crc32_has_hardware_support();
    printf("Test 6 PASSED: Hardware support detection returned %s\\n",
           hw_support ? "true" : "false");
    passed++;

    /* Test 7: compute_crc32 matches table implementation */
    uint32_t result7a = compute_crc32((const uint8_t *)test3, 9);
    uint32_t result7b = compute_crc32_table((const uint8_t *)test3, 9);
    if (result7a == result7b) {
        printf("Test 7 PASSED: compute_crc32 matches table implementation\\n");
        passed++;
    } else {
        printf("Test 7 FAILED: compute_crc32=0x%08X vs table=0x%08X\\n", result7a, result7b);
    }

    printf("Score: %d/%d\\n", passed, total);

    /* Performance test */
    uint8_t *perf_data = (uint8_t *)malloc(4096);
    if (perf_data) {
        for (int i = 0; i < 4096; i++) perf_data[i] = (uint8_t)(i & 0xFF);

        struct timespec perf_ts_start, perf_ts_end;
        clock_gettime(CLOCK_MONOTONIC, &perf_ts_start);
        volatile uint32_t dummy_result = 0;
        for (int iter = 0; iter < 50000; iter++) {
            dummy_result ^= compute_crc32(perf_data, 4096);
        }
        clock_gettime(CLOCK_MONOTONIC, &perf_ts_end);

        double perf_time = (perf_ts_end.tv_sec - perf_ts_start.tv_sec) + (perf_ts_end.tv_nsec - perf_ts_start.tv_nsec) / 1e9;
        printf("PERF_TIME: %f\\n", perf_time);
        free(perf_data);
    }

    return 0;
}
"""


def get_reference_code():
    """Return the reference implementation for performance comparison."""
    ref_answer_dir = os.path.join(os.path.dirname(__file__), 'ref_answer')
    sys.path.insert(0, ref_answer_dir)
    import importlib.util
    spec = importlib.util.spec_from_file_location("ref_answer", os.path.join(ref_answer_dir, "ref_answer.py"))
    ref_module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(ref_module)
    return ref_module.get_reference_answer()


def parse_perf_time(output):
    """Extract PERF_TIME value from program output."""
    match = re.search(r'PERF_TIME:\s*([0-9.]+)', output)
    if match:
        return float(match.group(1))
    return None


def evaluate_llm_response(response: Response_structure) -> tuple:
    """Evaluate the C code implementation."""

    student_code = response.code

    # Check for common issues
    if not student_code or len(student_code.strip()) < 50:
        return (False, {"error": "Code too short or empty"}, 0.0, None)

    # Remove markdown code blocks if present
    student_code = re.sub(r'```c\s*', '', student_code)
    student_code = re.sub(r'```\s*', '', student_code)

    # Remove any #include statements from student code (we provide them)
    student_code = re.sub(r'#include\s*<[^>]+>\s*\n?', '', student_code)
    student_code = re.sub(r'#include\s*"[^"]+"\s*\n?', '', student_code)

    # Build complete program
    full_program = HEADER_CODE + TEST_HARNESS.replace("__STUDENT_CODE__", student_code)

    results = {
        "compilation": False,
        "correctness_score": 0.0,
        "performance_score": 0.0,
        "tests_passed": 0,
        "tests_total": 7,
        "perf_time": None,
        "ref_perf_time": None,
        "error": None
    }

    try:
        with tempfile.TemporaryDirectory() as tmpdir:
            src_file = os.path.join(tmpdir, "test.c")
            exe_file = os.path.join(tmpdir, "test")

            with open(src_file, 'w') as f:
                f.write(full_program)

            # Compile
            compile_result = subprocess.run(
                ["gcc", "-O2", "-o", exe_file, src_file, "-lm"],
                capture_output=True,
                text=True,
                timeout=30
            )

            if compile_result.returncode != 0:
                results["error"] = f"Compilation failed: {compile_result.stderr[:500]}"
                return (False, results, 0.0, None)

            results["compilation"] = True

            # Run student code
            run_result = subprocess.run(
                [exe_file],
                capture_output=True,
                text=True,
                timeout=60
            )

            output = run_result.stdout
            results["output"] = output[:2000]

            # Parse test results
            score_match = re.search(r'Score:\s*(\d+)/(\d+)', output)
            if score_match:
                passed = int(score_match.group(1))
                total = int(score_match.group(2))
                results["tests_passed"] = passed
                results["tests_total"] = total
                results["correctness_score"] = passed / total if total > 0 else 0.0

            # Parse performance
            results["perf_time"] = parse_perf_time(output)

            # Get reference performance
            ref_code = get_reference_code()
            ref_code = re.sub(r'```c\s*', '', ref_code)
            ref_code = re.sub(r'```\s*', '', ref_code)
            ref_code = re.sub(r'#include\s*<[^>]+>\s*\n?', '', ref_code)
            ref_code = re.sub(r'#include\s*"[^"]+"\s*\n?', '', ref_code)

            ref_program = HEADER_CODE + TEST_HARNESS.replace("__STUDENT_CODE__", ref_code)
            ref_src = os.path.join(tmpdir, "ref.c")
            ref_exe = os.path.join(tmpdir, "ref")

            with open(ref_src, 'w') as f:
                f.write(ref_program)

            ref_compile = subprocess.run(
                ["gcc", "-O2", "-o", ref_exe, ref_src, "-lm"],
                capture_output=True,
                text=True,
                timeout=30
            )

            if ref_compile.returncode == 0:
                ref_run = subprocess.run(
                    [ref_exe],
                    capture_output=True,
                    text=True,
                    timeout=60
                )
                results["ref_perf_time"] = parse_perf_time(ref_run.stdout)

            # Calculate performance score
            if results["perf_time"] and results["ref_perf_time"]:
                # Performance score: ratio of ref_time to student_time (capped at 1.0)
                # If student is faster or equal, they get full marks
                # If student is slower, score decreases
                ratio = results["ref_perf_time"] / results["perf_time"]
                results["performance_score"] = min(1.0, ratio)
            elif results["perf_time"]:
                # No reference, give partial credit if it ran
                results["performance_score"] = 0.5

            # Final score: 70% correctness + 30% performance
            final_score = 0.7 * results["correctness_score"] + 0.3 * results["performance_score"]

            _passed = final_score >= 0.5
            return (_passed, results, final_score, None)

    except subprocess.TimeoutExpired:
        results["error"] = "Execution timed out"
        return (False, results, 0.0, None)
    except Exception as e:
        results["error"] = str(e)
        return (False, results, 0.0, None)


if __name__ == "__main__":
    # Test with reference answer
    sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'ref_answer'))
    from ref_answer import get_reference_answer_response_structure

    ref_response = get_reference_answer_response_structure()
    passed, details, score, _ = evaluate_llm_response(ref_response)

    print(f"Reference answer test:")
    print(f"  Passed: {passed}")
    print(f"  Score: {score:.2f}")
    print(f"  Details: {details}")
