#!/usr/bin/env python3
"""
Evaluation script for: New Feature Development Question 6: Segment Age Tracking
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

typedef struct {
    uint32_t age[MAX_SEGMENTS];
    uint32_t last_write[MAX_SEGMENTS];
    uint32_t current_time;
    int num_segments;
} AgeTracker;
'''

TEST_HARNESS = '''
int main(){
    int passed = 0;
    AgeTracker at;

/* Test 1: Initial age is 0 */
    age_init(&at, 10);
    if (age_get_age(&at, 0) == 0) {
        printf("Test 1 (initial age): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (initial age): FAIL\\n");
    }

    /* Test 2: Time advances age */
    age_tick(&at, 100);
    if (age_get_age(&at, 0) == 100) {
        printf("Test 2 (age advances): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (age advances): FAIL\\n");
    }

    /* Test 3: Write resets age */
    age_record_write(&at, 0);
    if (age_get_age(&at, 0) == 0) {
        printf("Test 3 (write resets): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (write resets): FAIL\\n");
    }

    /* Test 4: Find oldest segment */
    age_init(&at, 5);
    age_tick(&at, 50);
    age_record_write(&at, 0);  /* Age 0 */
    age_record_write(&at, 1);  /* Age 0 */
    age_tick(&at, 20);
    age_record_write(&at, 1);  /* Age 0 */
    /* Segments 2,3,4 have age 70, 0 has age 20, 1 has age 0 */
    int oldest = age_get_oldest(&at);
    if (oldest >= 2 && oldest <= 4) {
        printf("Test 4 (oldest): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (oldest): FAIL (got %d)\\n", oldest);
    }

    /* Test 5: Count old segments */
    int old_count = age_count_older_than(&at, 50);
    if (old_count == 3) {  /* Segments 2,3,4 */
        printf("Test 5 (count old): PASS\\n");
        passed++;
    } else {
        printf("Test 5 (count old): FAIL (got %d)\\n", old_count);
    }

    /* Test 6: Stress test - 1000 write/tick operations */
    age_init(&at, MAX_SEGMENTS);
    for (int i = 0; i < 1000; i++) {
        age_record_write(&at, i % MAX_SEGMENTS);
        age_tick(&at, 1);
    }
    /* All segments should have age based on when they were last written */
    bool stress_pass = true;
    for (int i = 0; i < MAX_SEGMENTS; i++) {
        uint32_t age = age_get_age(&at, i);
        if (age > 1000) {
            stress_pass = false;
            break;
        }
    }
    if (stress_pass) {
        printf("Test 6 (stress 1000 ops): PASS\\n");
        passed++;
    } else {
        printf("Test 6 (stress 1000 ops): FAIL\\n");
    }

    /* Test 7: Large time tick values */
    age_init(&at, 10);
    age_tick(&at, 1000000);  /* 1 million ticks */
    if (age_get_age(&at, 0) == 1000000) {
        printf("Test 7 (large tick values): PASS\\n");
        passed++;
    } else {
        printf("Test 7 (large tick values): FAIL\\n");
    }

    /* Test 8: Invalid segment handling */
    age_init(&at, 5);
    age_tick(&at, 100);
    uint32_t invalid_age = age_get_age(&at, -1);
    uint32_t out_of_range = age_get_age(&at, 100);
    if (invalid_age == 0 && out_of_range == 0) {
        printf("Test 8 (invalid segment): PASS\\n");
        passed++;
    } else {
        printf("Test 8 (invalid segment): FAIL\\n");
    }

    /* Test 9: Oldest segment correctness under all-same age */
    age_init(&at, 5);
    /* All segments at same age */
    age_tick(&at, 500);
    int oldest_same = age_get_oldest(&at);
    /* Any segment is valid since all same age */
    if (oldest_same >= 0 && oldest_same < 5 && age_get_age(&at, oldest_same) == 500) {
        printf("Test 9 (oldest same age): PASS\\n");
        passed++;
    } else {
        printf("Test 9 (oldest same age): FAIL\\n");
    }

    /* Test 10: Age tracking with multiple rapid writes to same segment */
    age_init(&at, 5);
    age_tick(&at, 100);
    for (int i = 0; i < 50; i++) {
        age_record_write(&at, 0);
        age_tick(&at, 1);
    }
    /* Segment 0 was just written (age should be 0 or 1), others have age 150 */
    if (age_get_age(&at, 0) <= 1 && age_get_age(&at, 1) == 150) {
        printf("Test 10 (rapid writes): PASS\\n");
        passed++;
    } else {
        printf("Test 10 (rapid writes): FAIL\\n");
    }

    printf("Score: %d/10\\n", passed);

    /* Performance test */
    struct timespec perf_ts_start, perf_ts_end;
    volatile int perf_result = 0;
    clock_gettime(CLOCK_MONOTONIC, &perf_ts_start);
    for (int iter = 0; iter < 50000; iter++) {
        age_init(&at, 10);
        for (int j = 0; j < 20; j++) {
            age_record_write(&at, j % 10);
            age_tick(&at, 1);
        }
        perf_result += age_get_oldest(&at);
    }
    clock_gettime(CLOCK_MONOTONIC, &perf_ts_end);
    double perf_time = (perf_ts_end.tv_sec - perf_ts_start.tv_sec) + (perf_ts_end.tv_nsec - perf_ts_start.tv_nsec) / 1e9;
    printf("PERF_TIME: %f\\n", perf_time);
    (void)perf_result;

    return passed >= 7 ? 0 : 1;  /* Need 7/10 (70%) to pass */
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
