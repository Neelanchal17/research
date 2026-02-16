#!/usr/bin/env python3
"""
Evaluation script for: Performance Optimization Question 4: Write Coalescing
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
#include <string.h>
#include <math.h>
#include <time.h>

#define MAX_PENDING 64
#define BLOCK_SIZE 512

typedef struct {
    int32_t inode;
    int32_t block_num;
    uint8_t data[BLOCK_SIZE];
    bool valid;
} PendingBlock;

typedef struct {
    PendingBlock pending[MAX_PENDING];
    int count;
    size_t logical_writes;
    size_t physical_writes;
} WriteCoalescer;

static uint8_t disk[32768];
'''

TEST_HARNESS = '''
int main(){
    int passed = 0;
    WriteCoalescer wc;
    uint8_t data[BLOCK_SIZE];
    memset(data, 'X', BLOCK_SIZE);

    /* Test 1: Basic write and flush */
    coal_init(&wc);
    coal_write(&wc, 1, 0, data, BLOCK_SIZE);
    int written = coal_flush(&wc, disk);
    if (written == 1) {
        printf("Test 1 (basic write): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (basic write): FAIL\\n");
    }

    /* Test 2: Coalesce multiple writes to same block */
    coal_init(&wc);
    coal_write(&wc, 1, 0, data, BLOCK_SIZE);
    coal_write(&wc, 1, 0, data, BLOCK_SIZE);  /* Same block */
    coal_write(&wc, 1, 0, data, BLOCK_SIZE);  /* Same block */
    written = coal_flush(&wc, disk);
    if (written == 1) {  /* Only 1 physical write */
        printf("Test 2 (coalesce): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (coalesce): FAIL (wrote %d)\\n", written);
    }

    /* Test 3: Different blocks not coalesced */
    coal_init(&wc);
    coal_write(&wc, 1, 0, data, BLOCK_SIZE);
    coal_write(&wc, 1, 1, data, BLOCK_SIZE);
    coal_write(&wc, 1, 2, data, BLOCK_SIZE);
    written = coal_flush(&wc, disk);
    if (written == 3) {
        printf("Test 3 (different blocks): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (different blocks): FAIL\\n");
    }

    /* Test 4: Write amplification reduced */
    coal_init(&wc);
    for (int i = 0; i < 10; i++) {
        coal_write(&wc, 1, 0, data, BLOCK_SIZE);  /* Same block 10 times */
    }
    coal_flush(&wc, disk);
    double amp = coal_get_amplification(&wc);
    if (amp < 1.2) {
        printf("Test 4 (amplification %.2f): PASS\\n", amp);
        passed++;
    } else {
        printf("Test 4 (amplification %.2f): FAIL\\n", amp);
    }

    /* Test 5: Mixed workload */
    coal_init(&wc);
    for (int i = 0; i < 5; i++) {
        coal_write(&wc, 1, 0, data, BLOCK_SIZE);
        coal_write(&wc, 1, 1, data, BLOCK_SIZE);
        coal_write(&wc, 2, 0, data, BLOCK_SIZE);
    }
    written = coal_flush(&wc, disk);
    if (written == 3) {  /* 3 unique blocks */
        printf("Test 5 (mixed workload): PASS\\n");
        passed++;
    } else {
        printf("Test 5 (mixed workload): FAIL (wrote %d)\\n", written);
    }

    printf("Score: %d/5\\n", passed);

    /* Performance test */
    struct timespec perf_ts_start, perf_ts_end;
        clock_gettime(CLOCK_MONOTONIC, &perf_ts_start);
    for (int iter = 0; iter < 20000; iter++) {
        coal_init(&wc);
        for (int j = 0; j < 32; j++) {
            coal_write(&wc, 1, j % 5, data, BLOCK_SIZE);
        }
        coal_flush(&wc, disk);
    }
    clock_gettime(CLOCK_MONOTONIC, &perf_ts_end);
    double perf_time = (perf_ts_end.tv_sec - perf_ts_start.tv_sec) + (perf_ts_end.tv_nsec - perf_ts_start.tv_nsec) / 1e9;
    printf("PERF_TIME: %f\\n", perf_time);

    return passed >= 4 ? 0 : 1;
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
