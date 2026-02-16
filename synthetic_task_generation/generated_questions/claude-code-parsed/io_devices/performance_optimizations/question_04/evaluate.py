#!/usr/bin/env python3
import sys
import os

# Add current directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from output_structure import Response_structure

"""
Evaluation script for: Performance Optimization Question 4: I/O Request Merging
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

#define MAX_PENDING_REQUESTS 256

struct io_request {
    uint64_t offset;
    uint32_t size;
    bool is_read;
    int request_id;
};

struct merged_request {
    uint64_t offset;
    uint32_t size;
    bool is_read;
    int original_ids[MAX_PENDING_REQUESTS];
    int original_count;
};

struct io_merger {
    uint32_t max_merge_size;
    uint32_t max_gap;

    struct io_request pending[MAX_PENDING_REQUESTS];
    int pending_count;
    int next_request_id;

    uint64_t total_submitted;
    uint64_t total_merged;
    uint64_t total_merged_size;
};

/* Student's implementation */
'''

TEST_HARNESS = '''
int main() {
    int passed = 0;
struct io_merger m;
    struct merged_request output[256];

    /* Test 1: Sequential read merging */
    merger_init(&m, 65536, 0);
    for (int i = 0; i < 100; i++) {
        merger_submit(&m, i * 4096, 4096, true);
    }
    int merged_count = merger_flush(&m, output, 256);
    double ratio = merger_get_merge_ratio(&m);
    if (ratio >= 5.0) {
        printf("Test 1 (sequential merge ratio %.2f): PASS\\n", ratio);
        passed++;
    } else {
        printf("Test 1 (sequential merge ratio %.2f): FAIL (target: >=5.0)\\n", ratio);
    }

    /* Test 2: Check merged request sizes */
    merger_init(&m, 65536, 0);
    for (int i = 0; i < 100; i++) {
        merger_submit(&m, i * 4096, 4096, true);
    }
    merger_flush(&m, output, 256);
    double avg_size = merger_get_avg_request_size(&m);
    if (avg_size >= 20480) {
        printf("Test 2 (avg merged size %.0f): PASS\\n", avg_size);
        passed++;
    } else {
        printf("Test 2 (avg merged size %.0f): FAIL (target: >=20480)\\n", avg_size);
    }

    /* Test 3: Mixed read/write - should not merge across R/W boundary */
    merger_init(&m, 65536, 0);
    merger_submit(&m, 0, 4096, true);     /* Read */
    merger_submit(&m, 4096, 4096, false); /* Write - should not merge */
    merged_count = merger_flush(&m, output, 256);
    if (merged_count >= 2) {
        printf("Test 3 (R/W boundary, %d merged): PASS\\n", merged_count);
        passed++;
    } else {
        printf("Test 3 (R/W boundary, %d merged): FAIL (should be >=2)\\n", merged_count);
    }

    /* Test 4: Gap tolerance test */
    merger_init(&m, 65536, 4096);  /* Allow 4KB gap */
    merger_submit(&m, 0, 4096, true);
    merger_submit(&m, 8192, 4096, true);  /* 4KB gap */
    merged_count = merger_flush(&m, output, 256);
    if (merged_count == 1) {
        printf("Test 4 (gap tolerance, merged to 1): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (gap tolerance, %d requests): FAIL (should merge to 1)\\n", merged_count);
    }

    /* Test 5: Max size limit */
    merger_init(&m, 16384, 0);  /* Max 16KB */
    for (int i = 0; i < 10; i++) {
        merger_submit(&m, i * 4096, 4096, true);  /* 40KB total */
    }
    merged_count = merger_flush(&m, output, 256);
    /* Should create multiple merged requests due to size limit */
    if (merged_count >= 2 && merged_count <= 4) {
        printf("Test 5 (max size limit, %d merged): PASS\\n", merged_count);
        passed++;
    } else {
        printf("Test 5 (max size limit, %d merged): FAIL (expected 2-4)\\n", merged_count);
    }

    printf("Score: %d/5\\n", passed);

    /* Performance test */
    struct timespec perf_ts_start, perf_ts_end;
        clock_gettime(CLOCK_MONOTONIC, &perf_ts_start);
    for (int perf_i = 0; perf_i < 1000; perf_i++) {
        merger_init(&m, 65536, 0);
        for (int j = 0; j < 100; j++) {
            merger_submit(&m, j * 4096, 4096, true);
        }
        merger_flush(&m, output, 256);
        merger_get_merge_ratio(&m);
        merger_get_avg_request_size(&m);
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
