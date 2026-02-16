#!/usr/bin/env python3
"""
Evaluation script for: Add Request Timeout Handling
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


TEST_HARNESS = '''
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdbool.h>
#include <stdint.h>
#include <math.h>
#include <time.h>

#define MAX_REQUESTS 1000

typedef struct {
    int track;
    float submit_time;
    float timeout_ms;
    float deadline;
    bool valid;
} TimeoutRequest;

typedef struct {
    float default_timeout_ms;
    int next_id;
    float current_time;
    TimeoutRequest requests[MAX_REQUESTS];
    int total_timeouts;
    int cancelled_requests;
    float timeout_waits[MAX_REQUESTS];
    int timeout_wait_count;
} DiskSchedulerTimeout;

typedef struct {
    int request_id;
    int track;
} TimeoutInfo;

typedef struct {
    int total_timeouts;
    float avg_timeout_wait;
    int cancelled_requests;
} TimeoutStats;

/* Student implementation */
__STUDENT_CODE__

int main() {
    DiskSchedulerTimeout sched;
    TimeoutInfo results[10];
    int passed = 0;

    /* Test 1: Timeout detection */
    timeout_init(&sched, 1000);
    int req_id = timeout_submit_io(&sched, 100, 100);
    int num_timeouts = timeout_check_timeouts(&sched, 150, results, 10);
    if (num_timeouts == 1 && results[0].request_id == req_id) {
        printf("Test 1 (timeout detection): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (timeout detection): FAIL (num_timeouts=%d)\\n", num_timeouts);
    }

    /* Test 2: No false timeout */
    timeout_init(&sched, 1000);
    timeout_submit_io(&sched, 100, 1000);
    num_timeouts = timeout_check_timeouts(&sched, 500, results, 10);
    if (num_timeouts == 0) {
        printf("Test 2 (no false timeout): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (no false timeout): FAIL\\n");
    }

    /* Test 3: Cancel request */
    timeout_init(&sched, 1000);
    req_id = timeout_submit_io(&sched, 100, -1);
    if (timeout_cancel_request(&sched, req_id)) {
        printf("Test 3 (cancel request): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (cancel request): FAIL\\n");
    }

    /* Test 4: Stats tracking */
    TimeoutStats stats = timeout_get_stats(&sched);
    if (stats.cancelled_requests >= 1) {
        printf("Test 4 (stats tracking): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (stats tracking): FAIL\\n");
    }

    /* Test 5: Edge case - cancel invalid/non-existent request */
    timeout_init(&sched, 1000);
    bool cancel_invalid = timeout_cancel_request(&sched, -1);  /* negative id */
    bool cancel_unused = timeout_cancel_request(&sched, 50);   /* never submitted */
    bool cancel_too_large = timeout_cancel_request(&sched, MAX_REQUESTS + 10);
    if (!cancel_invalid && !cancel_unused && !cancel_too_large) {
        printf("Test 5 (cancel invalid requests): PASS\\n");
        passed++;
    } else {
        printf("Test 5 (cancel invalid requests): FAIL\\n");
    }

    /* Test 6: Multiple concurrent timeouts */
    timeout_init(&sched, 1000);
    int ids[5];
    for (int i = 0; i < 5; i++) {
        ids[i] = timeout_submit_io(&sched, i * 100, 50 + i * 10);  /* timeouts at 50, 60, 70, 80, 90 */
    }
    num_timeouts = timeout_check_timeouts(&sched, 75, results, 10);  /* should get first 3 */
    if (num_timeouts == 3) {
        printf("Test 6 (multiple concurrent timeouts): PASS\\n");
        passed++;
    } else {
        printf("Test 6 (multiple concurrent timeouts): FAIL (got %d, expected 3)\\n", num_timeouts);
    }

    /* Test 7: Large workload stress test */
    timeout_init(&sched, 100);
    int submitted = 0;
    int timed_out = 0;
    for (int i = 0; i < 200; i++) {
        int io_id = timeout_submit_io(&sched, i % 1000, 50.0f);
        if (io_id >= 0) submitted++;
    }
    timed_out = timeout_check_timeouts(&sched, 200.0f, results, 10);
    stats = timeout_get_stats(&sched);
    if (submitted == 200 && stats.total_timeouts >= 10) {
        printf("Test 7 (large workload): PASS\\n");
        passed++;
    } else {
        printf("Test 7 (large workload): FAIL (submitted=%d, total_timeouts=%d)\\n", submitted, stats.total_timeouts);
    }

    /* Test 8: Stress test - 800 requests with staggered timeouts */
    timeout_init(&sched, 1000);
    TimeoutInfo stress_results[100];
    for (int i = 0; i < 800; i++) {
        timeout_submit_io(&sched, i * 10, 10.0f + (i % 100));  /* Timeouts spread from 10-109ms */
    }
    /* Check at time 60 - should get requests with timeout <= 60 */
    int early_timeouts = timeout_check_timeouts(&sched, 60.0f, stress_results, 100);
    /* Check at time 200 - should get remaining */
    int late_timeouts = timeout_check_timeouts(&sched, 200.0f, stress_results, 100);
    stats = timeout_get_stats(&sched);
    if (stats.total_timeouts >= 100 && early_timeouts >= 50) {
        printf("Test 8 (800 staggered timeouts): PASS\\n");
        passed++;
    } else {
        printf("Test 8 (800 staggered timeouts): FAIL (total=%d, early=%d)\\n",
               stats.total_timeouts, early_timeouts);
    }

    /* Test 9: Rapid submit-cancel cycles */
    timeout_init(&sched, 1000);
    int cancel_success = 0;
    for (int i = 0; i < 500; i++) {
        int io_id = timeout_submit_io(&sched, i, 100.0f);
        if (i % 2 == 0 && timeout_cancel_request(&sched, io_id)) {
            cancel_success++;
        }
    }
    stats = timeout_get_stats(&sched);
    if (cancel_success == 250 && stats.cancelled_requests == 250) {
        printf("Test 9 (500 rapid submit-cancel): PASS\\n");
        passed++;
    } else {
        printf("Test 9 (500 rapid submit-cancel): FAIL (cancelled=%d, stats=%d)\\n",
               cancel_success, stats.cancelled_requests);
    }

    /* Test 10: Timeout ordering - verify requests timeout in correct time order */
    timeout_init(&sched, 1000);
    timeout_submit_io(&sched, 300, 30.0f);  /* id=0, deadline=30 */
    timeout_submit_io(&sched, 100, 10.0f);  /* id=1, deadline=10 */
    timeout_submit_io(&sched, 200, 20.0f);  /* id=2, deadline=20 */

    /* Check at time 15 - should get id=1 (deadline 10) */
    num_timeouts = timeout_check_timeouts(&sched, 15.0f, results, 10);
    bool order_correct = (num_timeouts == 1 && results[0].track == 100);

    /* Check at time 25 - should get id=2 (deadline 20) */
    num_timeouts = timeout_check_timeouts(&sched, 25.0f, results, 10);
    order_correct = order_correct && (num_timeouts == 1 && results[0].track == 200);

    if (order_correct) {
        printf("Test 10 (timeout ordering): PASS\\n");
        passed++;
    } else {
        printf("Test 10 (timeout ordering): FAIL\\n");
    }

    /* Test 11: Average timeout wait calculation */
    timeout_init(&sched, 1000);
    for (int i = 0; i < 100; i++) {
        timeout_submit_io(&sched, i, 50.0f);  /* All timeout at 50ms */
    }
    timeout_check_timeouts(&sched, 100.0f, stress_results, 100);  /* Check at 100ms */
    stats = timeout_get_stats(&sched);
    /* Wait time is current_time - submit_time = 100 - 0 = 100ms */
    if (stats.total_timeouts == 100 && stats.avg_timeout_wait >= 95.0f && stats.avg_timeout_wait <= 105.0f) {
        printf("Test 11 (avg timeout wait accuracy): PASS\\n");
        passed++;
    } else {
        printf("Test 11 (avg timeout wait accuracy): FAIL (total=%d, avg_wait=%.2f)\\n",
               stats.total_timeouts, stats.avg_timeout_wait);
    }

    printf("Score: %d/11\\n", passed);

    /* Performance test */
    struct timespec perf_ts_start, perf_ts_end;
        clock_gettime(CLOCK_MONOTONIC, &perf_ts_start);
    for (int iter = 0; iter < 20000; iter++) {
        DiskSchedulerTimeout perf_sched;
        timeout_init(&perf_sched, 1000);
        for (int i = 0; i < 10; i++) {
            int tid = timeout_submit_io(&perf_sched, i * 100, 50.0f + i);
            if (i % 2 == 0) {
                timeout_cancel_request(&perf_sched, tid);
            }
        }
        TimeoutInfo perf_results[10];
        timeout_check_timeouts(&perf_sched, 200.0f, perf_results, 10);
        timeout_get_stats(&perf_sched);
    }
    clock_gettime(CLOCK_MONOTONIC, &perf_ts_end);
    double perf_time = (perf_ts_end.tv_sec - perf_ts_start.tv_sec) + (perf_ts_end.tv_nsec - perf_ts_start.tv_nsec) / 1e9;
    printf("PERF_TIME: %f\\n", perf_time);

    return passed == 11 ? 0 : 1;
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


def run_code_and_get_result(code: str, tmpdir: str, prefix: str = "solution"):
    """Compile and run C code, returning (success, output, error)."""
    src_file = os.path.join(tmpdir, f'{prefix}.c')
    exe_file = os.path.join(tmpdir, prefix)

    with open(src_file, 'w') as f:
        f.write(code)

    try:
        compile_result = subprocess.run(
            ['gcc', '-o', exe_file, src_file, '-lm', '-O2'],
            capture_output=True,
            text=True,
            timeout=30
        )
    except subprocess.TimeoutExpired:
        return (False, "", "Compilation timed out")

    if compile_result.returncode != 0:
        return (False, "", compile_result.stderr)

    try:
        run_result = subprocess.run(
            [exe_file],
            capture_output=True,
            text=True,
            timeout=60
        )
        return (True, run_result.stdout, "")
    except subprocess.TimeoutExpired:
        return (False, "", "Execution timed out")
    except Exception as e:
        return (False, "", str(e))


def evaluate_llm_response(response: Response_structure) -> tuple:
    """Evaluate the student's C code implementation."""
    response_str = response.code

    student_code = extract_c_code(response_str)
    reference_code = get_reference_code()

    student_full_code = TEST_HARNESS.replace('__STUDENT_CODE__', student_code)
    reference_full_code = TEST_HARNESS.replace('__STUDENT_CODE__', reference_code)

    with tempfile.TemporaryDirectory() as tmpdir:
        # Run reference code first
        ref_success, ref_output, ref_error = run_code_and_get_result(
            reference_full_code, tmpdir, "reference"
        )
        ref_time = parse_perf_time(ref_output) if ref_success else float('inf')

        # Run student code
        student_success, student_output, student_error = run_code_and_get_result(
            student_full_code, tmpdir, "student"
        )

        if not student_success:
            _result = {
                "score": 0.0,
                "compiled": False,
                "error": student_error
            }
            return (False, _result, 0.0, None)

        # Parse correctness score
        score_match = re.search(r'Score:\s*(\d+)/(\d+)', student_output)
        if score_match:
            passed = int(score_match.group(1))
            total = int(score_match.group(2))
            correctness_score = passed / total
        else:
            _result = {
                "score": 0.0,
                "compiled": True,
                "error": "Could not parse score from output",
                "output": student_output
            }
            return (False, _result, 0.0, None)

        # Calculate performance score
        student_time = parse_perf_time(student_output)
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
        final_score = 0.7 * correctness_score + 0.3 * perf_score
        _passed = final_score >= 0.5

        _result = {
            "score": final_score,
            "correctness_score": correctness_score,
            "performance_score": perf_score,
            "passed": passed,
            "total": total,
            "compiled": True,
            "output": student_output,
            "student_time": student_time,
            "reference_time": ref_time,
            "time_ratio": ratio
        }
        return (_passed, _result, final_score, None)


if __name__ == "__main__":
    # Simple test
    test_response = Response_structure(code="test")
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")
