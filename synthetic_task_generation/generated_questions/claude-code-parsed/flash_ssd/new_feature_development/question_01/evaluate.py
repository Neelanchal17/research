#!/usr/bin/env python3
"""
Evaluation script for: Flash SSD New Feature - Question 01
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
#include <time.h>

typedef struct {
    int64_t *l2p_map;
    int64_t *log_entries;
    int log_count;
    int num_pages;
    int checkpoint_interval;
    int writes_since_checkpoint;
    bool power_lost;
} PowerSafeFTL;
'''

TEST_HARNESS = '''
int main() {
    PowerSafeFTL ftl;
    int passed = 0;
    psftl_init(&ftl, 1000, 100);

    psftl_write(&ftl, 0, 100);
    psftl_write(&ftl, 1, 101);
    psftl_checkpoint(&ftl);

    if (psftl_get_mapping(&ftl, 0) == 100 && psftl_get_mapping(&ftl, 1) == 101) {
        printf("Test 1 (normal operation): PASS\\n"); passed++;
    } else {
        printf("Test 1 (normal operation): FAIL\\n");
    }

    psftl_init(&ftl, 1000, 100);
    psftl_write(&ftl, 0, 100);
    psftl_checkpoint(&ftl);
    psftl_write(&ftl, 1, 101);
    psftl_simulate_power_loss(&ftl);
    psftl_recover(&ftl);

    if (psftl_get_mapping(&ftl, 0) == 100) {
        printf("Test 2 (recovery works): PASS\\n"); passed++;
    } else {
        printf("Test 2 (recovery works): FAIL\\n");
    }

    psftl_init(&ftl, 1000, 100);
    for (int i = 0; i < 10; i++) {
        psftl_write(&ftl, i, i + 1000);
    }
    psftl_checkpoint(&ftl);
    psftl_simulate_power_loss(&ftl);
    psftl_recover(&ftl);

    bool all_correct = true;
    for (int i = 0; i < 10; i++) {
        if (psftl_get_mapping(&ftl, i) != i + 1000) all_correct = false;
    }
    if (all_correct) {
        printf("Test 3 (logging durability): PASS\\n"); passed++;
    } else {
        printf("Test 3 (logging durability): FAIL\\n");
    }

    // Test 4: Boundary condition - first and last page mapping
    psftl_destroy(&ftl);
    psftl_init(&ftl, 100, 10);
    psftl_write(&ftl, 0, 500);
    psftl_write(&ftl, 99, 599);
    if (psftl_get_mapping(&ftl, 0) == 500 && psftl_get_mapping(&ftl, 99) == 599) {
        printf("Test 4 (boundary pages): PASS\\n"); passed++;
    } else {
        printf("Test 4 (boundary pages): FAIL\\n");
    }

    // Test 5: Error handling - invalid page access
    psftl_destroy(&ftl);
    psftl_init(&ftl, 100, 10);
    int invalid_result = psftl_get_mapping(&ftl, -1);
    int invalid_result2 = psftl_get_mapping(&ftl, 100);
    if (invalid_result == -1 && invalid_result2 == -1) {
        printf("Test 5 (invalid page handling): PASS\\n"); passed++;
    } else {
        printf("Test 5 (invalid page handling): FAIL\\n");
    }

    // Test 6: Stress test - multiple overwrites and recovery
    psftl_destroy(&ftl);
    psftl_init(&ftl, 1000, 50);
    for (int i = 0; i < 100; i++) {
        psftl_write(&ftl, i % 10, i * 100);
    }
    psftl_checkpoint(&ftl);
    psftl_simulate_power_loss(&ftl);
    psftl_recover(&ftl);
    bool stress_correct = true;
    for (int i = 0; i < 10; i++) {
        int expected = (90 + i) * 100;
        if (psftl_get_mapping(&ftl, i) != expected) stress_correct = false;
    }
    if (stress_correct) {
        printf("Test 6 (stress overwrites): PASS\\n"); passed++;
    } else {
        printf("Test 6 (stress overwrites): FAIL\\n");
    }

    psftl_destroy(&ftl);

    // Test 7: Stress test - 1000 page writes with recovery
    psftl_init(&ftl, 10000, 500);
    for (int i = 0; i < 1000; i++) {
        psftl_write(&ftl, i % 500, i * 10 + 5000);
    }
    psftl_checkpoint(&ftl);
    psftl_simulate_power_loss(&ftl);
    psftl_recover(&ftl);
    bool stress_all_correct = true;
    // Check that last writes to each page are preserved
    for (int i = 0; i < 500; i++) {
        int expected_write_num = 999 - (999 - i) % 500;
        int expected = expected_write_num * 10 + 5000;
        if (i >= 0 && i < 500) {
            // Page i was last written at iteration (500 + i) or later
            // The last write to page i was at iteration: 500 + i if i < 500
            // Actually, i % 500 == i for i < 500, so page i written at i, i+500
            // Last write to page i is at iteration 500 + i
            expected = (500 + i) * 10 + 5000;
        }
        if (psftl_get_mapping(&ftl, i) != expected) {
            stress_all_correct = false;
            break;
        }
    }
    if (stress_all_correct) {
        printf("Test 7 (stress 1000 writes): PASS\\n"); passed++;
    } else {
        printf("Test 7 (stress 1000 writes): FAIL\\n");
    }
    psftl_destroy(&ftl);

    // Test 8: Large FTL lookup performance - 10000 pages
    psftl_init(&ftl, 10000, 1000);
    for (int i = 0; i < 10000; i++) {
        psftl_write(&ftl, i, i + 100000);
    }
    psftl_checkpoint(&ftl);
    bool large_lookup_ok = true;
    for (int i = 0; i < 10000; i++) {
        if (psftl_get_mapping(&ftl, i) != i + 100000) {
            large_lookup_ok = false;
            break;
        }
    }
    if (large_lookup_ok) {
        printf("Test 8 (10000 page FTL lookup): PASS\\n"); passed++;
    } else {
        printf("Test 8 (10000 page FTL lookup): FAIL\\n");
    }
    psftl_destroy(&ftl);

    // Test 9: Complex scenario - multiple checkpoint cycles with interleaved failures
    psftl_init(&ftl, 1000, 50);
    // First checkpoint cycle
    for (int i = 0; i < 100; i++) {
        psftl_write(&ftl, i, i + 1000);
    }
    psftl_checkpoint(&ftl);
    // Second set of writes
    for (int i = 0; i < 50; i++) {
        psftl_write(&ftl, i + 200, i + 2000);
    }
    psftl_checkpoint(&ftl);
    // Third set without checkpoint
    for (int i = 0; i < 25; i++) {
        psftl_write(&ftl, i + 400, i + 3000);
    }
    psftl_checkpoint(&ftl);
    psftl_simulate_power_loss(&ftl);
    psftl_recover(&ftl);
    bool complex_ok = (psftl_get_mapping(&ftl, 0) == 1000) &&
                      (psftl_get_mapping(&ftl, 99) == 1099) &&
                      (psftl_get_mapping(&ftl, 200) == 2000) &&
                      (psftl_get_mapping(&ftl, 249) == 2049) &&
                      (psftl_get_mapping(&ftl, 400) == 3000);
    if (complex_ok) {
        printf("Test 9 (multiple checkpoint cycles): PASS\\n"); passed++;
    } else {
        printf("Test 9 (multiple checkpoint cycles): FAIL\\n");
    }
    psftl_destroy(&ftl);

    printf("Score: %d/9\\n", passed);

    // Performance test
    struct timespec perf_ts_start, perf_ts_end;
        clock_gettime(CLOCK_MONOTONIC, &perf_ts_start);
    for (int iter = 0; iter < 5000; iter++) {
        PowerSafeFTL perf_ftl;
        psftl_init(&perf_ftl, 1000, 100);
        for (int i = 0; i < 50; i++) {
            psftl_write(&perf_ftl, i, i + 100);
        }
        psftl_checkpoint(&perf_ftl);
        psftl_get_mapping(&perf_ftl, 25);
        psftl_simulate_power_loss(&perf_ftl);
        psftl_recover(&perf_ftl);
        psftl_destroy(&perf_ftl);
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
