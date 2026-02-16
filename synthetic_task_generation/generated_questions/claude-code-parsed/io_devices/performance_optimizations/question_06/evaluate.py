#!/usr/bin/env python3
import sys
import os

# Add current directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from output_structure import Response_structure

"""
Evaluation script for: Performance Optimization Question 6: I/O Scheduler for Mixed Workloads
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

#define MAX_REQUESTS 1024
#define PRIORITY_LATENCY 0
#define PRIORITY_THROUGHPUT 1

struct io_request_info {
    int request_id;
    int priority;
    uint64_t deadline_us;
    uint64_t submit_time_us;
    uint64_t complete_time_us;
    bool completed;
};

struct mixed_scheduler {
    struct io_request_info requests[MAX_REQUESTS];
    int request_count;

    int latency_queue[MAX_REQUESTS];
    int latency_head, latency_tail, latency_count;

    int throughput_queue[MAX_REQUESTS];
    int throughput_head, throughput_tail, throughput_count;

    uint64_t latency_p50_us;
    uint64_t latency_p99_us;
    uint64_t latency_max_us;
    uint64_t completed_count;
    uint64_t current_time_us;
};

/* Student's implementation */
'''

TEST_HARNESS = '''
int main() {
    int passed = 0;
struct mixed_scheduler s;

    /* Test 1: Submit mixed workload and check ordering */
    scheduler_init(&s);
    s.current_time_us = 0;

    for (int i = 0; i < 1000; i++) {
        if (i % 10 == 0) {
            scheduler_submit(&s, i, PRIORITY_LATENCY, 100);  /* 10% latency */
        } else {
            scheduler_submit(&s, i, PRIORITY_THROUGHPUT, 0);  /* 90% throughput */
        }
    }

    /* Process all requests */
    int completed = 0;
    for (int i = 0; i < 1000; i++) {
        int req = scheduler_get_next(&s);
        if (req >= 0) {
            s.current_time_us += 10;  /* Simulate 10us per request */
            scheduler_complete(&s, req);
            completed++;
        }
    }

    /* Test 2: Check latency-sensitive requests get priority */
    uint64_t p50, p99, max;
    scheduler_get_latency_stats(&s, &p50, &p99, &max);
    if (p99 <= 100) {
        printf("Test 1 (P99 latency %lu us): PASS\\n", p99);
        passed++;
    } else {
        printf("Test 1 (P99 latency %lu us): FAIL (target: <=100)\\n", p99);
    }

    /* Test 2: Throughput not completely starved */
    double throughput = scheduler_get_throughput(&s);
    if (throughput > 0) {
        printf("Test 2 (throughput %.2f): PASS\\n", throughput);
        passed++;
    } else {
        printf("Test 2 (throughput %.2f): FAIL (should be >0)\\n", throughput);
    }

    /* Test 3: All requests completed */
    if (completed == 1000) {
        printf("Test 3 (all %d completed): PASS\\n", completed);
        passed++;
    } else {
        printf("Test 3 (only %d completed): FAIL (expected 1000)\\n", completed);
    }

    /* Test 4: Priority ordering - latency requests dispatched first */
    scheduler_init(&s);
    s.current_time_us = 0;
    scheduler_submit(&s, 100, PRIORITY_THROUGHPUT, 0);
    scheduler_submit(&s, 200, PRIORITY_LATENCY, 50);
    scheduler_submit(&s, 300, PRIORITY_THROUGHPUT, 0);

    int first = scheduler_get_next(&s);
    if (first == 200) {
        printf("Test 4 (priority ordering): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (priority ordering): FAIL (expected 200, got %d)\\n", first);
    }

    /* Test 5: No starvation - throughput eventually served */
    scheduler_init(&s);
    s.current_time_us = 0;
    scheduler_submit(&s, 1, PRIORITY_THROUGHPUT, 0);
    for (int i = 2; i <= 10; i++) {
        scheduler_submit(&s, i, PRIORITY_LATENCY, 100);
    }

    int throughput_served = 0;
    for (int i = 0; i < 15; i++) {
        int req = scheduler_get_next(&s);
        if (req == 1) throughput_served = 1;
        if (req >= 0) scheduler_complete(&s, req);
    }

    if (throughput_served) {
        printf("Test 5 (no starvation): PASS\\n");
        passed++;
    } else {
        printf("Test 5 (no starvation): FAIL\\n");
    }

    printf("Score: %d/5\\n", passed);

    /* Performance test */
    struct timespec perf_ts_start, perf_ts_end;
        clock_gettime(CLOCK_MONOTONIC, &perf_ts_start);
    for (int perf_i = 0; perf_i < 1000; perf_i++) {
        scheduler_init(&s);
        s.current_time_us = 0;
        for (int j = 0; j < 100; j++) {
            scheduler_submit(&s, j, j % 2 == 0 ? PRIORITY_LATENCY : PRIORITY_THROUGHPUT, 100);
        }
        for (int j = 0; j < 100; j++) {
            int req = scheduler_get_next(&s);
            if (req >= 0) {
                s.current_time_us += 10;
                scheduler_complete(&s, req);
            }
        }
        scheduler_get_throughput(&s);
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
