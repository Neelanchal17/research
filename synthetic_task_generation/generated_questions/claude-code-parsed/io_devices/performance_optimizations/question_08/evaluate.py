#!/usr/bin/env python3
import sys
import os

# Add current directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from output_structure import Response_structure

"""
Evaluation script for: Performance Optimization Question 8: Batched Command Submission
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

#define MAX_BATCH_SIZE 64
#define MAX_COMMANDS 1024

struct command {
    int cmd_id;
    uint8_t data[64];
};

struct batched_queue {
    int max_batch;
    int max_delay_us;

    struct command batch[MAX_BATCH_SIZE];
    int batch_count;
    int next_cmd_id;

    int completed[MAX_COMMANDS];
    int completed_count;

    int total_commands;
    int total_submissions;
    uint64_t total_batch_size;
};

/* Simulated device submission */
static int sim_device_submit(struct command *batch, int count) {
    return count;  /* All commands accepted */
}

/* Student's implementation */
'''

TEST_HARNESS = '''
int main() {
    int passed = 0;
struct batched_queue q;

    /* Test 1: Burst workload - should batch efficiently */
    batch_init(&q, 32, 100);
    for (int i = 0; i < 100; i++) {
        uint8_t data[8] = {0};
        batch_submit_command(&q, data, 8);
    }
    batch_flush(&q);

    double efficiency = batch_get_efficiency(&q);
    if (efficiency >= 0.7) {
        printf("Test 1 (batch efficiency %.2f): PASS\\n", efficiency);
        passed++;
    } else {
        printf("Test 1 (batch efficiency %.2f): FAIL (target: >=0.7)\\n", efficiency);
    }

    /* Test 2: Check submission reduction */
    int submissions = batch_get_submission_count(&q);
    if (submissions <= 20) {  /* 100 cmds with batch 32 should be ~4 submissions */
        printf("Test 2 (submissions %d): PASS\\n", submissions);
        passed++;
    } else {
        printf("Test 2 (submissions %d): FAIL (target: <=20)\\n", submissions);
    }

    /* Test 3: Single command flush works */
    batch_init(&q, 32, 100);
    uint8_t data[8] = {0};
    batch_submit_command(&q, data, 8);
    int flushed = batch_flush(&q);
    if (flushed == 1 && batch_get_submission_count(&q) >= 1) {
        printf("Test 3 (single command flush): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (single command flush): FAIL\\n");
    }

    /* Test 4: Verify commands complete */
    batch_init(&q, 32, 100);
    for (int i = 0; i < 10; i++) {
        uint8_t cmd_data[8] = {0};
        batch_submit_command(&q, cmd_data, 8);
    }
    batch_flush(&q);

    int completed_ids[100];
    int completed = batch_poll_completions(&q, completed_ids, 100);
    if (completed == 10) {
        printf("Test 4 (completions %d): PASS\\n", completed);
        passed++;
    } else {
        printf("Test 4 (completions %d): FAIL (expected 10)\\n", completed);
    }

    /* Test 5: Auto-flush at max batch size */
    batch_init(&q, 8, 100);
    for (int i = 0; i < 24; i++) {  /* 3 full batches */
        uint8_t cmd_data[8] = {0};
        batch_submit_command(&q, cmd_data, 8);
    }
    /* Should have auto-submitted 3 batches */
    submissions = batch_get_submission_count(&q);
    if (submissions >= 3) {
        printf("Test 5 (auto-flush, %d submissions): PASS\\n", submissions);
        passed++;
    } else {
        printf("Test 5 (auto-flush, %d submissions): FAIL (expected >=3)\\n", submissions);
    }

    printf("Score: %d/5\\n", passed);

    /* Performance test */
    struct timespec perf_ts_start, perf_ts_end;
        clock_gettime(CLOCK_MONOTONIC, &perf_ts_start);
    for (int perf_i = 0; perf_i < 1000; perf_i++) {
        batch_init(&q, 32, 100);
        for (int j = 0; j < 100; j++) {
            uint8_t cmd_data[8] = {0};
            batch_submit_command(&q, cmd_data, 8);
        }
        batch_flush(&q);
        int ids[100];
        batch_poll_completions(&q, ids, 100);
        batch_get_efficiency(&q);
        batch_get_submission_count(&q);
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
