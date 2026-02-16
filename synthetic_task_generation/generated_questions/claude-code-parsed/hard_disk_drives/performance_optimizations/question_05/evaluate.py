#!/usr/bin/env python3
"""
Evaluation script for: Deadline I/O Scheduler
Compiles and runs the student's C code with the test harness.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from output_structure import Response_structure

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
#include <stdint.h>
#include <stdbool.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include <time.h>

#define MAX_REQUESTS 1024

struct io_request {
    int track;
    int is_read;
    double arrival_time;
    int req_id;
};

struct deadline_scheduler {
    struct io_request read_queue[MAX_REQUESTS];
    struct io_request write_queue[MAX_REQUESTS];
    int num_reads;
    int num_writes;
    double read_deadline_ms;
    double write_deadline_ms;
    double current_time;
    int request_counter;
    int total_requests;
    int deadline_violations;
    double total_read_latency;
    double total_write_latency;
    int reads_completed;
    int writes_completed;
};

struct deadline_stats {
    int total_requests;
    int deadline_violations;
    double avg_read_latency;
    double avg_write_latency;
};

/* Student's implementation */
'''

TEST_HARNESS = '''
int main() {
    struct deadline_scheduler sched;
    struct deadline_stats stats;
    int passed = 0;

    /* Test 1: Basic request handling */
    deadline_init(&sched, 500, 5000);
    deadline_add_request(&sched, 1000, 1);  /* read */
    deadline_add_request(&sched, 100, 0);   /* write */
    deadline_add_request(&sched, 500, 1);   /* read */
    deadline_add_request(&sched, 1500, 0);  /* write */
    deadline_add_request(&sched, 200, 1);   /* read */

    double current_time = 0;
    int current_track = 0;
    int next_track, is_read;
    while (1) {
        deadline_get_next(&sched, current_time, current_track, &next_track, &is_read);
        if (next_track < 0) break;
        current_track = next_track;
        current_time += 10;
    }

    deadline_get_stats(&sched, &stats);
    if (stats.deadline_violations == 0) {
        printf("Test 1 (no deadline violations): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (deadline violations %d): FAIL\\n", stats.deadline_violations);
    }

    /* Test 2: Check latency tracking */
    deadline_init(&sched, 500, 5000);
    deadline_add_request(&sched, 100, 1);
    deadline_add_request(&sched, 200, 1);
    deadline_add_request(&sched, 300, 1);

    current_time = 0;
    current_track = 0;
    while (1) {
        deadline_get_next(&sched, current_time, current_track, &next_track, &is_read);
        if (next_track < 0) break;
        current_track = next_track;
        current_time += 10;
    }

    deadline_get_stats(&sched, &stats);
    if (stats.avg_read_latency < 500 && stats.avg_read_latency > 0) {
        printf("Test 2 (avg read latency %.2f): PASS\\n", stats.avg_read_latency);
        passed++;
    } else {
        printf("Test 2 (avg read latency %.2f): FAIL\\n", stats.avg_read_latency);
    }

    /* Test 3: Check write latency */
    deadline_init(&sched, 500, 5000);
    deadline_add_request(&sched, 100, 0);
    deadline_add_request(&sched, 200, 0);

    current_time = 0;
    current_track = 0;
    while (1) {
        deadline_get_next(&sched, current_time, current_track, &next_track, &is_read);
        if (next_track < 0) break;
        current_track = next_track;
        current_time += 10;
    }

    deadline_get_stats(&sched, &stats);
    if (stats.avg_write_latency < 5000 && stats.avg_write_latency > 0) {
        printf("Test 3 (avg write latency %.2f): PASS\\n", stats.avg_write_latency);
        passed++;
    } else {
        printf("Test 3 (avg write latency %.2f): FAIL\\n", stats.avg_write_latency);
    }

    /* Test 4: Total requests processed */
    deadline_init(&sched, 500, 5000);
    deadline_add_request(&sched, 100, 1);
    deadline_add_request(&sched, 200, 0);
    deadline_add_request(&sched, 300, 1);
    deadline_add_request(&sched, 400, 0);

    current_time = 0;
    current_track = 0;
    while (1) {
        deadline_get_next(&sched, current_time, current_track, &next_track, &is_read);
        if (next_track < 0) break;
        current_track = next_track;
        current_time += 10;
    }

    deadline_get_stats(&sched, &stats);
    if (stats.total_requests == 4) {
        printf("Test 4 (total requests %d): PASS\\n", stats.total_requests);
        passed++;
    } else {
        printf("Test 4 (total requests %d): FAIL\\n", stats.total_requests);
    }

    printf("Score: %d/4\\n", passed);

    /* Performance test */
    struct timespec perf_ts_start, perf_ts_end;
        clock_gettime(CLOCK_MONOTONIC, &perf_ts_start);
    for (int iter = 0; iter < 10000; iter++) {
        struct deadline_scheduler perf_sched;
        struct deadline_stats perf_stats;
        deadline_init(&perf_sched, 500, 5000);
        deadline_add_request(&perf_sched, 1000, 1);
        deadline_add_request(&perf_sched, 100, 0);
        deadline_add_request(&perf_sched, 500, 1);
        deadline_add_request(&perf_sched, 1500, 0);
        deadline_add_request(&perf_sched, 200, 1);
        double pt = 0;
        int pt_track = 0, pt_next, pt_read;
        while (1) {
            deadline_get_next(&perf_sched, pt, pt_track, &pt_next, &pt_read);
            if (pt_next < 0) break;
            pt_track = pt_next;
            pt += 10;
        }
    }
    clock_gettime(CLOCK_MONOTONIC, &perf_ts_end);
    double perf_time = (perf_ts_end.tv_sec - perf_ts_start.tv_sec) + (perf_ts_end.tv_nsec - perf_ts_start.tv_nsec) / 1e9;
    printf("PERF_TIME: %f\\n", perf_time);

    return passed >= 2 ? 0 : 1;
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
    response_text = response.code

    student_code = extract_c_code(response_text)
    reference_code = get_reference_code()

    student_full_code = HEADER_CODE + '\n' + student_code + '\n' + TEST_HARNESS
    reference_full_code = HEADER_CODE + '\n' + reference_code + '\n' + TEST_HARNESS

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
    test_response = Response_structure(code="test")
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")
