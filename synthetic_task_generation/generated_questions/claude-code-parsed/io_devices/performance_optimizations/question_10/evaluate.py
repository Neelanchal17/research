#!/usr/bin/env python3
import sys
import os

# Add current directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from output_structure import Response_structure

"""
Evaluation script for: Performance Optimization Question 10: I/O Priority Queue with Deadline Scheduling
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
#define SLACK_BUCKETS 10

struct deadline_request {
    int request_id;
    uint64_t deadline_us;
    uint32_t size;
    uint64_t submit_time_us;
    uint64_t complete_time_us;
    bool completed;
    bool deadline_met;
};

struct deadline_scheduler {
    struct deadline_request requests[MAX_REQUESTS];
    int request_count;

    int heap[MAX_REQUESTS];
    int heap_size;

    int completed_count;
    int deadline_misses;
    int slack_histogram[SLACK_BUCKETS];
};

/* Student's implementation */
'''

TEST_HARNESS = '''
int main() {
    int passed = 0;
struct deadline_scheduler s;

    /* Test 1: EDF ordering */
    deadline_init(&s);
    deadline_submit(&s, 1, 200, 100);
    deadline_submit(&s, 2, 100, 100);  /* Earlier deadline */
    deadline_submit(&s, 3, 150, 100);

    int next = deadline_get_next(&s, 0);
    if (next == 2) {  /* Earliest deadline first */
        printf("Test 1 (EDF ordering): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (EDF ordering): FAIL (expected 2, got %d)\\n", next);
    }

    /* Test 2: Deadline tracking - met */
    deadline_complete(&s, 2, 90);  /* Complete before deadline */
    double miss_rate = deadline_get_miss_rate(&s);
    if (miss_rate == 0.0) {
        printf("Test 2 (deadline met): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (deadline met): FAIL (miss rate %.2f)\\n", miss_rate);
    }

    /* Test 3: Deadline miss detection */
    next = deadline_get_next(&s, 100);  /* Get request 3 (deadline 150) */
    deadline_complete(&s, next, 250);   /* Complete after deadline */
    miss_rate = deadline_get_miss_rate(&s);
    if (miss_rate > 0) {
        printf("Test 3 (deadline miss detected, rate %.2f): PASS\\n", miss_rate);
        passed++;
    } else {
        printf("Test 3 (deadline miss detected): FAIL\\n");
    }

    /* Test 4: Slack histogram populated */
    int histogram[SLACK_BUCKETS];
    deadline_get_slack_histogram(&s, histogram);
    int total_entries = 0;
    for (int i = 0; i < SLACK_BUCKETS; i++) {
        total_entries += histogram[i];
    }
    if (total_entries > 0) {
        printf("Test 4 (slack histogram, %d entries): PASS\\n", total_entries);
        passed++;
    } else {
        printf("Test 4 (slack histogram): FAIL\\n");
    }

    /* Test 5: Multiple requests with various deadlines */
    deadline_init(&s);
    for (int i = 0; i < 100; i++) {
        deadline_submit(&s, i, 100 + i * 10, 50);  /* Deadlines 100-1090 */
    }

    uint64_t current_time = 0;
    int last_deadline = -1;
    bool order_correct = true;
    for (int i = 0; i < 100; i++) {
        int req = deadline_get_next(&s, current_time);
        if (req >= 0) {
            int expected_deadline = 100 + req * 10;
            if (last_deadline > expected_deadline) {
                order_correct = false;
            }
            last_deadline = expected_deadline;
            current_time += 5;  /* 5us per request */
            deadline_complete(&s, req, current_time);
        }
    }

    if (order_correct && deadline_get_miss_rate(&s) < 0.1) {
        printf("Test 5 (bulk EDF, miss rate %.2f): PASS\\n", deadline_get_miss_rate(&s));
        passed++;
    } else {
        printf("Test 5 (bulk EDF): FAIL (order=%d, miss=%.2f)\\n",
               order_correct, deadline_get_miss_rate(&s));
    }

    printf("Score: %d/5\\n", passed);

    /* Performance test */
    struct timespec perf_ts_start, perf_ts_end;
        clock_gettime(CLOCK_MONOTONIC, &perf_ts_start);
    for (int perf_i = 0; perf_i < 1000; perf_i++) {
        deadline_init(&s);
        for (int j = 0; j < 100; j++) {
            deadline_submit(&s, j, 100 + j * 10, 50);
        }
        uint64_t ct = 0;
        for (int j = 0; j < 100; j++) {
            int req = deadline_get_next(&s, ct);
            if (req >= 0) {
                ct += 5;
                deadline_complete(&s, req, ct);
            }
        }
        deadline_get_miss_rate(&s);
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
