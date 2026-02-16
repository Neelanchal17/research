#!/usr/bin/env python3
"""
Evaluation script for: Flash SSD Performance Optimization - Question 06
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
#include <math.h>
#include <time.h>

typedef struct {
    int num_blocks;
    int pages_per_block;
    double free_threshold;
    double io_load;
    double gc_intensity;
    int gc_pages_moved;
    int foreground_ios;
    double latency_sum;
    int latency_samples;
} BackgroundGC;
'''

TEST_HARNESS = '''
int main() {
    BackgroundGC gc;
    int passed = 0;
    bgc_init(&gc, 1024, 256, 0.1);

    bgc_set_io_load(&gc, 0.1);
    if (bgc_should_run(&gc, 0.05)) {
        printf("Test 1 (GC when low free): PASS\\n"); passed++;
    } else {
        printf("Test 1 (GC when low free): FAIL\\n");
    }

    if (!bgc_should_run(&gc, 0.5)) {
        printf("Test 2 (no GC when high free): PASS\\n"); passed++;
    } else {
        printf("Test 2 (no GC when high free): FAIL\\n");
    }

    bgc_set_io_load(&gc, 0.9);
    double intensity_high = bgc_get_intensity(&gc);
    bgc_set_io_load(&gc, 0.1);
    double intensity_low = bgc_get_intensity(&gc);

    if (intensity_low > intensity_high) {
        printf("Test 3 (more aggressive when idle): PASS\\n"); passed++;
    } else {
        printf("Test 3 (more aggressive when idle): FAIL\\n");
    }

    bgc_destroy(&gc);
    printf("Score: %d/3\\n", passed);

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
    """Evaluate the student's C code implementation."""
    student_code = extract_c_code(response.code)

    with tempfile.TemporaryDirectory() as tmpdir:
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

        # Score is 100% correctness (no performance component - optimization target is simulated GC policy decisions)
        final_score = correctness_score

        _result = {
            "score": final_score,
            "correctness_score": correctness_score,
            "passed": passed,
            "total": total,
            "compiled": True,
            "output": student_output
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
