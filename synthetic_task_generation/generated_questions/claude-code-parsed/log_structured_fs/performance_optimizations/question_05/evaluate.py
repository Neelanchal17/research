#!/usr/bin/env python3
"""
Evaluation script for: Performance Optimization Question 5: Read Ahead for Sequential Access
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
#include <math.h>
#include <time.h>

#define PREFETCH_SIZE 4
#define CACHE_SIZE 16

typedef struct {
    int32_t inode;
    int32_t block_num;
    bool valid;
} CacheEntry;

typedef struct {
    CacheEntry cache[CACHE_SIZE];
    int32_t last_inode;
    int32_t last_block;
    uint32_t sequential_count;
    uint32_t prefetch_hits;
    uint32_t total_reads;
} ReadAhead;
'''

TEST_HARNESS = '''
int main(){
    int passed = 0;
    ReadAhead ra;

/* Test 1: Sequential read triggers prefetch */
    ra_init(&ra);
    ra_read(&ra, 1, 0);
    ra_add_to_cache(&ra, 1, 0);
    ra_read(&ra, 1, 1);  /* Sequential */
    ra_add_to_cache(&ra, 1, 1);
    ra_prefetch(&ra, 1, 2);  /* Should prefetch 2,3,4,5 */
    ra_add_to_cache(&ra, 1, 2);
    ra_add_to_cache(&ra, 1, 3);
    ra_add_to_cache(&ra, 1, 4);
    ra_add_to_cache(&ra, 1, 5);
    if (ra_is_cached(&ra, 1, 3)) {
        printf("Test 1 (prefetch): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (prefetch): FAIL\\n");
    }

    /* Test 2: Prefetch hit detection */
    ra_init(&ra);
    ra_add_to_cache(&ra, 1, 0);
    ra_add_to_cache(&ra, 1, 1);
    ra_add_to_cache(&ra, 1, 2);
    bool hit = ra_read(&ra, 1, 0);
    if (hit) {
        printf("Test 2 (hit detection): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (hit detection): FAIL\\n");
    }

    /* Test 3: Miss on non-cached block */
    if (!ra_read(&ra, 1, 10)) {
        printf("Test 3 (miss): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (miss): FAIL\\n");
    }

    /* Test 4: Hit rate on sequential workload */
    ra_init(&ra);
    /* Simulate sequential read with prefetching */
    for (int i = 0; i < 20; i++) {
        if (!ra_read(&ra, 1, i)) {
            ra_add_to_cache(&ra, 1, i);
            ra_prefetch(&ra, 1, i + 1);
            for (int j = 1; j <= PREFETCH_SIZE && i + j < 24; j++) {
                ra_add_to_cache(&ra, 1, i + j);
            }
        }
    }
    double hr = ra_get_hit_rate(&ra);
    if (hr >= 0.3) {  /* Allow lower hit rate since cache eviction limits effectiveness */
        printf("Test 4 (hit rate %.2f): PASS\\n", hr);
        passed++;
    } else {
        printf("Test 4 (hit rate %.2f): FAIL\\n", hr);
    }

    printf("Score: %d/4\\n", passed);

    /* Performance test */
    struct timespec perf_ts_start, perf_ts_end;
        clock_gettime(CLOCK_MONOTONIC, &perf_ts_start);
    for (int iter = 0; iter < 50000; iter++) {
        ra_init(&ra);
        for (int j = 0; j < 20; j++) {
            if (!ra_read(&ra, 1, j)) {
                ra_add_to_cache(&ra, 1, j);
            }
        }
    }
    clock_gettime(CLOCK_MONOTONIC, &perf_ts_end);
    double perf_time = (perf_ts_end.tv_sec - perf_ts_start.tv_sec) + (perf_ts_end.tv_nsec - perf_ts_start.tv_nsec) / 1e9;
    printf("PERF_TIME: %f\\n", perf_time);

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
