#!/usr/bin/env python3
import sys
import os

# Add current directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from output_structure import Response_structure

"""
Evaluation script for: New Feature Development Question 8: Add Multi-Path I/O Support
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
#include <limits.h>
#include <time.h>

#define MAX_PATHS 16
#define MAX_ID_LEN 32

#define POLICY_ROUND_ROBIN 0
#define POLICY_LEAST_QUEUE 1
#define POLICY_FAILOVER    2

struct path_info {
    char path_id[MAX_ID_LEN];
    int priority;
    bool healthy;
    int queue_depth;
    uint64_t bytes_transferred;
    int io_count;
    bool active;
};

struct multipath_io {
    struct path_info paths[MAX_PATHS];
    int path_count;
    int policy;
    int rr_index;
};

/* Student's implementation */
'''

TEST_HARNESS = '''
int main() {
    int passed = 0;
struct multipath_io mp;

    /* Test 1: Round-robin selection */
    mpio_init(&mp, POLICY_ROUND_ROBIN);
    mpio_add_path(&mp, "p1");
    mpio_add_path(&mp, "p2");
    int p1_count = 0, p2_count = 0;
    for (int i = 0; i < 4; i++) {
        const char *path = mpio_select_path(&mp);
        if (path && strcmp(path, "p1") == 0) p1_count++;
        else if (path && strcmp(path, "p2") == 0) p2_count++;
    }
    if (p1_count == 2 && p2_count == 2) {
        printf("Test 1 (round-robin): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (round-robin): FAIL (p1=%d, p2=%d)\\n", p1_count, p2_count);
    }

    /* Test 2: Failover - primary path first */
    mpio_init(&mp, POLICY_FAILOVER);
    mpio_add_path(&mp, "p1");
    mpio_add_path(&mp, "p2");
    mpio_set_path_priority(&mp, "p1", 1);
    mpio_set_path_priority(&mp, "p2", 2);
    const char *path = mpio_select_path(&mp);
    if (path && strcmp(path, "p1") == 0) {
        printf("Test 2 (failover primary): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (failover primary): FAIL (path=%s)\\n", path ? path : "NULL");
    }

    /* Test 3: Failover - switch to secondary on failure */
    mpio_mark_path_failed(&mp, "p1");
    path = mpio_select_path(&mp);
    if (path && strcmp(path, "p2") == 0) {
        printf("Test 3 (failover switch): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (failover switch): FAIL (path=%s)\\n", path ? path : "NULL");
    }

    /* Test 4: Recovery - path comes back */
    mpio_mark_path_healthy(&mp, "p1");
    char active[MAX_PATHS][MAX_ID_LEN];
    int count = mpio_get_active_paths(&mp, active, MAX_PATHS);
    bool found_p1 = false;
    for (int i = 0; i < count; i++) {
        if (strcmp(active[i], "p1") == 0) found_p1 = true;
    }
    if (found_p1) {
        printf("Test 4 (recovery): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (recovery): FAIL\\n");
    }

    /* Test 5: No paths returns NULL */
    mpio_init(&mp, POLICY_ROUND_ROBIN);
    path = mpio_select_path(&mp);
    if (path == NULL) {
        printf("Test 5 (no paths): PASS\\n");
        passed++;
    } else {
        printf("Test 5 (no paths): FAIL (path=%s)\\n", path);
    }

    /* Test 6: Remove path */
    mpio_init(&mp, POLICY_ROUND_ROBIN);
    mpio_add_path(&mp, "p1");
    mpio_add_path(&mp, "p2");
    mpio_remove_path(&mp, "p1");
    count = mpio_get_active_paths(&mp, active, MAX_PATHS);
    if (count == 1 && strcmp(active[0], "p2") == 0) {
        printf("Test 6 (remove path): PASS\\n");
        passed++;
    } else {
        printf("Test 6 (remove path): FAIL (count=%d)\\n", count);
    }

    /* Test 7: Stress test - 500 path selections */
    mpio_init(&mp, POLICY_ROUND_ROBIN);
    mpio_add_path(&mp, "p1");
    mpio_add_path(&mp, "p2");
    mpio_add_path(&mp, "p3");
    mpio_add_path(&mp, "p4");
    int selections[4] = {0};
    for (int i = 0; i < 500; i++) {
        path = mpio_select_path(&mp);
        if (path) {
            if (strcmp(path, "p1") == 0) selections[0]++;
            else if (strcmp(path, "p2") == 0) selections[1]++;
            else if (strcmp(path, "p3") == 0) selections[2]++;
            else if (strcmp(path, "p4") == 0) selections[3]++;
        }
    }
    /* Round robin should distribute evenly */
    int balanced = 1;
    for (int i = 0; i < 4; i++) {
        if (selections[i] < 100) balanced = 0;  /* At least 100 each */
    }
    if (balanced) {
        printf("Test 7 (500 RR selections): PASS\\n");
        passed++;
    } else {
        printf("Test 7 (500 RR selections): FAIL (p1=%d,p2=%d,p3=%d,p4=%d)\\n",
               selections[0], selections[1], selections[2], selections[3]);
    }

    /* Test 8: Failover with multiple failures */
    mpio_init(&mp, POLICY_FAILOVER);
    mpio_add_path(&mp, "primary");
    mpio_add_path(&mp, "secondary");
    mpio_add_path(&mp, "tertiary");
    mpio_set_path_priority(&mp, "primary", 1);
    mpio_set_path_priority(&mp, "secondary", 2);
    mpio_set_path_priority(&mp, "tertiary", 3);
    mpio_mark_path_failed(&mp, "primary");
    mpio_mark_path_failed(&mp, "secondary");
    path = mpio_select_path(&mp);
    if (path && strcmp(path, "tertiary") == 0) {
        printf("Test 8 (multi-failover): PASS\\n");
        passed++;
    } else {
        printf("Test 8 (multi-failover): FAIL (path=%s)\\n", path ? path : "NULL");
    }

    /* Test 9: All paths failed returns NULL */
    mpio_mark_path_failed(&mp, "tertiary");
    path = mpio_select_path(&mp);
    if (path == NULL) {
        printf("Test 9 (all paths failed): PASS\\n");
        passed++;
    } else {
        printf("Test 9 (all paths failed): FAIL (path=%s)\\n", path);
    }

    /* Test 10: Rapid fail/recover cycles - 1000 cycles */
    mpio_init(&mp, POLICY_ROUND_ROBIN);
    mpio_add_path(&mp, "cycle_path");
    int recovered = 0;
    for (int i = 0; i < 1000; i++) {
        mpio_mark_path_failed(&mp, "cycle_path");
        if (mpio_select_path(&mp) == NULL) {
            mpio_mark_path_healthy(&mp, "cycle_path");
            if (mpio_select_path(&mp) != NULL) recovered++;
        }
    }
    if (recovered == 1000) {
        printf("Test 10 (1000 fail/recover): PASS\\n");
        passed++;
    } else {
        printf("Test 10 (1000 fail/recover): FAIL (recovered=%d)\\n", recovered);
    }

    printf("Score: %d/10\\n", passed);

    /* Performance test */
    struct timespec perf_ts_start, perf_ts_end;
        clock_gettime(CLOCK_MONOTONIC, &perf_ts_start);
    for (int perf_i = 0; perf_i < 10000; perf_i++) {
        mpio_init(&mp, POLICY_ROUND_ROBIN);
        mpio_add_path(&mp, "perf_p1");
        mpio_add_path(&mp, "perf_p2");
        mpio_add_path(&mp, "perf_p3");
        mpio_add_path(&mp, "perf_p4");
        for (int j = 0; j < 10; j++) {
            mpio_select_path(&mp);
        }
        mpio_mark_path_failed(&mp, "perf_p1");
        mpio_select_path(&mp);
        mpio_mark_path_healthy(&mp, "perf_p1");
        mpio_get_active_paths(&mp, active, MAX_PATHS);
        mpio_remove_path(&mp, "perf_p2");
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
