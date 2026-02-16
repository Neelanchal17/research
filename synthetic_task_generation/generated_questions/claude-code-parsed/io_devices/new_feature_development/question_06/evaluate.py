#!/usr/bin/env python3
import sys
import os

# Add current directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from output_structure import Response_structure

"""
Evaluation script for: New Feature Development Question 6: Add Error Recovery Mechanisms
Compiles and runs the student's C code with the test harness.
"""

import subprocess
import tempfile
import re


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

#define MAX_DEVICES 16
#define MAX_REQUESTS 256
#define MAX_ID_LEN 32

#define ERR_TIMEOUT  0
#define ERR_CRC      1
#define ERR_PROTOCOL 2
#define ERR_HARDWARE 3
#define ERR_TYPE_COUNT 4

#define ACTION_RETRY     0
#define ACTION_RESET     1
#define ACTION_FAIL      2
#define ACTION_RECOVERED 3

struct device {
    char id[MAX_ID_LEN];
    bool needs_reset;
};

struct request {
    int id;
    int retry_count;
};

struct recovery_policy {
    int action;
    int max_retries;
    int delay_ms;
};

struct error_recovery {
    int max_retries;
    int reset_threshold;
    int consecutive_errors;
    int error_counts[ERR_TYPE_COUNT];
    int total_errors;
    struct recovery_policy policies[ERR_TYPE_COUNT];
    int request_retries[MAX_REQUESTS];
};

/* Student's implementation */
'''

TEST_HARNESS = '''
int main() {
    int passed = 0;
struct error_recovery er;
    struct device dev;
    struct request req;

    strcpy(dev.id, "dev1");
    dev.needs_reset = false;

    /* Test 1: Retry on timeout */
    recovery_init(&er, 3, 5);
    req.id = 1;
    req.retry_count = 0;
    int action = recovery_handle_error(&er, &dev, ERR_TIMEOUT, &req);
    if (action == ACTION_RETRY) {
        printf("Test 1 (retry on timeout): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (retry on timeout): FAIL (action=%d)\\n", action);
    }

    /* Test 2: Reset after threshold consecutive errors */
    recovery_init(&er, 3, 5);
    for (int i = 0; i < 5; i++) {
        req.id = i;
        req.retry_count = 0;
        recovery_handle_error(&er, &dev, ERR_TIMEOUT, &req);
    }
    req.id = 100;
    req.retry_count = 0;
    action = recovery_handle_error(&er, &dev, ERR_TIMEOUT, &req);
    if (action == ACTION_RESET) {
        printf("Test 2 (reset after threshold): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (reset after threshold): FAIL (action=%d)\\n", action);
    }

    /* Test 3: Fail after max retries for same request */
    recovery_init(&er, 3, 10);
    req.id = 1;
    req.retry_count = 0;
    for (int i = 0; i < 4; i++) {
        action = recovery_handle_error(&er, &dev, ERR_TIMEOUT, &req);
    }
    if (action == ACTION_FAIL) {
        printf("Test 3 (fail after max retries): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (fail after max retries): FAIL (action=%d)\\n", action);
    }

    /* Test 4: Error stats tracking */
    recovery_init(&er, 3, 10);
    req.id = 1;
    recovery_handle_error(&er, &dev, ERR_TIMEOUT, &req);
    req.id = 2;
    recovery_handle_error(&er, &dev, ERR_CRC, &req);
    req.id = 3;
    recovery_handle_error(&er, &dev, ERR_TIMEOUT, &req);
    int counts[ERR_TYPE_COUNT];
    recovery_get_error_stats(&er, counts);
    if (counts[ERR_TIMEOUT] == 2 && counts[ERR_CRC] == 1) {
        printf("Test 4 (error stats): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (error stats): FAIL (timeout=%d, crc=%d)\\n",
               counts[ERR_TIMEOUT], counts[ERR_CRC]);
    }

    /* Test 5: Custom policy */
    recovery_init(&er, 3, 10);
    struct recovery_policy policy = {ACTION_FAIL, 1, 0};
    recovery_set_policy(&er, ERR_HARDWARE, &policy);
    req.id = 1;
    action = recovery_handle_error(&er, &dev, ERR_HARDWARE, &req);
    if (action == ACTION_FAIL) {
        printf("Test 5 (custom policy): PASS\\n");
        passed++;
    } else {
        printf("Test 5 (custom policy): FAIL (action=%d)\\n", action);
    }

    /* Test 6: Device reset function */
    recovery_init(&er, 3, 5);
    dev.needs_reset = true;
    bool reset_ok = recovery_reset_device(&er, &dev);
    if (reset_ok) {
        printf("Test 6 (device reset): PASS\\n");
        passed++;
    } else {
        printf("Test 6 (device reset): FAIL\\n");
    }

    /* Test 7: Stress test - 500 error recovery cycles */
    recovery_init(&er, 5, 100);
    int recoveries = 0;
    for (int i = 0; i < 500; i++) {
        req.id = i % MAX_REQUESTS;
        req.retry_count = 0;
        action = recovery_handle_error(&er, &dev, i % ERR_TYPE_COUNT, &req);
        if (action == ACTION_RETRY || action == ACTION_RESET) recoveries++;
    }
    if (recoveries > 0 && er.total_errors == 500) {
        printf("Test 7 (500 error cycles): PASS\\n");
        passed++;
    } else {
        printf("Test 7 (500 error cycles): FAIL (recoveries=%d, total=%d)\\n",
               recoveries, er.total_errors);
    }

    /* Test 8: Error type distribution tracking */
    recovery_init(&er, 3, 100);
    int expected_counts[ERR_TYPE_COUNT] = {0};
    for (int i = 0; i < 1000; i++) {
        req.id = i;
        int error_type = i % ERR_TYPE_COUNT;
        expected_counts[error_type]++;
        recovery_handle_error(&er, &dev, error_type, &req);
    }
    recovery_get_error_stats(&er, counts);
    int match = 1;
    for (int i = 0; i < ERR_TYPE_COUNT; i++) {
        if (counts[i] != expected_counts[i]) match = 0;
    }
    if (match) {
        printf("Test 8 (error distribution): PASS\\n");
        passed++;
    } else {
        printf("Test 8 (error distribution): FAIL\\n");
    }

    /* Test 9: Reset clears consecutive errors */
    recovery_init(&er, 3, 5);
    for (int i = 0; i < 10; i++) {
        req.id = i;
        recovery_handle_error(&er, &dev, ERR_TIMEOUT, &req);
    }
    recovery_reset_device(&er, &dev);
    req.id = 100;
    action = recovery_handle_error(&er, &dev, ERR_TIMEOUT, &req);
    /* After reset, should be RETRY not RESET */
    if (action == ACTION_RETRY) {
        printf("Test 9 (reset clears consecutive): PASS\\n");
        passed++;
    } else {
        printf("Test 9 (reset clears consecutive): FAIL (action=%d)\\n", action);
    }

    /* Test 10: Multiple policies - different error types different behavior */
    recovery_init(&er, 3, 100);
    struct recovery_policy fail_policy = {ACTION_FAIL, 0, 0};
    struct recovery_policy retry_policy = {ACTION_RETRY, 10, 100};
    recovery_set_policy(&er, ERR_HARDWARE, &fail_policy);
    recovery_set_policy(&er, ERR_TIMEOUT, &retry_policy);
    req.id = 1;
    int hw_action = recovery_handle_error(&er, &dev, ERR_HARDWARE, &req);
    req.id = 2;
    int to_action = recovery_handle_error(&er, &dev, ERR_TIMEOUT, &req);
    if (hw_action == ACTION_FAIL && to_action == ACTION_RETRY) {
        printf("Test 10 (multi policy): PASS\\n");
        passed++;
    } else {
        printf("Test 10 (multi policy): FAIL (hw=%d, to=%d)\\n", hw_action, to_action);
    }

    printf("Score: %d/10\\n", passed);

    /* Performance test */
    struct timespec perf_ts_start, perf_ts_end;
        clock_gettime(CLOCK_MONOTONIC, &perf_ts_start);
    for (int perf_i = 0; perf_i < 1000; perf_i++) {
        recovery_init(&er, 3, 10);
        struct recovery_policy test_policy = {ACTION_RETRY, 5, 100};
        recovery_set_policy(&er, ERR_TIMEOUT, &test_policy);
        for (int j = 0; j < 100; j++) {
            req.id = j;
            recovery_handle_error(&er, &dev, j % ERR_TYPE_COUNT, &req);
        }
        int cnts[ERR_TYPE_COUNT];
        recovery_get_error_stats(&er, cnts);
    }
    clock_gettime(CLOCK_MONOTONIC, &perf_ts_end);
    double perf_time = (perf_ts_end.tv_sec - perf_ts_start.tv_sec) + (perf_ts_end.tv_nsec - perf_ts_start.tv_nsec) / 1e9;
    printf("PERF_TIME: %f\\n", perf_time);

    return passed == 10 ? 0 : 1;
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
        # Match patterns like "Test 1 (basic write): PASS" or "Test 1: PASS"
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


def compile_and_run_code(code: str, tmpdir: str) -> tuple:
    """Compile and run C code, return (success, output, error)."""
    src_file = os.path.join(tmpdir, 'solution.c')
    exe_file = os.path.join(tmpdir, 'solution')

    with open(src_file, 'w') as f:
        f.write(code)

    compile_result = subprocess.run(
        ['gcc', '-o', exe_file, src_file, '-lm'],
        capture_output=True,
        text=True,
        timeout=30
    )

    if compile_result.returncode != 0:
        return (False, None, compile_result.stderr)

    try:
        run_result = subprocess.run(
            [exe_file],
            capture_output=True,
            text=True,
            timeout=60
        )
        return (True, run_result.stdout, None)
    except subprocess.TimeoutExpired:
        return (False, None, "Execution timed out")
    except Exception as e:
        return (False, None, str(e))


def evaluate_llm_response(response: Response_structure) -> tuple:
    """Evaluate the student's C code implementation."""
    # Extract the response field
    response_text = response.code

    student_code = extract_c_code(response_text)

    full_student_code = HEADER_CODE + '\n' + student_code + '\n' + TEST_HARNESS

    # Get reference code
    ref_code = get_reference_code()
    full_ref_code = HEADER_CODE + '\n' + ref_code + '\n' + TEST_HARNESS

    with tempfile.TemporaryDirectory() as tmpdir:
        # Run reference code first
        ref_success, ref_output, ref_error = compile_and_run_code(full_ref_code, tmpdir)
        ref_time = parse_perf_time(ref_output) if ref_success and ref_output else float('inf')

        # Run student code
        success, output, error = compile_and_run_code(full_student_code, tmpdir)

        if not success:
            _score = 0.0
            _passed = _score >= 0.5
            _result = {
                "score": 0.0,
                "compiled": False,
                "error": error
            }
            return (_passed, _result, _score, None)

        # Parse correctness score
        score_match = re.search(r'Score:\s*(\d+)/(\d+)', output)
        if score_match:
            passed = int(score_match.group(1))
            total = int(score_match.group(2))
            correctness_score = passed / total
        else:
            correctness_score = 0.0

        # Parse performance time
        student_time = parse_perf_time(output)

        # Calculate performance score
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
            ratio = float('inf')

        # Final score: 70% correctness + 30% performance
        _score = 0.7 * correctness_score + 0.3 * perf_score
        _passed = _score >= 0.5
        _result = {
            "score": _score,
            "correctness_score": correctness_score,
            "performance_score": perf_score,
            "student_time": student_time,
            "reference_time": ref_time,
            "time_ratio": ratio,
            "compiled": True,
            "output": output
        }
        return (_passed, _result, _score, None)


if __name__ == "__main__":
    test_response = Response_structure(code="test")
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")
