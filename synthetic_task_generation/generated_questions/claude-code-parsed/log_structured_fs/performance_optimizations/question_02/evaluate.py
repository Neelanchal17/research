#!/usr/bin/env python3
"""
Evaluation script for: Performance Optimization Question 2: Cleaning Efficiency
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

#define MAX_SEGMENTS 64

typedef struct {
    double utilization;
    uint32_t age;
    bool is_free;
} SegmentMeta;

typedef struct {
    SegmentMeta segments[MAX_SEGMENTS];
    int num_segments;
} CleanerState;
'''

TEST_HARNESS = '''
int main(){
    int passed = 0;
    CleanerState cs;

/* Test 1: Cost-benefit formula correct */
    cleaner_init(&cs, 10);
    cleaner_set_segment(&cs, 0, 0.5, 10);  /* (1-0.5)*10/(1+0.5) = 3.33 */
    double score = cleaner_calc_score(&cs, 0);
    if (fabs(score - 3.33) < 0.1) {
        printf("Test 1 (formula): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (formula): FAIL (got %.2f)\\n", score);
    }

    /* Test 2: Selects segment with highest score */
    cleaner_init(&cs, 5);
    cleaner_set_segment(&cs, 0, 0.8, 20);  /* (0.2*20)/1.8 = 2.22 */
    cleaner_set_segment(&cs, 1, 0.3, 20);  /* (0.7*20)/1.3 = 10.77 */
    cleaner_set_segment(&cs, 2, 0.5, 10);  /* (0.5*10)/1.5 = 3.33 */
    int best = cleaner_select_best(&cs);
    if (best == 1) {
        printf("Test 2 (select best): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (select best): FAIL (got %d)\\n", best);
    }

    /* Test 3: Full segments have 0 score */
    cleaner_set_segment(&cs, 3, 1.0, 100);
    if (fabs(cleaner_calc_score(&cs, 3)) < 0.01) {
        printf("Test 3 (full = 0): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (full = 0): FAIL\\n");
    }

    /* Test 4: Free segments not selected */
    cleaner_mark_free(&cs, 1);  /* Mark best as free */
    best = cleaner_select_best(&cs);
    if (best != 1 && best >= 0) {
        printf("Test 4 (skip free): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (skip free): FAIL\\n");
    }

    /* Test 5: Efficiency improvement over random */
    cleaner_init(&cs, 20);
    for (int i = 0; i < 20; i++) {
        cleaner_set_segment(&cs, i, 0.1 * (i % 10), 100 - i * 3);
    }
    /* Multiple selections should pick low utilization first */
    int selections[5];
    for (int i = 0; i < 5; i++) {
        selections[i] = cleaner_select_best(&cs);
        if (selections[i] >= 0) cleaner_mark_free(&cs, selections[i]);
    }
    /* Check that selected segments have low average utilization */
    int good_selections = 0;
    for (int i = 0; i < 5; i++) {
        if (selections[i] >= 0 && cs.segments[selections[i]].utilization < 0.5) {
            good_selections++;
        }
    }
    if (good_selections >= 4) {
        printf("Test 5 (efficiency): PASS\\n");
        passed++;
    } else {
        printf("Test 5 (efficiency): FAIL\\n");
    }

    printf("Score: %d/5\\n", passed);

    /* Performance test */
    struct timespec perf_ts_start, perf_ts_end;
        clock_gettime(CLOCK_MONOTONIC, &perf_ts_start);
    for (int iter = 0; iter < 50000; iter++) {
        cleaner_init(&cs, 10);
        for (int s = 0; s < 10; s++) cleaner_set_segment(&cs, s, 0.1*s, 100-s*3);
        cleaner_select_best(&cs);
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
