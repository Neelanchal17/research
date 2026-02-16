#!/usr/bin/env python3
import sys
import os

# Add current directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from output_structure import Response_structure

"""
Evaluation script for: New Feature Development Question 10: Add Asynchronous I/O Completion API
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

#define MAX_PENDING 256
#define MAX_CALLBACKS 64

#define OP_READ  0
#define OP_WRITE 1

#define STATUS_PENDING   0
#define STATUS_COMPLETED 1
#define STATUS_ERROR     2
#define STATUS_CANCELLED 3

typedef void (*io_callback_t)(int request_id, int status, void *data, int size);

struct async_request {
    int request_id;
    int op;
    uint64_t offset;
    uint32_t size;
    int status;
    uint8_t *data;
    io_callback_t callback;
    bool active;
    uint64_t submit_time;
    uint64_t complete_time;
};

struct completion {
    int request_id;
    int status;
    void *data;
    int size;
};

struct async_io_manager {
    struct async_request requests[MAX_PENDING];
    int next_request_id;
    int pending_count;
    uint64_t current_time;
};

/* Test helper */
static int callback_count = 0;
static int last_callback_rid = -1;
static int last_callback_status = -1;

void test_callback(int request_id, int status, void *data, int size) {
    callback_count++;
    last_callback_rid = request_id;
    last_callback_status = status;
}

/* Student's implementation */
'''

TEST_HARNESS = '''
int main() {
    int passed = 0;
struct async_io_manager mgr;

    /* Test 1: Async submit */
    async_init(&mgr);
    int rid = async_submit(&mgr, OP_READ, 0, 4096, NULL);
    if (rid >= 0 && async_get_pending_count(&mgr) > 0) {
        printf("Test 1 (async submit): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (async submit): FAIL (rid=%d, pending=%d)\\n",
               rid, async_get_pending_count(&mgr));
    }

    /* Test 2: Poll completions */
    async_init(&mgr);
    rid = async_submit(&mgr, OP_READ, 0, 4096, NULL);
    async_complete_request(&mgr, rid, STATUS_COMPLETED, NULL, 0);
    struct completion completions[10];
    int count = async_poll(&mgr, completions, 10, 0);
    if (count > 0 && completions[0].request_id == rid &&
        completions[0].status == STATUS_COMPLETED) {
        printf("Test 2 (poll): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (poll): FAIL (count=%d)\\n", count);
    }

    /* Test 3: Callback invoked */
    async_init(&mgr);
    callback_count = 0;
    rid = async_submit(&mgr, OP_READ, 0, 4096, test_callback);
    async_complete_request(&mgr, rid, STATUS_COMPLETED, NULL, 0);
    async_poll(&mgr, completions, 10, 0);  /* Trigger callback processing */
    if (callback_count > 0 && last_callback_rid == rid) {
        printf("Test 3 (callback): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (callback): FAIL (count=%d)\\n", callback_count);
    }

    /* Test 4: Wait for request */
    async_init(&mgr);
    rid = async_submit(&mgr, OP_READ, 0, 4096, NULL);
    async_complete_request(&mgr, rid, STATUS_COMPLETED, NULL, 0);
    int status;
    void *data;
    bool completed = async_wait(&mgr, rid, 1000, &status, &data);
    if (completed && status == STATUS_COMPLETED) {
        printf("Test 4 (wait): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (wait): FAIL (completed=%d, status=%d)\\n", completed, status);
    }

    /* Test 5: Cancel pending */
    async_init(&mgr);
    rid = async_submit(&mgr, OP_READ, 0, 4096, NULL);
    bool cancelled = async_cancel(&mgr, rid);
    if (cancelled) {
        printf("Test 5 (cancel): PASS\\n");
        passed++;
    } else {
        printf("Test 5 (cancel): FAIL\\n");
    }

    /* Test 6: Multiple pending requests */
    async_init(&mgr);
    async_submit(&mgr, OP_READ, 0, 4096, NULL);
    async_submit(&mgr, OP_READ, 4096, 4096, NULL);
    async_submit(&mgr, OP_WRITE, 8192, 4096, NULL);
    if (async_get_pending_count(&mgr) == 3) {
        printf("Test 6 (multiple pending): PASS\\n");
        passed++;
    } else {
        printf("Test 6 (multiple pending): FAIL (pending=%d)\\n",
               async_get_pending_count(&mgr));
    }

    /* Test 7: Stress test - 500 submit/complete cycles */
    async_init(&mgr);
    int submit_success = 0, complete_success = 0;
    for (int i = 0; i < 500; i++) {
        rid = async_submit(&mgr, i % 2, i * 4096, 4096, NULL);
        if (rid >= 0) {
            submit_success++;
            async_complete_request(&mgr, rid, STATUS_COMPLETED, NULL, 0);
            int cnt = async_poll(&mgr, completions, 10, 0);
            if (cnt > 0) complete_success++;
        }
    }
    if (submit_success == 500 && complete_success == 500) {
        printf("Test 7 (500 submit/complete): PASS\\n");
        passed++;
    } else {
        printf("Test 7 (500 submit/complete): FAIL (submit=%d, complete=%d)\\n",
               submit_success, complete_success);
    }

    /* Test 8: Many pending - fill queue with 256 requests */
    async_init(&mgr);
    int filled = 0;
    for (int i = 0; i < MAX_PENDING; i++) {
        if (async_submit(&mgr, OP_READ, i * 4096, 4096, NULL) >= 0) {
            filled++;
        }
    }
    if (filled == MAX_PENDING && async_get_pending_count(&mgr) == MAX_PENDING) {
        printf("Test 8 (fill queue): PASS\\n");
        passed++;
    } else {
        printf("Test 8 (fill queue): FAIL (filled=%d, pending=%d)\\n",
               filled, async_get_pending_count(&mgr));
    }

    /* Test 9: Cancel stress - 1000 cancel operations */
    async_init(&mgr);
    int cancel_success = 0;
    for (int i = 0; i < 1000; i++) {
        rid = async_submit(&mgr, OP_READ, 0, 4096, NULL);
        if (rid >= 0 && async_cancel(&mgr, rid)) {
            cancel_success++;
        }
    }
    if (cancel_success == 1000 && async_get_pending_count(&mgr) == 0) {
        printf("Test 9 (1000 cancels): PASS\\n");
        passed++;
    } else {
        printf("Test 9 (1000 cancels): FAIL (cancelled=%d, pending=%d)\\n",
               cancel_success, async_get_pending_count(&mgr));
    }

    /* Test 10: Callback with completion - verify all callbacks fired */
    async_init(&mgr);
    callback_count = 0;
    int expected_callbacks = 100;
    for (int i = 0; i < expected_callbacks; i++) {
        rid = async_submit(&mgr, OP_READ, i * 4096, 4096, test_callback);
        async_complete_request(&mgr, rid, STATUS_COMPLETED, NULL, 0);
    }
    async_poll(&mgr, completions, MAX_PENDING, 0);
    if (callback_count == expected_callbacks) {
        printf("Test 10 (100 callbacks): PASS\\n");
        passed++;
    } else {
        printf("Test 10 (100 callbacks): FAIL (callbacks=%d)\\n", callback_count);
    }

    printf("Score: %d/10\\n", passed);

    /* Performance test */
    struct timespec perf_ts_start, perf_ts_end;
        clock_gettime(CLOCK_MONOTONIC, &perf_ts_start);
    for (int perf_i = 0; perf_i < 10000; perf_i++) {
        async_init(&mgr);
        for (int j = 0; j < 10; j++) {
            rid = async_submit(&mgr, j % 2, j * 4096, 4096, NULL);
            async_complete_request(&mgr, rid, STATUS_COMPLETED, NULL, 0);
        }
        async_poll(&mgr, completions, 10, 0);
        async_get_pending_count(&mgr);
        rid = async_submit(&mgr, OP_READ, 0, 4096, NULL);
        async_cancel(&mgr, rid);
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
