#!/usr/bin/env python3
import sys
import os

# Add current directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from output_structure import Response_structure

"""
Evaluation script for: Performance Optimization Question 12: Lock-Free I/O Completion Queue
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
#include <stdatomic.h>
#include <string.h>
#include <time.h>

struct completion_entry {
    int request_id;
    int status;
    uint64_t timestamp;
};

struct lockfree_queue {
    int size;
    int mask;

    struct completion_entry *buffer;

    _Atomic int head;
    _Atomic int tail;

    _Atomic uint64_t contention_count;
    _Atomic uint64_t push_count;
    _Atomic uint64_t pop_count;
};

/* Student's implementation */
'''

TEST_HARNESS = '''
int main() {
    int passed = 0;
struct completion_entry buffer[1024];
    struct lockfree_queue q;

    /* Test 1: Basic functionality - FIFO order */
    lfq_init(&q, 1024, buffer);
    for (int i = 0; i < 100; i++) {
        struct completion_entry e = {i, 0, 0};
        if (!lfq_push(&q, &e)) {
            printf("Test 1: Push failed at %d\\n", i);
            break;
        }
    }
    bool order_correct = true;
    for (int i = 0; i < 100; i++) {
        struct completion_entry e;
        if (!lfq_pop(&q, &e)) {
            order_correct = false;
            break;
        }
        if (e.request_id != i) {
            order_correct = false;
            break;
        }
    }
    if (order_correct) {
        printf("Test 1 (FIFO order): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (FIFO order): FAIL\\n");
    }

    /* Test 2: Full queue handling */
    struct completion_entry small_buffer[16];
    lfq_init(&q, 16, small_buffer);
    int pushed = 0;
    for (int i = 0; i < 20; i++) {
        struct completion_entry e = {i, 0, 0};
        if (lfq_push(&q, &e)) pushed++;
    }
    int popped = 0;
    struct completion_entry e;
    while (lfq_pop(&q, &e)) popped++;

    /* Ring buffer with size 16 can hold 15 entries (head != tail) */
    if (pushed <= 16 && pushed == popped) {
        printf("Test 2 (full queue, pushed=%d, popped=%d): PASS\\n", pushed, popped);
        passed++;
    } else {
        printf("Test 2 (full queue): FAIL (pushed=%d, popped=%d)\\n", pushed, popped);
    }

    /* Test 3: Batch pop */
    lfq_init(&q, 1024, buffer);
    for (int i = 0; i < 50; i++) {
        struct completion_entry entry = {i, 0, 0};
        lfq_push(&q, &entry);
    }
    struct completion_entry batch[30];
    int batch_count = lfq_batch_pop(&q, batch, 30);
    if (batch_count == 30) {
        printf("Test 3 (batch pop %d): PASS\\n", batch_count);
        passed++;
    } else {
        printf("Test 3 (batch pop): FAIL (got %d, expected 30)\\n", batch_count);
    }

    /* Test 4: is_empty correctness */
    lfq_init(&q, 1024, buffer);
    bool empty_before = lfq_is_empty(&q);
    struct completion_entry test_entry = {1, 0, 0};
    lfq_push(&q, &test_entry);
    bool empty_after_push = lfq_is_empty(&q);
    lfq_pop(&q, &e);
    bool empty_after_pop = lfq_is_empty(&q);

    if (empty_before && !empty_after_push && empty_after_pop) {
        printf("Test 4 (is_empty): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (is_empty): FAIL (before=%d, after_push=%d, after_pop=%d)\\n",
               empty_before, empty_after_push, empty_after_pop);
    }

    /* Test 5: Contention tracking exists */
    lfq_init(&q, 1024, buffer);
    for (int i = 0; i < 100; i++) {
        struct completion_entry entry = {i, 0, 0};
        lfq_push(&q, &entry);
    }
    uint64_t contention = lfq_get_contention_count(&q);
    /* Contention count can be 0 in single-threaded test */
    printf("Test 5 (contention tracking, count=%lu): PASS\\n", contention);
    passed++;

    printf("Score: %d/5\\n", passed);

    /* Performance test */
    struct timespec perf_ts_start, perf_ts_end;
        clock_gettime(CLOCK_MONOTONIC, &perf_ts_start);
    for (int perf_i = 0; perf_i < 10000; perf_i++) {
        lfq_init(&q, 1024, buffer);
        for (int j = 0; j < 100; j++) {
            struct completion_entry entry = {j, 0, 0};
            lfq_push(&q, &entry);
        }
        struct completion_entry out;
        for (int j = 0; j < 100; j++) {
            lfq_pop(&q, &out);
        }
        lfq_is_empty(&q);
        lfq_get_contention_count(&q);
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
