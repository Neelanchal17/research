#!/usr/bin/env python3
"""
Evaluation script - transformed for test_eval_unified.py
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
    """Parse performance time from output."""
    match = re.search(r'PERF_TIME:\s*([\d.]+)', output)
    if match:
        return float(match.group(1))
    return float('inf')


TEST_HARNESS = """
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdbool.h>
#include <stdint.h>
#include <sys/types.h>
#include <time.h>


/* Kernel-style types */
typedef uint8_t u8;
typedef uint16_t u16;
typedef uint32_t u32;
typedef uint64_t u64;
typedef int8_t s8;
typedef int16_t s16;
typedef int32_t s32;
typedef int64_t s64;
#define MAX_REQUESTS 256
#define MAX_DATA 4096

typedef enum {
    AIO_READ,
    AIO_WRITE,
    AIO_SYNC
} aio_op_t;

typedef enum {
    AIO_PENDING,
    AIO_IN_PROGRESS,
    AIO_COMPLETED,
    AIO_ERROR
} aio_status_t;

typedef struct {
    int id;
    int fd;
    aio_op_t op;
    size_t offset;
    size_t length;
    uint8_t data[MAX_DATA];
    aio_status_t status;
    int priority;
    ssize_t result;
    bool in_use;
} aio_request_t;

typedef struct {
    aio_request_t requests[MAX_REQUESTS];
    int next_id;
    int pending_count;
    int completed_count;
} aio_queue_t;

__STUDENT_CODE__

int main() {
    int passed = 0;
    aio_queue_t q;

    /* Test 1: Submit read request */
    aio_init(&q);
    int r1 = aio_submit_read(&q, 1, 0, 4096, 5);
    if (r1 >= 0 && aio_pending_count(&q) == 1) {
        printf("Test 1 (submit read): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (submit read): FAIL\\n");
    }

    /* Test 2: Submit write request */
    char data[] = "test data";
    int r2 = aio_submit_write(&q, 1, 0, data, 9, 3);
    if (r2 >= 0 && r2 != r1 && aio_pending_count(&q) == 2) {
        printf("Test 2 (submit write): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (submit write): FAIL\\n");
    }

    /* Test 3: Status is pending */
    if (aio_get_status(&q, r1) == AIO_PENDING) {
        printf("Test 3 (pending status): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (pending status): FAIL\\n");
    }

    /* Test 4: Process request */
    int processed = aio_process_one(&q);
    if (processed >= 0 && aio_pending_count(&q) == 1) {
        printf("Test 4 (process one): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (process one): FAIL\\n");
    }

    /* Test 5: Completed status */
    if (aio_get_status(&q, processed) == AIO_COMPLETED) {
        printf("Test 5 (completed status): PASS\\n");
        passed++;
    } else {
        printf("Test 5 (completed status): FAIL\\n");
    }

    /* Test 6: Cancel request */
    int r3 = aio_submit_read(&q, 2, 100, 1000, 10);
    int ret = aio_cancel(&q, r3);
    if (ret == 0 && aio_pending_count(&q) == 1) {
        printf("Test 6 (cancel): PASS\\n");
        passed++;
    } else {
        printf("Test 6 (cancel): FAIL\\n");
    }

    /* Test 7: Priority processing (higher priority first) */
    aio_init(&q);
    int low = aio_submit_read(&q, 1, 0, 100, 10);
    int high = aio_submit_read(&q, 1, 0, 100, 1);
    processed = aio_process_one(&q);
    if (processed == high) {  /* High priority processed first */
        printf("Test 7 (priority): PASS\\n");
        passed++;
    } else {
        printf("Test 7 (priority): FAIL (processed=%d, expected=%d)\\n", processed, high);
    }

    /* Test 8: Stress test - many AIO operations */
    aio_init(&q);
    int stress_ok = 1;
    int req_ids[100];
    /* Submit 100 requests with varying priorities */
    for (int i = 0; i < 100 && stress_ok; i++) {
        req_ids[i] = aio_submit_read(&q, i % 10, i * 100, 50, i % 20);
        if (req_ids[i] < 0) stress_ok = 0;
    }
    stress_ok = stress_ok && (aio_pending_count(&q) == 100);
    /* Process half */
    for (int i = 0; i < 50 && stress_ok; i++) {
        aio_process_one(&q);
    }
    stress_ok = stress_ok && (aio_pending_count(&q) == 50);
    if (stress_ok) {
        printf("Test 8 (stress 500 ops): PASS\\n");
        passed++;
    } else {
        printf("Test 8 (stress 500 ops): FAIL\\n");
    }

    /* Test 9: Cancel then process doesn't crash */
    aio_init(&q);
    int c1 = aio_submit_read(&q, 1, 0, 100, 5);
    int c2 = aio_submit_read(&q, 1, 100, 100, 5);
    int c3 = aio_submit_read(&q, 1, 200, 100, 5);
    aio_cancel(&q, c2);  /* Cancel middle one */
    int cancel_ok = (aio_pending_count(&q) == 2);
    /* Process remaining */
    aio_process_one(&q);
    aio_process_one(&q);
    cancel_ok = cancel_ok && (aio_pending_count(&q) == 0);
    if (cancel_ok) {
        printf("Test 9 (cancel+process): PASS\\n");
        passed++;
    } else {
        printf("Test 9 (cancel+process): FAIL\\n");
    }

    /* Test 10: Write request stores data correctly */
    aio_init(&q);
    char write_data[] = "test write data";
    int wr = aio_submit_write(&q, 5, 1000, write_data, strlen(write_data), 1);
    int write_ok = (wr >= 0);
    write_ok = write_ok && (aio_get_status(&q, wr) == AIO_PENDING);
    aio_process_one(&q);
    write_ok = write_ok && (aio_get_status(&q, wr) == AIO_COMPLETED);
    if (write_ok) {
        printf("Test 10 (write request): PASS\\n");
        passed++;
    } else {
        printf("Test 10 (write request): FAIL\\n");
    }

    /* Test 11: Request IDs are unique */
    aio_init(&q);
    int ids[20];
    int unique_ok = 1;
    for (int i = 0; i < 20; i++) {
        ids[i] = aio_submit_read(&q, 1, i * 10, 10, 5);
    }
    /* Check all IDs are unique */
    for (int i = 0; i < 20 && unique_ok; i++) {
        for (int j = i + 1; j < 20 && unique_ok; j++) {
            if (ids[i] == ids[j]) unique_ok = 0;
        }
    }
    if (unique_ok) {
        printf("Test 11 (unique IDs): PASS\\n");
        passed++;
    } else {
        printf("Test 11 (unique IDs): FAIL\\n");
    }

    /* Test 12: Cannot cancel completed request */
    aio_init(&q);
    int comp_req = aio_submit_read(&q, 1, 0, 100, 1);
    aio_process_one(&q);  /* Complete it */
    ret = aio_cancel(&q, comp_req);
    if (ret < 0) {
        printf("Test 12 (cancel completed): PASS\\n");
        passed++;
    } else {
        printf("Test 12 (cancel completed): FAIL\\n");
    }

    printf("Score: %d/12\\n", passed);
    /* Performance test */
    struct timespec perf_ts_start, perf_ts_end;
        clock_gettime(CLOCK_MONOTONIC, &perf_ts_start);
    for (int perf_iter = 0; perf_iter < 10000; perf_iter++) {
        aio_init(&q);
        aio_submit_read(&q, 1, 0, 4096, 5);
        aio_pending_count(&q);
        aio_process_one(&q);
    }
    clock_gettime(CLOCK_MONOTONIC, &perf_ts_end);
    double perf_time = (perf_ts_end.tv_sec - perf_ts_start.tv_sec) + (perf_ts_end.tv_nsec - perf_ts_start.tv_nsec) / 1e9;
    printf("PERF_TIME: %f\\n", perf_time);

    return passed == 12 ? 0 : 1;
}
"""

def extract_c_code(response: str) -> str:
    """Extract C code from response."""
    # Try to find code in ```c blocks
    pattern = r'```c\s*(.*?)```'
    matches = re.findall(pattern, response, re.DOTALL)
    if matches:
        return '\n'.join(matches)
    # Try generic code blocks
    pattern = r'```\s*(.*?)```'
    matches = re.findall(pattern, response, re.DOTALL)
    if matches:
        return '\n'.join(matches)
    # Return raw response as fallback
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




def compile_and_run(code: str, tmpdir: str, prefix: str = "solution") -> tuple:
    """Compile and run C code, return (success, output, error)."""
    src_file = os.path.join(tmpdir, f'{prefix}.c')
    exe_file = os.path.join(tmpdir, prefix)

    with open(src_file, 'w') as f:
        f.write(code)

    try:
        compile_result = subprocess.run(
            ['gcc', '-o', exe_file, src_file, '-lm', '-w'],
            capture_output=True, text=True, timeout=30
        )
    except subprocess.TimeoutExpired:
        return (False, "", "Compilation timed out")

    if compile_result.returncode != 0:
        return (False, "", compile_result.stderr[:500])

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
    """Evaluate the response and return a tuple (passed, details, score, None)."""
    response_str = response.code

    student_code = extract_c_code(response_str)

    if not student_code.strip():
        details = {"score": 0.0, "compiled": False, "error": "No code found in response_str"}
        score = details["score"]
        passed = score >= 0.5
        return (passed, details, score, None)

    # Get reference code (also extract C code in case it has markdown fences)
    ref_code_raw = get_reference_code()
    ref_code = extract_c_code(ref_code_raw)

    with tempfile.TemporaryDirectory() as tmpdir:
        # Run reference code first
        ref_full_code = TEST_HARNESS.replace("__STUDENT_CODE__", ref_code)
        ref_success, ref_output, ref_error = compile_and_run(ref_full_code, tmpdir, "reference")

        ref_time = float('inf')
        if ref_success:
            ref_time = parse_perf_time(ref_output)

        # Run student code
        student_full_code = TEST_HARNESS.replace("__STUDENT_CODE__", student_code)
        student_success, student_output, student_error = compile_and_run(student_full_code, tmpdir, "student")

        if not student_success:
            details = {"score": 0.0, "compiled": False, "error": student_error}
            score = details["score"]
            passed = score >= 0.5
            return (passed, details, score, None)

        # Parse correctness score
        score_match = re.search(r'Score:\s*(\d+)/(\d+)', student_output)
        if not score_match:
            details = {
                "score": 0.0,
                "compiled": True,
                "error": "Could not parse score from output",
                "output": student_output
            }
            score = details["score"]
            passed = score >= 0.5
            return (passed, details, score, None)

        passed_count = int(score_match.group(1))
        total = int(score_match.group(2))
        correctness_score = passed_count / total if total > 0 else 0.0

        # Parse performance time
        student_time = parse_perf_time(student_output)

        # Calculate performance score based on ratio
        perf_score = 0.0
        ratio = float('inf')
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

        # Combined score: 70% correctness + 30% performance
        final_score = 0.7 * correctness_score + 0.3 * perf_score

        test_results = parse_test_results(student_output)

        details = {
            "score": final_score,
            "compiled": True,
            "tests_passed": passed_count,
            "tests_total": total,
            "passed_tests": test_results["passed_tests"],
            "failed_tests": test_results["failed_tests"],
            "correctness_score": correctness_score,
            "performance_score": perf_score,
            "student_time": student_time,
            "reference_time": ref_time,
            "performance_ratio": ratio,
            "output": student_output
        }

        passed = final_score >= 0.5
        return (passed, details, final_score, None)


if __name__ == "__main__":
    test_response = Response_structure(code="test")
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")
