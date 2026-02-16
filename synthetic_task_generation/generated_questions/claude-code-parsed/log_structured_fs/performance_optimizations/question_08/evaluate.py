#!/usr/bin/env python3
"""
Evaluation script for: Performance Optimization Question 8: Threaded Segment Cleaning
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

#define MAX_SEGMENTS 32

typedef enum {
    SEG_FREE,
    SEG_ACTIVE,
    SEG_SEALED,
    SEG_CLEANING,
    SEG_CLEAN_PENDING
} SegmentState;

typedef struct {
    SegmentState state[MAX_SEGMENTS];
    int active_segment;
    int cleaning_segment;
    int free_count;
    int sealed_count;
} SegmentManager;
'''

TEST_HARNESS = '''
int main(){
    int passed = 0;
    SegmentManager sm;

/* Test 1: Initial state */
    segmgr_init(&sm);
    if (segmgr_count_state(&sm, SEG_FREE) == MAX_SEGMENTS) {
        printf("Test 1 (init): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (init): FAIL\\n");
    }

    /* Test 2: Get and seal segments */
    int seg = segmgr_get_free(&sm);
    if (seg >= 0 && sm.state[seg] == SEG_ACTIVE) {
        segmgr_seal_active(&sm);
        if (sm.state[seg] == SEG_SEALED) {
            printf("Test 2 (seal): PASS\\n");
            passed++;
        } else {
            printf("Test 2 (seal): FAIL\\n");
        }
    } else {
        printf("Test 2 (seal): FAIL\\n");
    }

    /* Test 3: Cleaning workflow */
    if (segmgr_start_clean(&sm, seg) == 0 &&
        sm.state[seg] == SEG_CLEANING) {
        segmgr_complete_clean(&sm, seg);
        if (sm.state[seg] == SEG_FREE) {
            printf("Test 3 (cleaning): PASS\\n");
            passed++;
        } else {
            printf("Test 3 (cleaning): FAIL\\n");
        }
    } else {
        printf("Test 3 (cleaning): FAIL\\n");
    }

    /* Test 4: Multiple segments */
    segmgr_init(&sm);
    for (int i = 0; i < 5; i++) {
        int s = segmgr_get_free(&sm);
        segmgr_seal_active(&sm);
    }
    if (segmgr_count_state(&sm, SEG_SEALED) == 5 &&
        segmgr_count_state(&sm, SEG_FREE) == MAX_SEGMENTS - 5) {
        printf("Test 4 (multiple): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (multiple): FAIL\\n");
    }

    /* Test 5: Cleaning flag */
    int to_clean = 0;
    for (int i = 0; i < MAX_SEGMENTS; i++) {
        if (sm.state[i] == SEG_SEALED) { to_clean = i; break; }
    }
    segmgr_start_clean(&sm, to_clean);
    if (segmgr_is_cleaning(&sm)) {
        segmgr_complete_clean(&sm, to_clean);
        if (!segmgr_is_cleaning(&sm)) {
            printf("Test 5 (cleaning flag): PASS\\n");
            passed++;
        } else {
            printf("Test 5 (cleaning flag): FAIL\\n");
        }
    } else {
        printf("Test 5 (cleaning flag): FAIL\\n");
    }

    printf("Score: %d/5\\n", passed);

    /* Performance test */
    struct timespec perf_ts_start, perf_ts_end;
    volatile int perf_result = 0;
    clock_gettime(CLOCK_MONOTONIC, &perf_ts_start);
    for (int iter = 0; iter < 20000; iter++) {
        segmgr_init(&sm);
        for (int j = 0; j < 10; j++) {
            perf_result += segmgr_get_free(&sm);
            segmgr_seal_active(&sm);
        }
    }
    clock_gettime(CLOCK_MONOTONIC, &perf_ts_end);
    double perf_time = (perf_ts_end.tv_sec - perf_ts_start.tv_sec) + (perf_ts_end.tv_nsec - perf_ts_start.tv_nsec) / 1e9;
    printf("PERF_TIME: %f\\n", perf_time);
    (void)perf_result;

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
