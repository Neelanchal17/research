#!/usr/bin/env python3
"""
Evaluation script for: Flash SSD Performance Optimization - Question 03
Compiles and runs the student's C code with the test harness.
"""

import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from output_structure import Response_structure

import subprocess
import tempfile
import os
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
    """Parse PERF_TIME from output."""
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

#define MAX_BUFFER_ENTRIES 64

typedef struct {
    int lba;
    char data[64];
} BufferEntry;

typedef struct {
    BufferEntry entries[MAX_BUFFER_ENTRIES];
    int count;
    int flushes;
    int coalesced_writes;
    int total_writes;
} WriteBuffer;
'''

TEST_HARNESS = '''
int main() {
    WriteBuffer buf;
    int passed = 0;
    buffer_init(&buf);

    buffer_add(&buf, 0, "A");
    buffer_add(&buf, 1, "B");
    buffer_add(&buf, 0, "A2");

    if (buf.count == 2) {
        printf("Test 1 (coalesce same LBA): PASS\\n"); passed++;
    } else {
        printf("Test 1 (coalesce same LBA): FAIL (count=%d)\\n", buf.count);
    }

    int idx = buffer_find(&buf, 0);
    if (idx >= 0 && strcmp(buf.entries[idx].data, "A2") == 0) {
        printf("Test 2 (updated data): PASS\\n"); passed++;
    } else {
        printf("Test 2 (updated data): FAIL\\n");
    }

    int flushed = buffer_flush(&buf);
    if (flushed == 2) {
        printf("Test 3 (flush count): PASS\\n"); passed++;
    } else {
        printf("Test 3 (flush count): FAIL\\n");
    }

    buffer_init(&buf);
    for (int i = 0; i < 100; i++) {
        buffer_add(&buf, i % 20, "data");
        if (buf.count >= MAX_BUFFER_ENTRIES) buffer_flush(&buf);
    }
    buffer_flush(&buf);

    double ratio = buffer_get_coalesce_ratio(&buf);
    if (ratio > 1.5) {
        printf("Test 4 (coalesce ratio > 1.5): PASS (%.2f)\\n", ratio); passed++;
    } else {
        printf("Test 4 (coalesce ratio > 1.5): FAIL (%.2f)\\n", ratio);
    }

    printf("Score: %d/4\\n", passed);

    // Performance test
    struct timespec perf_ts_start, perf_ts_end;
        clock_gettime(CLOCK_MONOTONIC, &perf_ts_start);
    for (int iter = 0; iter < 10000; iter++) {
        WriteBuffer perf_buf;
        buffer_init(&perf_buf);
        for (int i = 0; i < 100; i++) {
            buffer_add(&perf_buf, i % 20, "data");
            if (perf_buf.count >= MAX_BUFFER_ENTRIES) buffer_flush(&perf_buf);
        }
        buffer_flush(&perf_buf);
        buffer_get_coalesce_ratio(&perf_buf);
    }
    clock_gettime(CLOCK_MONOTONIC, &perf_ts_end);
    double perf_time = (perf_ts_end.tv_sec - perf_ts_start.tv_sec) + (perf_ts_end.tv_nsec - perf_ts_start.tv_nsec) / 1e9;
    printf("PERF_TIME: %f\\n", perf_time);

    return 0;
}
'''

def extract_c_code(response: str) -> str:
    """Extract C code from markdown code blocks or raw text."""
    # Try to find code in ```c ... ``` blocks
    pattern = r'```c\s*(.*?)```'
    matches = re.findall(pattern, response, re.DOTALL)
    if matches:
        return '\n'.join(matches)

    # Try to find code in ``` ... ``` blocks
    pattern = r'```\s*(.*?)```'
    matches = re.findall(pattern, response, re.DOTALL)
    if matches:
        return '\n'.join(matches)

    # Return raw response if no code blocks found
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


def run_code(code: str, tmpdir: str, name: str) -> tuple:
    """Compile and run code, return (output, success, error)."""
    full_code = HEADER_CODE + '\n' + code + '\n' + TEST_HARNESS
    src_file = os.path.join(tmpdir, f'{name}.c')
    exe_file = os.path.join(tmpdir, name)

    with open(src_file, 'w') as f:
        f.write(full_code)

    compile_result = subprocess.run(
        ['gcc', '-O2', '-o', exe_file, src_file, '-lm'],
        capture_output=True,
        text=True,
        timeout=30
    )

    if compile_result.returncode != 0:
        return (None, False, compile_result.stderr)

    try:
        run_result = subprocess.run(
            [exe_file],
            capture_output=True,
            text=True,
            timeout=60
        )
        return (run_result.stdout, True, None)
    except subprocess.TimeoutExpired:
        return (None, False, "Execution timed out")
    except Exception as e:
        return (None, False, str(e))


def evaluate_llm_response(response: Response_structure) -> tuple:
    """Evaluate the student's C code implementation with performance comparison."""
    student_code = extract_c_code(response.code)

    # Get reference code
    ref_code = get_reference_code()

    with tempfile.TemporaryDirectory() as tmpdir:
        # Run reference code first to get baseline timing
        ref_output, ref_success, ref_error = run_code(ref_code, tmpdir, 'reference')
        ref_time = parse_perf_time(ref_output) if ref_success else float('inf')

        # Run student code
        student_output, student_success, student_error = run_code(student_code, tmpdir, 'student')

        if not student_success:
            _result = {
                "score": 0.0,
                "compiled": False,
                "error": student_error
            }
            return (False, _result, 0.0, None)

        # Parse correctness score from output
        score_match = re.search(r'Score:\s*(\d+)/(\d+)', student_output)
        if not score_match:
            _result = {
                "score": 0.0,
                "compiled": True,
                "error": "Could not parse score from output",
                "output": student_output
            }
            return (False, _result, 0.0, None)

        passed = int(score_match.group(1))
        total = int(score_match.group(2))
        correctness_score = passed / total

        # Parse performance time
        student_time = parse_perf_time(student_output)

        # Calculate performance score based on ratio to reference
        if ref_time > 0 and student_time != float('inf'):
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

        _result = {
            "score": final_score,
            "correctness_score": correctness_score,
            "performance_score": perf_score,
            "passed": passed,
            "total": total,
            "compiled": True,
            "output": student_output,
            "student_time": student_time,
            "ref_time": ref_time,
            "time_ratio": ratio
        }
        _passed = final_score >= 0.5
        return (_passed, _result, final_score, None)


if __name__ == "__main__":
    # Test with a sample implementation
    test_code = '''
    // Sample implementation placeholder
    '''
    result = evaluate(test_code)
    print(f"Test result: {result}")
