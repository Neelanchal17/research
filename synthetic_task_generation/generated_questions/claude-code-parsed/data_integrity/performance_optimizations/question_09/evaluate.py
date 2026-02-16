#!/usr/bin/env python3
"""
Evaluation script for: Performance Optimizations Question 9: Lazy Checksum Verification
Compiles and runs the student's C code with the test harness.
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
#include <stdlib.h>
#include <stdint.h>
#include <stdbool.h>
#include <string.h>
#include <time.h>

#define MAX_BLOCK_SIZE 4096

typedef struct {
    uint8_t data[MAX_BLOCK_SIZE];
    size_t data_len;
    uint32_t stored_checksum;
    bool verified;
    bool valid;
} LazyBlock;
'''

TEST_HARNESS = '''
/* Helper to compute expected checksum */
static uint32_t test_compute_checksum(const uint8_t *data, size_t len) {
    uint32_t cs = 0;
    const uint32_t *words = (const uint32_t *)data;
    for (size_t i = 0; i < len / 4; i++) {
        cs ^= words[i];
    }
    return cs;
}

int main() {
    int passed = 0;
    LazyBlock block;
    uint8_t test_data[256];

    /* Initialize test data */
    for (int i = 0; i < 256; i++) {
        test_data[i] = (uint8_t)(i * 17 + 3);
    }
    uint32_t correct_checksum = test_compute_checksum(test_data, 256);

    /* Test 1: Init does not verify */
    lazy_block_init(&block, correct_checksum, test_data, 256);
    if (!lazy_block_is_verified(&block)) {
        printf("Test 1 (init no verify): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (init no verify): FAIL\\n");
    }

    /* Test 2: Verify returns true for correct checksum */
    if (lazy_block_verify(&block) == true) {
        printf("Test 2 (verify correct): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (verify correct): FAIL\\n");
    }

    /* Test 3: After verify, is_verified returns true */
    if (lazy_block_is_verified(&block)) {
        printf("Test 3 (is_verified): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (is_verified): FAIL\\n");
    }

    /* Test 4: Second verify call returns cached result */
    bool first_result = lazy_block_verify(&block);
    bool second_result = lazy_block_verify(&block);
    if (first_result == second_result && first_result == true) {
        printf("Test 4 (cached verify): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (cached verify): FAIL\\n");
    }

    /* Test 5: get_data without force_verify returns data */
    const uint8_t *data_ptr = lazy_block_get_data(&block, false);
    if (data_ptr != NULL && memcmp(data_ptr, test_data, 256) == 0) {
        printf("Test 5 (get_data no force): PASS\\n");
        passed++;
    } else {
        printf("Test 5 (get_data no force): FAIL\\n");
    }

    /* Test 6: Bad checksum - verify returns false */
    lazy_block_init(&block, 0xDEADBEEF, test_data, 256);
    if (lazy_block_verify(&block) == false) {
        printf("Test 6 (bad checksum): PASS\\n");
        passed++;
    } else {
        printf("Test 6 (bad checksum): FAIL\\n");
    }

    /* Test 7: get_data with force_verify returns NULL on bad checksum */
    lazy_block_init(&block, 0xBADC0DE, test_data, 256);
    data_ptr = lazy_block_get_data(&block, true);
    if (data_ptr == NULL) {
        printf("Test 7 (force verify bad): PASS\\n");
        passed++;
    } else {
        printf("Test 7 (force verify bad): FAIL\\n");
    }

    /* Test 8: Reset clears verified state */
    lazy_block_init(&block, correct_checksum, test_data, 256);
    lazy_block_verify(&block);
    lazy_block_reset(&block);
    if (!lazy_block_is_verified(&block)) {
        printf("Test 8 (reset): PASS\\n");
        passed++;
    } else {
        printf("Test 8 (reset): FAIL\\n");
    }

    /* Test 9: Unverified block get_data with force_verify=true works */
    lazy_block_init(&block, correct_checksum, test_data, 256);
    data_ptr = lazy_block_get_data(&block, true);
    if (data_ptr != NULL && lazy_block_is_verified(&block)) {
        printf("Test 9 (force verify good): PASS\\n");
        passed++;
    } else {
        printf("Test 9 (force verify good): FAIL\\n");
    }

    /* Test 10: Large block verification */
    uint8_t large_data[4096];
    for (int i = 0; i < 4096; i++) {
        large_data[i] = (uint8_t)(i ^ (i >> 8));
    }
    uint32_t large_checksum = test_compute_checksum(large_data, 4096);
    lazy_block_init(&block, large_checksum, large_data, 4096);
    if (lazy_block_verify(&block) == true) {
        printf("Test 10 (large block): PASS\\n");
        passed++;
    } else {
        printf("Test 10 (large block): FAIL\\n");
    }

    printf("Score: %d/10\\n", passed);

    /* Performance measurement */
    struct timespec perf_ts_start, perf_ts_end;
        clock_gettime(CLOCK_MONOTONIC, &perf_ts_start);
    for (int iter = 0; iter < 10000; iter++) {
        LazyBlock perf_block;
        lazy_block_init(&perf_block, correct_checksum, test_data, 256);
        lazy_block_verify(&perf_block);
        lazy_block_get_data(&perf_block, false);
        lazy_block_is_verified(&perf_block);
        lazy_block_reset(&perf_block);
    }
    clock_gettime(CLOCK_MONOTONIC, &perf_ts_end);
    double perf_time = (perf_ts_end.tv_sec - perf_ts_start.tv_sec) + (perf_ts_end.tv_nsec - perf_ts_start.tv_nsec) / 1e9;
    printf("PERF_TIME: %f\\n", perf_time);

    return passed >= 7 ? 0 : 1;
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
