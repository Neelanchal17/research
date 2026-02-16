#!/usr/bin/env python3
"""
Evaluation script for: Optimized Disk I/O Scheduler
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
#define SECTORS_PER_TRACK 100

struct disk_request {
    int track;
    int sector;
    double deadline;  /* Deadline in milliseconds, 0 = no deadline */
    double arrival_time;
};

struct disk_scheduler {
    struct disk_request requests[MAX_REQUESTS];
    int num_requests;
    int num_tracks;
    int rpm;
    double seek_time_per_track_ms;
    double rotation_time_ms;
};

struct scheduler_stats {
    double total_time;
    int total_seek_distance;
    int deadline_misses;
};

/* Student's implementation */
'''

TEST_HARNESS = '''
int main() {
    struct disk_scheduler sched;
    struct scheduler_stats stats;
    int passed = 0;

    /* Test 1: Basic initialization and request handling */
    scheduler_init(&sched, 10000, 7200);
    scheduler_add_request(&sched, 1000, 50, 20);
    scheduler_add_request(&sched, 500, 25, 15);
    scheduler_add_request(&sched, 8000, 10, 100);
    scheduler_add_request(&sched, 1200, 30, 25);
    scheduler_add_request(&sched, 450, 80, 12);
    scheduler_add_request(&sched, 7500, 60, 95);

    if (sched.num_requests == 6) {
        printf("Test 1 (add requests): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (add requests): FAIL (expected 6, got %d)\\n", sched.num_requests);
    }

    /* Test 2: Process all and check total time */
    scheduler_process_all(&sched, 0, 0, &stats);
    double baseline_time = 150.0;
    if (stats.total_time < baseline_time) {
        printf("Test 2 (total time %.2f < %.2f): PASS\\n", stats.total_time, baseline_time);
        passed++;
    } else {
        printf("Test 2 (total time %.2f >= %.2f): FAIL\\n", stats.total_time, baseline_time);
    }

    /* Test 3: Check deadline handling - should minimize deadline misses */
    scheduler_init(&sched, 10000, 7200);
    scheduler_add_request(&sched, 500, 25, 15);
    scheduler_add_request(&sched, 450, 80, 12);
    scheduler_add_request(&sched, 1000, 50, 20);
    scheduler_add_request(&sched, 1200, 30, 25);
    scheduler_process_all(&sched, 0, 0, &stats);
    if (stats.deadline_misses == 0) {
        printf("Test 3 (no deadline misses): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (deadline misses %d): FAIL\\n", stats.deadline_misses);
    }

    /* Test 4: Get next request returns valid values */
    scheduler_init(&sched, 10000, 7200);
    scheduler_add_request(&sched, 100, 50, 0);
    int next_track, next_sector;
    scheduler_get_next(&sched, 0, 0, &next_track, &next_sector);
    if (next_track == 100 && next_sector == 50) {
        printf("Test 4 (get next): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (get next): FAIL (got track=%d, sector=%d)\\n", next_track, next_sector);
    }

    printf("Score: %d/4\\n", passed);

    /* Performance test */
    struct timespec perf_ts_start, perf_ts_end;
        clock_gettime(CLOCK_MONOTONIC, &perf_ts_start);
    for (int iter = 0; iter < 10000; iter++) {
        struct disk_scheduler perf_sched;
        struct scheduler_stats perf_stats;
        scheduler_init(&perf_sched, 10000, 7200);
        scheduler_add_request(&perf_sched, 1000, 50, 20);
        scheduler_add_request(&perf_sched, 500, 25, 15);
        scheduler_add_request(&perf_sched, 8000, 10, 100);
        scheduler_add_request(&perf_sched, 1200, 30, 25);
        scheduler_add_request(&perf_sched, 450, 80, 12);
        scheduler_add_request(&perf_sched, 7500, 60, 95);
        scheduler_process_all(&perf_sched, 0, 0, &perf_stats);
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
