#!/usr/bin/env python3
"""
Evaluation script for: Performance Optimization Question 11: Block Pointer Compression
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
#include <stdint.h>
#include <stdbool.h>
#include <time.h>

#define MAX_POINTERS 12
#define BLOCKS_PER_SEG 256

typedef struct {
    uint32_t size;
    uint16_t num_blocks;
    uint16_t base_segment;
    uint8_t offsets[MAX_POINTERS];
} CompressedInode;
'''

TEST_HARNESS = '''
int main(){
    int passed = 0;
    CompressedInode ci;

/* Test 1: Sequential blocks compress well */
    cinode_init(&ci);
    cinode_set_size(&ci, 4096);
    for (int i = 0; i < 4; i++) {
        cinode_add_block(&ci, 100 + i, BLOCKS_PER_SEG);
    }
    bool good = true;
    for (int i = 0; i < 4; i++) {
        if (cinode_get_block(&ci, i, BLOCKS_PER_SEG) != 100 + i) {
            good = false;
            break;
        }
    }
    if (good) {
        printf("Test 1 (sequential): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (sequential): FAIL\\n");
    }

    /* Test 2: Same segment blocks compress */
    cinode_init(&ci);
    uint32_t addrs[] = {256, 258, 260, 270};
    if (cinode_can_compress(addrs, 4, BLOCKS_PER_SEG)) {
        printf("Test 2 (same segment): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (same segment): FAIL\\n");
    }

    /* Test 3: Different segments don't compress */
    uint32_t addrs2[] = {100, 500, 1000};  /* Different segments */
    if (!cinode_can_compress(addrs2, 3, BLOCKS_PER_SEG)) {
        printf("Test 3 (diff segment): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (diff segment): FAIL\\n");
    }

    /* Test 4: Size is reduced */
    cinode_init(&ci);
    for (int i = 0; i < 8; i++) {
        cinode_add_block(&ci, 256 + i, BLOCKS_PER_SEG);
    }
    int size = cinode_get_size(&ci);
    if (size < 32) {  /* Should be much less than 8*4=32 bytes for pointers */
        printf("Test 4 (size %d): PASS\\n", size);
        passed++;
    } else {
        printf("Test 4 (size %d): FAIL\\n", size);
    }

    printf("Score: %d/4\\n", passed);

    /* Performance test */
    struct timespec perf_ts_start, perf_ts_end;
    volatile uint32_t perf_result = 0;
    clock_gettime(CLOCK_MONOTONIC, &perf_ts_start);
    for (int iter = 0; iter < 50000; iter++) {
        cinode_init(&ci);
        for (int j = 0; j < 8; j++) cinode_add_block(&ci, 256 + j, BLOCKS_PER_SEG);
        for (int j = 0; j < 8; j++) perf_result += cinode_get_block(&ci, j, BLOCKS_PER_SEG);
    }
    clock_gettime(CLOCK_MONOTONIC, &perf_ts_end);
    double perf_time = (perf_ts_end.tv_sec - perf_ts_start.tv_sec) + (perf_ts_end.tv_nsec - perf_ts_start.tv_nsec) / 1e9;
    printf("PERF_TIME: %f\\n", perf_time);
    (void)perf_result;

    return passed >= 3 ? 0 : 1;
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


def run_code_and_get_results(code: str):
    """Compile and run C code, return output and success status."""
    full_code = HEADER_CODE + '\n' + code + '\n' + TEST_HARNESS

    with tempfile.TemporaryDirectory() as tmpdir:
        src_file = os.path.join(tmpdir, 'solution.c')
        exe_file = os.path.join(tmpdir, 'solution')

        with open(src_file, 'w') as f:
            f.write(full_code)

        compile_result = subprocess.run(
            ['gcc', '-o', exe_file, src_file, '-lm', '-O2'],
            capture_output=True, text=True, timeout=30
        )

        if compile_result.returncode != 0:
            return None, None, compile_result.stderr

        try:
            run_result = subprocess.run(
                [exe_file], capture_output=True, text=True, timeout=60
            )
            return run_result.stdout, run_result.returncode, None
        except subprocess.TimeoutExpired:
            return None, None, "Timeout"
        except Exception as e:
            return None, None, str(e)


def evaluate_llm_response(response: Response_structure) -> tuple:
    response_str = response.code

    """Evaluate the student's C code implementation."""
    student_code = extract_c_code(response_str)

    # Run reference code first to get baseline performance
    ref_code = get_reference_code()
    ref_output, ref_rc, ref_err = run_code_and_get_results(ref_code)
    ref_time = parse_perf_time(ref_output) if ref_output else float('inf')

    # Run student code
    student_output, student_rc, student_err = run_code_and_get_results(student_code)

    if student_output is None:
        result_score = 0.0
        passed = result_score >= 0.5
        return (passed, {"score": result_score, "error": student_err}, result_score, None)

    # Parse correctness score
    score_match = re.search(r'Score:\s*(\d+)/(\d+)', student_output)
    if score_match:
        passed_tests = int(score_match.group(1))
        total_tests = int(score_match.group(2))
        correctness_score = passed_tests / total_tests
    else:
        correctness_score = 0.0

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
    result_score = 0.7 * correctness_score + 0.3 * perf_score
    passed = result_score >= 0.5

    return (passed, {
        "score": result_score,
        "correctness_score": correctness_score,
        "perf_score": perf_score,
        "student_time": student_time,
        "ref_time": ref_time,
        "ratio": student_time / ref_time if ref_time > 0 else float('inf')
    }, result_score, None)


if __name__ == "__main__":
    # Simple test
    test_response = Response_structure(code="test code")
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")
