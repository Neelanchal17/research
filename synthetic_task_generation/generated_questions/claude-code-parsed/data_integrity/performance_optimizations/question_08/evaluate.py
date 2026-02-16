#!/usr/bin/env python3
"""
Evaluation script for: Performance Optimizations Question 8: Vectorized XOR Checksum
Compiles and runs the student's C code with the test harness.
Scoring: 70% correctness + 30% performance
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from output_structure import Response_structure
import re
import subprocess
import tempfile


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


HEADER_CODE = '''
#include <stdio.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include <stdbool.h>
#include <time.h>

#define BLOCK_SIZE 4096

typedef uint8_t u8;
typedef uint32_t u32;
typedef uint64_t u64;
'''

TEST_HARNESS = '''
int main() {
    int passed = 0;

    /* Test 1: Scalar checksum of all zeros */
    u8 zeros[32] = {0};
    if (xor_checksum_scalar(zeros, 32) == 0) {
        printf("Test 1 (scalar zeros): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (scalar zeros): FAIL\\n");
    }

    /* Test 2: Scalar checksum of pattern */
    u8 pattern[8] = {0x12, 0x34, 0x56, 0x78, 0x9A, 0xBC, 0xDE, 0xF0};
    u32 expected = 0x12345678 ^ 0x9ABCDEF0;
    if (xor_checksum_scalar(pattern, 8) == expected) {
        printf("Test 2 (scalar pattern): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (scalar pattern): FAIL\\n");
    }

    /* Test 3: Vectorized matches scalar on 64-byte block */
    u8 block64[64];
    for (int i = 0; i < 64; i++) block64[i] = (u8)(i * 3 + 7);
    u32 scalar_cs = xor_checksum_scalar(block64, 64);
    u32 vec_cs = xor_checksum_vectorized(block64, 64);
    if (scalar_cs == vec_cs) {
        printf("Test 3 (vec matches scalar 64B): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (vec matches scalar 64B): FAIL (scalar=%u, vec=%u)\\n", scalar_cs, vec_cs);
    }

    /* Test 4: Vectorized on 4KB block matches scalar */
    u8 *block4k = (u8 *)malloc(BLOCK_SIZE);
    for (int i = 0; i < BLOCK_SIZE; i++) block4k[i] = (u8)(i & 0xFF);
    scalar_cs = xor_checksum_scalar(block4k, BLOCK_SIZE);
    vec_cs = xor_checksum_vectorized(block4k, BLOCK_SIZE);
    if (scalar_cs == vec_cs) {
        printf("Test 4 (vec matches scalar 4KB): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (vec matches scalar 4KB): FAIL\\n");
    }
    free(block4k);

    /* Test 5: reduce_64_to_32 correctness */
    u64 test_val = 0x1234567890ABCDEFULL;
    u32 reduced = reduce_64_to_32(test_val);
    u32 expected_reduced = (u32)(test_val >> 32) ^ (u32)(test_val & 0xFFFFFFFF);
    if (reduced == expected_reduced) {
        printf("Test 5 (reduce 64 to 32): PASS\\n");
        passed++;
    } else {
        printf("Test 5 (reduce 64 to 32): FAIL (got %u, expected %u)\\n", reduced, expected_reduced);
    }

    /* Test 6: xor_checksum_fast on small data uses scalar */
    u8 small[16];
    for (int i = 0; i < 16; i++) small[i] = (u8)(i + 1);
    u32 fast_cs = xor_checksum_fast(small, 16);
    scalar_cs = xor_checksum_scalar(small, 16);
    if (fast_cs == scalar_cs) {
        printf("Test 6 (fast small): PASS\\n");
        passed++;
    } else {
        printf("Test 6 (fast small): FAIL\\n");
    }

    /* Test 7: xor_checksum_fast on large data */
    u8 *large = (u8 *)malloc(8192);
    for (int i = 0; i < 8192; i++) large[i] = (u8)((i * 17) & 0xFF);
    fast_cs = xor_checksum_fast(large, 8192);
    scalar_cs = xor_checksum_scalar(large, 8192);
    if (fast_cs == scalar_cs) {
        printf("Test 7 (fast large): PASS\\n");
        passed++;
    } else {
        printf("Test 7 (fast large): FAIL\\n");
    }
    free(large);

    printf("Score: %d/7\\n", passed);

    /* Performance measurement */
    struct timespec perf_ts_start, perf_ts_end;
        clock_gettime(CLOCK_MONOTONIC, &perf_ts_start);

    u8 *perf_data = (u8 *)malloc(BLOCK_SIZE);
    for (int i = 0; i < BLOCK_SIZE; i++) perf_data[i] = (u8)(i & 0xFF);

    volatile u32 sink = 0;
    for (int iter = 0; iter < 50000; iter++) {
        /* Modify data slightly each iteration */
        perf_data[iter % BLOCK_SIZE] ^= (u8)(iter & 0xFF);

        /* Call both versions */
        u32 cs1 = xor_checksum_vectorized(perf_data, BLOCK_SIZE);
        u32 cs2 = xor_checksum_fast(perf_data, BLOCK_SIZE);
        sink ^= cs1 ^ cs2;
    }
    (void)sink;  /* Prevent optimization */

    free(perf_data);

    clock_gettime(CLOCK_MONOTONIC, &perf_ts_end);
    double perf_time = (perf_ts_end.tv_sec - perf_ts_start.tv_sec) + (perf_ts_end.tv_nsec - perf_ts_start.tv_nsec) / 1e9;
    printf("PERF_TIME: %f\\n", perf_time);

    return passed >= 5 ? 0 : 1;
}
'''


def extract_c_code(response: str) -> str:
    """Extract C code from markdown code blocks or raw text."""
    pattern = r'```c\s*(.*?)```'
    matches = re.findall(pattern, response, re.DOTALL)
    if matches:
        return '\n'.join(matches)
    pattern = r'```\s*(.*?)```'
    matches = re.findall(pattern, response, re.DOTALL)
    if matches:
        return '\n'.join(matches)
    return response


def parse_test_results(output: str) -> dict:
    """Parse test output to extract individual test results."""
    passed_tests = []
    failed_tests = []

    for line in output.split('\n'):
        match = re.match(r'Test\s+(\d+)(?:\s*\(([^)]+)\))?:\s*(PASS|FAIL)', line)
        if match:
            test_num = match.group(1)
            test_name = match.group(2) if match.group(2) else f"test_{test_num}"
            result = match.group(3)

            test_info = f"{test_name}"
            if result == 'PASS':
                passed_tests.append(test_info)
            else:
                failed_tests.append(test_info)

    return {"passed_tests": passed_tests, "failed_tests": failed_tests}


def run_code(code: str, tmpdir: str, suffix: str = "") -> tuple:
    """Compile and run code, return (success, output, error)"""
    full_code = HEADER_CODE + '\n' + code + '\n' + TEST_HARNESS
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
    response_str = response.code

    """Evaluate the student's C code implementation."""
    student_code = extract_c_code(response_str)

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
    # Simple test
    test_response = Response_structure(code="test code")
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")
