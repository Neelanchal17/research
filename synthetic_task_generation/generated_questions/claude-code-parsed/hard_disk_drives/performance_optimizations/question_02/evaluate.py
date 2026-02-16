#!/usr/bin/env python3
"""
Evaluation script for: Request Anticipation Algorithm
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
#include <time.h>

#define MAX_REQUESTS 1024
#define MAX_PROCESSES 64
#define HISTORY_SIZE 16

struct pending_request {
    int track;
    int process_id;
};

struct process_pattern {
    int recent_tracks[HISTORY_SIZE];
    int history_count;
};

struct anticipatory_scheduler {
    struct pending_request requests[MAX_REQUESTS];
    int num_requests;
    struct process_pattern patterns[MAX_PROCESSES];
    double wait_threshold_ms;
    int min_sequential_count;
};

/* Student's implementation */
'''

TEST_HARNESS = '''
int main() {
    struct anticipatory_scheduler sched;
    int passed = 0;

    /* Test 1: Sequential pattern detection */
    anticipatory_init(&sched, 5.0);
    for (int track = 100; track < 104; track++) {
        anticipatory_add_request(&sched, track, 1);
        anticipatory_update_patterns(&sched, 1, track);
    }
    if (anticipatory_should_wait(&sched, 100, 1)) {
        printf("Test 1 (sequential pattern detected): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (sequential pattern detected): FAIL\\n");
    }

    /* Test 2: Random pattern should not wait */
    anticipatory_init(&sched, 5.0);
    anticipatory_add_request(&sched, 500, 2);
    if (!anticipatory_should_wait(&sched, 500, 2)) {
        printf("Test 2 (random pattern - no wait): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (random pattern - no wait): FAIL\\n");
    }

    /* Test 3: Get next request (SSTF-like) */
    anticipatory_init(&sched, 5.0);
    anticipatory_add_request(&sched, 100, 1);
    anticipatory_add_request(&sched, 200, 2);
    anticipatory_add_request(&sched, 50, 3);
    int next_track, next_pid;
    anticipatory_get_next(&sched, 60, &next_track, &next_pid);
    if (next_track == 50) {
        printf("Test 3 (SSTF selection): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (SSTF selection): FAIL (got track %d)\\n", next_track);
    }

    /* Test 4: Pattern history update */
    anticipatory_init(&sched, 5.0);
    anticipatory_update_patterns(&sched, 0, 10);
    anticipatory_update_patterns(&sched, 0, 11);
    anticipatory_update_patterns(&sched, 0, 12);
    anticipatory_update_patterns(&sched, 0, 13);
    if (anticipatory_should_wait(&sched, 13, 0)) {
        printf("Test 4 (pattern history): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (pattern history): FAIL\\n");
    }

    printf("Score: %d/4\\n", passed);

    /* Performance test */
    struct timespec perf_ts_start, perf_ts_end;
        clock_gettime(CLOCK_MONOTONIC, &perf_ts_start);
    for (int iter = 0; iter < 10000; iter++) {
        struct anticipatory_scheduler perf_sched;
        anticipatory_init(&perf_sched, 5.0);
        for (int track = 100; track < 110; track++) {
            anticipatory_add_request(&perf_sched, track, 1);
            anticipatory_update_patterns(&perf_sched, 1, track);
        }
        anticipatory_should_wait(&perf_sched, 109, 1);
        int nt, np;
        anticipatory_get_next(&perf_sched, 100, &nt, &np);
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
