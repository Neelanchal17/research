#!/usr/bin/env python3
"""
Evaluation script for: Flash SSD Performance Optimization - Question 01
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
    int *valid_counts;
    uint64_t *last_access_time;
    int num_blocks;
    int pages_per_block;
    uint64_t host_writes;
    uint64_t flash_writes;
} OptimizedGC;
'''

TEST_HARNESS = '''
int main() {
    OptimizedGC gc;
    int passed = 0;
    gc_init(&gc, 16, 64);

    // Note: gc_update_valid_count uses += to add delta to existing count
    // Initialize ALL blocks to 64 valid pages (full) to avoid uninitialized blocks
    for (int i = 0; i < 16; i++) {
        gc_update_valid_count(&gc, i, 64);  // Add 64 to start, making blocks full
        gc_record_access(&gc, i, 100);       // Recent access time
    }

    // Now set up specific valid counts by directly assigning
    // (since gc_update_valid_count adds to existing, we set directly for clarity)
    gc.valid_counts[0] = 10;   // Block 0: 10 valid, 54 invalid
    gc.valid_counts[1] = 32;   // Block 1: 32 valid, 32 invalid
    gc.valid_counts[2] = 32;   // Block 2: 32 valid, 32 invalid
    gc.valid_counts[3] = 32;   // Block 3: 32 valid, 32 invalid
    gc.valid_counts[4] = 32;   // Block 4: 32 valid, 32 invalid
    gc.valid_counts[5] = 32;   // Block 5: 32 valid, 32 invalid
    gc.valid_counts[6] = 32;   // Block 6: 32 valid, 32 invalid
    gc.valid_counts[7] = 60;   // Block 7: 60 valid, 4 invalid
    // Blocks 8-15 remain at 64 valid (full, no invalid pages)

    // Set up access times for cost-benefit calculation
    gc_record_access(&gc, 0, 100);  // age = 0 at current_time=100
    gc_record_access(&gc, 1, 90);   // age = 10
    gc_record_access(&gc, 2, 80);   // age = 20
    gc_record_access(&gc, 3, 70);   // age = 30
    gc_record_access(&gc, 4, 60);   // age = 40
    gc_record_access(&gc, 5, 50);   // age = 50
    gc_record_access(&gc, 6, 40);   // age = 60
    gc_record_access(&gc, 7, 30);   // age = 70

    // Cost-benefit scores at current_time=100:
    // Block 0: age=0, invalid=54, valid=10 -> (0*54)/(1+10) = 0
    // Block 1: age=10, invalid=32, valid=32 -> (10*32)/(1+32) = 9.7
    // Block 2: age=20, invalid=32, valid=32 -> (20*32)/(1+32) = 19.4
    // Block 3: age=30, invalid=32, valid=32 -> (30*32)/(1+32) = 29.1
    // Block 4: age=40, invalid=32, valid=32 -> (40*32)/(1+32) = 38.8
    // Block 5: age=50, invalid=32, valid=32 -> (50*32)/(1+32) = 48.5
    // Block 6: age=60, invalid=32, valid=32 -> (60*32)/(1+32) = 58.2
    // Block 7: age=70, invalid=4, valid=60 -> (70*4)/(1+60) = 4.6
    // Block 8-15: invalid=0, skipped
    // Best victim is Block 6 with highest score (58.2)
    int victim = gc_select_victim_costbenefit(&gc, 100);
    if (victim == 6) {
        printf("Test 1 (cost-benefit selection): PASS\\n"); passed++;
    } else {
        printf("Test 1 (cost-benefit selection): FAIL (got %d, expected 6)\\n", victim);
    }

    gc.host_writes = 1000;
    gc.flash_writes = 1800;
    double waf = gc_get_waf(&gc);
    if (fabs(waf - 1.8) < 0.01) {
        printf("Test 2 (WAF calculation): PASS\\n"); passed++;
    } else {
        printf("Test 2 (WAF calculation): FAIL (got %.2f)\\n", waf);
    }

    gc_destroy(&gc);
    printf("Score: %d/2\\n", passed);

    // Performance test
    struct timespec perf_ts_start, perf_ts_end;
        clock_gettime(CLOCK_MONOTONIC, &perf_ts_start);
    for (int iter = 0; iter < 10000; iter++) {
        OptimizedGC perf_gc;
        gc_init(&perf_gc, 16, 64);
        for (int i = 0; i < 16; i++) {
            gc_update_valid_count(&perf_gc, i, 64);
            gc_record_access(&perf_gc, i, 100);
        }
        perf_gc.valid_counts[0] = 10;
        perf_gc.valid_counts[6] = 32;
        gc_record_access(&perf_gc, 6, 40);
        gc_select_victim_costbenefit(&perf_gc, 100);
        perf_gc.host_writes = 1000;
        perf_gc.flash_writes = 1800;
        gc_get_waf(&perf_gc);
        gc_destroy(&perf_gc);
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
