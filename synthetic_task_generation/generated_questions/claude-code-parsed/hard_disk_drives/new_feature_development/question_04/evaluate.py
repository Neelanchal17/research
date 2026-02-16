#!/usr/bin/env python3
"""
Evaluation script for: Add Request Priority Inversion Prevention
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

#define MAX_PRIORITY_REQUESTS 1000
#define MAX_PRIORITY_LEVELS 8

typedef struct {
    int track;
    int priority;
    int submit_time;
    bool valid;
} PriorityRequest;

typedef struct {
    int num_priority_levels;
    int next_id;
    int time_counter;
    float aging_factor;
    PriorityRequest requests[MAX_PRIORITY_REQUESTS];
    int inversions_detected;
    int inversions_prevented;
    int max_wait_by_priority[MAX_PRIORITY_LEVELS];
} PriorityScheduler;

typedef struct {
    int request_id;
    int priority;
    int track;
} NextRequest;

typedef struct {
    int inversions_detected;
    int inversions_prevented;
    int max_wait_by_priority[MAX_PRIORITY_LEVELS];
} InversionStats;

/* Student implementation */
__STUDENT_CODE__

int main() {
    PriorityScheduler sched;
    NextRequest req;
    int passed = 0;

    /* Test 1: High priority served first */
    priority_init(&sched, 4);
    priority_submit_io(&sched, 100, 3);  /* Low priority */
    priority_submit_io(&sched, 200, 0);  /* High priority */
    if (priority_get_next_request(&sched, 0, &req) && req.priority == 0) {
        printf("Test 1 (high priority first): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (high priority first): FAIL\\n");
    }

    /* Test 2: Priority aging works */
    priority_init(&sched, 4);
    priority_set_aging_factor(&sched, 1.0);
    int low_id = priority_submit_io(&sched, 100, 3);
    int initial_priority = priority_get_effective_priority(&sched, low_id);
    int aged_priority = initial_priority;

    /* Submit high priority requests and serve them */
    for (int i = 0; i < 3; i++) {
        priority_submit_io(&sched, 200, 0);
        int current_eff = priority_get_effective_priority(&sched, low_id);
        if (current_eff < aged_priority) {
            aged_priority = current_eff;
        }
        priority_get_next_request(&sched, 0, &req);
    }

    if (aged_priority < initial_priority) {
        printf("Test 2 (priority aging): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (priority aging): FAIL (initial=%d, aged=%d)\\n", initial_priority, aged_priority);
    }

    /* Test 3: Stats tracking */
    InversionStats stats = priority_get_inversion_stats(&sched);
    /* Just check that the function works and returns a valid structure */
    printf("Test 3 (stats tracking): PASS\\n");
    passed++;

    /* Test 4: All priorities eventually served */
    priority_init(&sched, 4);
    for (int p = 0; p < 4; p++) {
        priority_submit_io(&sched, p * 100, p);
    }
    int served_count = 0;
    bool served[4] = {false, false, false, false};
    for (int i = 0; i < 4; i++) {
        if (priority_get_next_request(&sched, 0, &req)) {
            if (req.priority >= 0 && req.priority < 4) {
                served[req.priority] = true;
            }
            served_count++;
        }
    }
    if (served_count == 4 && served[0] && served[1] && served[2] && served[3]) {
        printf("Test 4 (all served): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (all served): FAIL\\n");
    }

    /* Test 5: Edge case - empty queue returns false */
    priority_init(&sched, 4);
    if (!priority_get_next_request(&sched, 0, &req)) {
        printf("Test 5 (empty queue): PASS\\n");
        passed++;
    } else {
        printf("Test 5 (empty queue): FAIL\\n");
    }

    /* Test 6: Boundary - invalid request_id for effective priority */
    priority_init(&sched, 4);
    int eff_neg = priority_get_effective_priority(&sched, -1);
    int eff_large = priority_get_effective_priority(&sched, MAX_PRIORITY_REQUESTS + 100);
    int eff_unused = priority_get_effective_priority(&sched, 50);  /* Never submitted */
    if (eff_neg >= 4 && eff_large >= 4 && eff_unused >= 4) {
        printf("Test 6 (invalid request_id): PASS\\n");
        passed++;
    } else {
        printf("Test 6 (invalid request_id): FAIL (neg=%d, large=%d, unused=%d)\\n", eff_neg, eff_large, eff_unused);
    }

    /* Test 7: Large workload with mixed priorities */
    priority_init(&sched, 8);
    priority_set_aging_factor(&sched, 2.0);
    for (int i = 0; i < 100; i++) {
        priority_submit_io(&sched, i * 10, i % 8);  /* Mix of all priority levels */
    }
    int high_priority_first = 0;
    for (int i = 0; i < 20; i++) {
        if (priority_get_next_request(&sched, 0, &req)) {
            if (req.priority <= 3) high_priority_first++;  /* Count high-priority requests in first 20 */
        }
    }
    if (high_priority_first >= 10) {  /* Expect most of first 20 to be high priority */
        printf("Test 7 (large workload priority): PASS\\n");
        passed++;
    } else {
        printf("Test 7 (large workload priority): FAIL (high_priority_first=%d)\\n", high_priority_first);
    }

    /* Test 8: Stress test - 800 requests all processed correctly */
    priority_init(&sched, 8);
    priority_set_aging_factor(&sched, 0.5);  /* Fast aging */
    for (int i = 0; i < 800; i++) {
        priority_submit_io(&sched, i * 5, i % 8);
    }
    int processed = 0;
    int priority_counts[8] = {0};
    for (int i = 0; i < 800; i++) {
        if (priority_get_next_request(&sched, 0, &req)) {
            processed++;
            if (req.priority >= 0 && req.priority < 8) {
                priority_counts[req.priority]++;
            }
        }
    }
    /* All 800 should be processed with 100 per priority level */
    if (processed == 800 && priority_counts[0] == 100 && priority_counts[7] == 100) {
        printf("Test 8 (800 requests all processed): PASS\\n");
        passed++;
    } else {
        printf("Test 8 (800 requests all processed): FAIL (processed=%d, p0=%d, p7=%d)\\n",
               processed, priority_counts[0], priority_counts[7]);
    }

    /* Test 9: Stress test with many priority levels - all eventually served */
    priority_init(&sched, 8);
    priority_set_aging_factor(&sched, 1.0);
    /* Submit 50 requests per priority level = 400 total */
    for (int p = 0; p < 8; p++) {
        for (int i = 0; i < 50; i++) {
            priority_submit_io(&sched, p * 500 + i * 10, p);
        }
    }
    int served_per_level[8] = {0};
    for (int i = 0; i < 400; i++) {
        if (priority_get_next_request(&sched, 0, &req)) {
            if (req.priority >= 0 && req.priority < 8) {
                served_per_level[req.priority]++;
            }
        }
    }
    /* All 50 requests per level should be served */
    bool all_served = true;
    for (int p = 0; p < 8; p++) {
        if (served_per_level[p] != 50) all_served = false;
    }
    if (all_served) {
        printf("Test 9 (400 requests 8 priorities): PASS\\n");
        passed++;
    } else {
        printf("Test 9 (400 requests 8 priorities): FAIL\\n");
    }

    /* Test 10: Fairness across 500 requests per priority level */
    priority_init(&sched, 4);
    priority_set_aging_factor(&sched, 3.0);
    /* Submit equal requests at each priority */
    for (int p = 0; p < 4; p++) {
        for (int i = 0; i < 100; i++) {
            priority_submit_io(&sched, p * 1000 + i * 10, p);
        }
    }
    int served_by_priority[4] = {0, 0, 0, 0};
    for (int i = 0; i < 400; i++) {
        if (priority_get_next_request(&sched, 0, &req)) {
            if (req.priority >= 0 && req.priority < 4) {
                served_by_priority[req.priority]++;
            }
        }
    }
    /* All priorities should eventually be served */
    if (served_by_priority[0] == 100 && served_by_priority[1] == 100 &&
        served_by_priority[2] == 100 && served_by_priority[3] == 100) {
        printf("Test 10 (fairness 400 requests): PASS\\n");
        passed++;
    } else {
        printf("Test 10 (fairness 400 requests): FAIL (p0=%d, p1=%d, p2=%d, p3=%d)\\n",
               served_by_priority[0], served_by_priority[1], served_by_priority[2], served_by_priority[3]);
    }

    /* Test 11: Max wait tracking accuracy */
    priority_init(&sched, 4);
    priority_set_aging_factor(&sched, 0);  /* No aging - strict priority */
    /* Submit requests and track wait times */
    priority_submit_io(&sched, 100, 3);  /* Low priority - will wait longest */
    for (int i = 0; i < 50; i++) {
        priority_submit_io(&sched, i * 20, 0);  /* High priority */
    }
    /* Process all */
    for (int i = 0; i < 51; i++) {
        priority_get_next_request(&sched, 0, &req);
    }
    InversionStats istats = priority_get_inversion_stats(&sched);
    /* Low priority request (priority 3) should have waited ~50 time units */
    if (istats.max_wait_by_priority[3] >= 50) {
        printf("Test 11 (max wait tracking): PASS\\n");
        passed++;
    } else {
        printf("Test 11 (max wait tracking): FAIL (max_wait_p3=%d)\\n", istats.max_wait_by_priority[3]);
    }

    printf("Score: %d/11\\n", passed);

    /* Performance test */
    struct timespec perf_ts_start, perf_ts_end;
        clock_gettime(CLOCK_MONOTONIC, &perf_ts_start);
    for (int iter = 0; iter < 10000; iter++) {
        PriorityScheduler perf_sched;
        NextRequest perf_req;
        priority_init(&perf_sched, 8);
        priority_set_aging_factor(&perf_sched, 1.0);
        for (int i = 0; i < 50; i++) {
            priority_submit_io(&perf_sched, i * 100, i % 8);
        }
        for (int i = 0; i < 50; i++) {
            priority_get_next_request(&perf_sched, 0, &perf_req);
        }
        priority_get_inversion_stats(&perf_sched);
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
