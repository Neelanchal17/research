#!/usr/bin/env python3
import sys
import os

# Add current directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from output_structure import Response_structure

"""
Evaluation script for: New Feature Development Question 12: Add I/O Prioritization Framework
Compiles and runs the student's C code with the test harness.
"""

import subprocess
import tempfile
import re

HEADER_CODE = '''
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <stdbool.h>
#include <string.h>
#include <time.h>

#define MAX_PRIORITY_LEVELS 8
#define MAX_QUEUED_IOS 256
#define MAX_PROCESSES 64

struct io_request {
    int request_id;
    int pid;
    int priority;
    char data[64];
    bool valid;
};

struct priority_queue {
    struct io_request requests[MAX_QUEUED_IOS];
    int head;
    int tail;
    int count;
};

struct process_priority {
    int pid;
    int default_priority;
    bool active;
};

struct priority_stats {
    int submitted;
    int completed;
    uint64_t total_latency_us;
};

struct priority_manager {
    int num_levels;
    struct priority_queue queues[MAX_PRIORITY_LEVELS];
    struct process_priority processes[MAX_PROCESSES];
    int process_count;
    int next_request_id;
    struct priority_stats stats[MAX_PRIORITY_LEVELS];
    int weights[MAX_PRIORITY_LEVELS];
    int weight_counters[MAX_PRIORITY_LEVELS];
};

/* Student's implementation */
'''

TEST_HARNESS = '''
int main() {
    int passed = 0;
struct priority_manager pm;

    /* Test 1: Priority ordering - highest priority first */
    priomgr_init(&pm, 4);
    priomgr_submit_io(&pm, 1, "LOW", 3);
    priomgr_submit_io(&pm, 2, "HIGH", 0);
    priomgr_submit_io(&pm, 3, "MED", 1);
    struct io_request req;
    bool found = priomgr_get_next_io(&pm, &req);
    if (found && strcmp(req.data, "HIGH") == 0) {
        printf("Test 1 (priority ordering): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (priority ordering): FAIL (data=%s)\\n",
               found ? req.data : "none");
    }

    /* Test 2: Process default priority */
    priomgr_init(&pm, 4);
    priomgr_set_process_priority(&pm, 1, 0);
    priomgr_submit_io(&pm, 1, "REQ", -1);  /* Use default */
    int depths[4];
    priomgr_get_queue_depths(&pm, depths);
    if (depths[0] == 1) {
        printf("Test 2 (process default): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (process default): FAIL (depth[0]=%d)\\n", depths[0]);
    }

    /* Test 3: Queue depths tracking */
    priomgr_init(&pm, 4);
    for (int i = 0; i < 10; i++) {
        priomgr_submit_io(&pm, 1, "REQ", i % 4);
    }
    priomgr_get_queue_depths(&pm, depths);
    bool all_present = true;
    for (int i = 0; i < 4; i++) {
        if (depths[i] == 0) all_present = false;
    }
    if (all_present) {
        printf("Test 3 (queue depths): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (queue depths): FAIL\\n");
    }

    /* Test 4: Stats by priority */
    priomgr_init(&pm, 4);
    priomgr_submit_io(&pm, 1, "REQ", 0);
    struct priority_stats stats[4];
    priomgr_get_stats_by_priority(&pm, stats);
    if (stats[0].submitted == 1) {
        printf("Test 4 (priority stats): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (priority stats): FAIL (submitted=%d)\\n", stats[0].submitted);
    }

    /* Test 5: Empty queue returns false */
    priomgr_init(&pm, 4);
    found = priomgr_get_next_io(&pm, &req);
    if (!found) {
        printf("Test 5 (empty queue): PASS\\n");
        passed++;
    } else {
        printf("Test 5 (empty queue): FAIL\\n");
    }

    /* Test 6: Strict priority - process all high before low */
    priomgr_init(&pm, 4);
    priomgr_submit_io(&pm, 1, "LOW1", 3);
    priomgr_submit_io(&pm, 1, "LOW2", 3);
    priomgr_submit_io(&pm, 1, "HIGH1", 0);
    priomgr_submit_io(&pm, 1, "HIGH2", 0);
    char first_two[2][64];
    priomgr_get_next_io(&pm, &req);
    strcpy(first_two[0], req.data);
    priomgr_get_next_io(&pm, &req);
    strcpy(first_two[1], req.data);
    if (strncmp(first_two[0], "HIGH", 4) == 0 &&
        strncmp(first_two[1], "HIGH", 4) == 0) {
        printf("Test 6 (strict priority): PASS\\n");
        passed++;
    } else {
        printf("Test 6 (strict priority): FAIL (%s, %s)\\n",
               first_two[0], first_two[1]);
    }

    /* Test 7: Stress test - 500 I/O submissions */
    priomgr_init(&pm, 4);
    int submit_success = 0;
    for (int i = 0; i < 500; i++) {
        char data[64];
        sprintf(data, "REQ_%d", i);
        int rid = priomgr_submit_io(&pm, i % 64, data, i % 4);
        if (rid >= 0) submit_success++;
    }
    if (submit_success == 500) {
        printf("Test 7 (500 submits): PASS\\n");
        passed++;
    } else {
        printf("Test 7 (500 submits): FAIL (success=%d)\\n", submit_success);
    }

    /* Test 8: Priority ordering with large batch - 1000 IOs */
    priomgr_init(&pm, 4);
    /* Submit 250 at each priority level */
    for (int p = 3; p >= 0; p--) {
        for (int i = 0; i < 250; i++) {
            char data[64];
            sprintf(data, "P%d_%d", p, i);
            priomgr_submit_io(&pm, 1, data, p);
        }
    }
    /* First 250 should all be priority 0 */
    int p0_first = 0;
    for (int i = 0; i < 250; i++) {
        if (priomgr_get_next_io(&pm, &req) && req.priority == 0) {
            p0_first++;
        }
    }
    if (p0_first == 250) {
        printf("Test 8 (1000 IO ordering): PASS\\n");
        passed++;
    } else {
        printf("Test 8 (1000 IO ordering): FAIL (p0_first=%d)\\n", p0_first);
    }

    /* Test 9: Multiple processes - priority isolation */
    priomgr_init(&pm, 4);
    priomgr_set_process_priority(&pm, 100, 0);  /* High priority process */
    priomgr_set_process_priority(&pm, 200, 3);  /* Low priority process */
    for (int i = 0; i < 50; i++) {
        priomgr_submit_io(&pm, 100, "HIGH_PROC", -1);
        priomgr_submit_io(&pm, 200, "LOW_PROC", -1);
    }
    priomgr_get_queue_depths(&pm, depths);
    if (depths[0] == 50 && depths[3] == 50) {
        printf("Test 9 (process isolation): PASS\\n");
        passed++;
    } else {
        printf("Test 9 (process isolation): FAIL (d0=%d, d3=%d)\\n",
               depths[0], depths[3]);
    }

    /* Test 10: Stats accumulation under load */
    priomgr_init(&pm, 4);
    for (int i = 0; i < 1000; i++) {
        priomgr_submit_io(&pm, 1, "STAT_TEST", i % 4);
    }
    priomgr_get_stats_by_priority(&pm, stats);
    int total_submitted = 0;
    for (int i = 0; i < 4; i++) {
        total_submitted += stats[i].submitted;
    }
    if (total_submitted == 1000) {
        printf("Test 10 (stats under load): PASS\\n");
        passed++;
    } else {
        printf("Test 10 (stats under load): FAIL (total=%d)\\n", total_submitted);
    }

    printf("Score: %d/10\\n", passed);

    /* Performance test */
    struct timespec perf_ts_start, perf_ts_end;
        clock_gettime(CLOCK_MONOTONIC, &perf_ts_start);
    for (int perf_i = 0; perf_i < 5000; perf_i++) {
        priomgr_init(&pm, 4);
        priomgr_set_process_priority(&pm, 1, 0);
        priomgr_set_process_priority(&pm, 2, 1);
        for (int j = 0; j < 20; j++) {
            priomgr_submit_io(&pm, j % 3, "PERF_DATA", j % 4);
        }
        for (int j = 0; j < 10; j++) {
            priomgr_get_next_io(&pm, &req);
        }
        priomgr_get_queue_depths(&pm, depths);
        priomgr_get_stats_by_priority(&pm, stats);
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


def get_reference_code():
    """Load reference code from ref_answer.py"""
    ref_answer_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'ref_answer', 'ref_answer.py')
    import importlib.util
    spec = importlib.util.spec_from_file_location("ref_answer", ref_answer_path)
    ref_module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(ref_module)
    return ref_module.get_reference_answer()


def parse_perf_time(output: str) -> float:
    """Parse PERF_TIME from output."""
    match = re.search(r'PERF_TIME:\s*([\d.]+)', output)
    if match:
        return float(match.group(1))
    return float('inf')


def compile_and_run_code(student_code: str) -> tuple:
    """Compile and run student code, returning (success, output, score)."""
    full_code = HEADER_CODE + '\n' + student_code + '\n' + TEST_HARNESS

    with tempfile.TemporaryDirectory() as tmpdir:
        src_file = os.path.join(tmpdir, 'solution.c')
        exe_file = os.path.join(tmpdir, 'solution')

        with open(src_file, 'w') as f:
            f.write(full_code)

        compile_result = subprocess.run(
            ['gcc', '-o', exe_file, src_file, '-lm', '-O2'],
            capture_output=True,
            text=True,
            timeout=30
        )

        if compile_result.returncode != 0:
            return (False, compile_result.stderr, 0.0, None)

        try:
            run_result = subprocess.run(
                [exe_file],
                capture_output=True,
                text=True,
                timeout=30
            )
            output = run_result.stdout

            score_match = re.search(r'Score:\s*(\d+)/(\d+)', output)
            if score_match:
                passed = int(score_match.group(1))
                total = int(score_match.group(2))
                return (True, output, passed / total, None)
            else:
                return (True, output, 0.0, "Could not parse score")
        except subprocess.TimeoutExpired:
            return (False, "Execution timed out", 0.0, None)
        except Exception as e:
            return (False, str(e), 0.0, None)


def evaluate_llm_response(response: Response_structure) -> tuple:
    """Evaluate the student's C code implementation."""
    # Extract the response field
    response_text = response.code

    student_code = extract_c_code(response_text)

    # Run student code
    success, output, correctness_score, error = compile_and_run_code(student_code)

    if not success:
        _score = 0.0
        _passed = _score >= 0.7
        _result = {
            "score": 0.0,
            "compiled": False,
            "error": output
        }
        return (_passed, _result, _score, None)

    # Get student performance time
    student_perf_time = parse_perf_time(output)

    # Run reference code for performance comparison
    try:
        ref_code = get_reference_code()
        ref_success, ref_output, ref_correctness, _ = compile_and_run_code(ref_code)
        if ref_success:
            ref_perf_time = parse_perf_time(ref_output)
        else:
            ref_perf_time = student_perf_time  # Fallback
    except Exception:
        ref_perf_time = student_perf_time  # Fallback

    # Calculate performance score
    if ref_perf_time > 0 and student_perf_time < float('inf'):
        perf_ratio = student_perf_time / ref_perf_time
        if perf_ratio <= 1.5:
            perf_score = 1.0
        elif perf_ratio <= 2.0:
            perf_score = 0.75
        elif perf_ratio <= 3.0:
            perf_score = 0.5
        else:
            perf_score = 0.0
    else:
        perf_score = 0.0

    # Combined score: 70% correctness + 30% performance
    _score = 0.7 * correctness_score + 0.3 * perf_score
    _passed = _score >= 0.7

    score_match = re.search(r'Score:\s*(\d+)/(\d+)', output)
    passed_count = int(score_match.group(1)) if score_match else 0
    total_count = int(score_match.group(2)) if score_match else 10

    _result = {
        "score": _score,
        "correctness_score": correctness_score,
        "performance_score": perf_score,
        "passed": passed_count,
        "total": total_count,
        "compiled": True,
        "output": output,
        "student_perf_time": student_perf_time,
        "reference_perf_time": ref_perf_time
    }
    return (_passed, _result, _score, None)


if __name__ == "__main__":
    test_response = Response_structure(code="test")
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")
