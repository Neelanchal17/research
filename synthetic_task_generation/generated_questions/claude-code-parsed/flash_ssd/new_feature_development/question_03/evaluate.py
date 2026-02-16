#!/usr/bin/env python3
"""
Evaluation script for: Flash SSD New Feature - Question 03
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

typedef struct {
    uint64_t total_reads;
    uint64_t total_writes;
    uint64_t total_erases;
    uint32_t *block_erases;
    int read_errors;
    int write_errors;
    int erase_errors;
    int num_blocks;
    int pe_limit;
} SMARTMonitor;
'''

TEST_HARNESS = '''
int main() {
    SMARTMonitor sm;
    int passed = 0;
    smart_init(&sm, 100, 256, 1000);

    for (int i = 0; i < 100; i++) {
        smart_record_erase(&sm, 0);
    }
    double health = smart_get_health_pct(&sm);
    if (health >= 89 && health <= 91) {
        printf("Test 1 (health tracking): PASS\\n"); passed++;
    } else {
        printf("Test 1 (health tracking): FAIL (health=%.2f)\\n", health);
    }

    smart_init(&sm, 100, 256, 1000);
    smart_record_error(&sm, "read_error", 0);
    smart_record_error(&sm, "write_error", 1);

    if (sm.read_errors == 1 && sm.write_errors == 1) {
        printf("Test 2 (error tracking): PASS\\n"); passed++;
    } else {
        printf("Test 2 (error tracking): FAIL\\n");
    }

    smart_init(&sm, 100, 256, 1000);
    for (int i = 0; i < 500; i++) {
        smart_record_erase(&sm, 0);
    }
    int remaining = smart_get_remaining_life_days(&sm, 10);

    if (remaining > 0) {
        printf("Test 3 (life estimate): PASS\\n"); passed++;
    } else {
        printf("Test 3 (life estimate): FAIL\\n");
    }

    // Test 4: Boundary condition - block at PE limit
    smart_destroy(&sm);
    smart_init(&sm, 100, 256, 1000);
    for (int i = 0; i < 1000; i++) {
        smart_record_erase(&sm, 0);
    }
    health = smart_get_health_pct(&sm);
    if (health <= 1.0) {
        printf("Test 4 (health at PE limit): PASS\\n"); passed++;
    } else {
        printf("Test 4 (health at PE limit): FAIL (health=%.2f)\\n", health);
    }

    // Test 5: Error handling - invalid block access and erase error tracking
    smart_destroy(&sm);
    smart_init(&sm, 100, 256, 1000);
    smart_record_erase(&sm, -1);  // Invalid block
    smart_record_erase(&sm, 100);  // Out of range
    smart_record_error(&sm, "erase_error", 0);
    smart_record_error(&sm, "erase_error", 1);
    if (sm.erase_errors == 2 && sm.total_erases == 0) {
        printf("Test 5 (error handling): PASS\\n"); passed++;
    } else {
        printf("Test 5 (error handling): FAIL (erases=%lu, errors=%d)\\n", sm.total_erases, sm.erase_errors);
    }

    // Test 6: Stress test - wear distribution across multiple blocks
    smart_destroy(&sm);
    smart_init(&sm, 1000, 256, 5000);
    for (int i = 0; i < 1000; i++) {
        for (int j = 0; j < 10; j++) {
            smart_record_erase(&sm, i);
        }
    }
    health = smart_get_health_pct(&sm);
    // Each block erased 10 times, PE limit 5000, so health should be ~99.8%
    if (health >= 99.0 && health <= 100.0) {
        printf("Test 6 (wear distribution): PASS\\n"); passed++;
    } else {
        printf("Test 6 (wear distribution): FAIL (health=%.2f)\\n", health);
    }

    smart_destroy(&sm);

    // Test 7: Stress test - 5000 erase operations across 100 blocks
    smart_init(&sm, 100, 256, 10000);
    for (int i = 0; i < 5000; i++) {
        smart_record_erase(&sm, i % 100);
    }
    // Each block should have 50 erases
    health = smart_get_health_pct(&sm);
    // 50/10000 = 0.5% used, so health should be 99.5%
    if (health >= 99.0 && health <= 100.0 && sm.total_erases == 5000) {
        printf("Test 7 (5000 erase stress): PASS\\n"); passed++;
    } else {
        printf("Test 7 (5000 erase stress): FAIL (health=%.2f, erases=%lu)\\n", health, sm.total_erases);
    }
    smart_destroy(&sm);

    // Test 8: Uneven wear - simulate hot block scenario
    smart_init(&sm, 100, 256, 1000);
    // Block 0 gets heavy wear (hot block)
    for (int i = 0; i < 800; i++) {
        smart_record_erase(&sm, 0);
    }
    // Other blocks get light wear
    for (int i = 1; i < 100; i++) {
        for (int j = 0; j < 10; j++) {
            smart_record_erase(&sm, i);
        }
    }
    health = smart_get_health_pct(&sm);
    // Health based on max worn block (800/1000 = 80% used, 20% health)
    if (health >= 19.0 && health <= 21.0) {
        printf("Test 8 (hot block wear): PASS\\n"); passed++;
    } else {
        printf("Test 8 (hot block wear): FAIL (health=%.2f)\\n", health);
    }
    smart_destroy(&sm);

    // Test 9: Error rate monitoring - multiple error types
    smart_init(&sm, 100, 256, 5000);
    for (int i = 0; i < 50; i++) {
        smart_record_error(&sm, "read_error", i);
    }
    for (int i = 0; i < 30; i++) {
        smart_record_error(&sm, "write_error", i);
    }
    for (int i = 0; i < 20; i++) {
        smart_record_error(&sm, "erase_error", i);
    }
    if (sm.read_errors == 50 && sm.write_errors == 30 && sm.erase_errors == 20) {
        printf("Test 9 (error rate monitoring): PASS\\n"); passed++;
    } else {
        printf("Test 9 (error rate monitoring): FAIL (read=%d, write=%d, erase=%d)\\n",
               sm.read_errors, sm.write_errors, sm.erase_errors);
    }
    smart_destroy(&sm);

    printf("Score: %d/9\\n", passed);

    // Performance test
    struct timespec perf_ts_start, perf_ts_end;
        clock_gettime(CLOCK_MONOTONIC, &perf_ts_start);
    for (int iter = 0; iter < 10000; iter++) {
        SMARTMonitor perf_sm;
        smart_init(&perf_sm, 100, 256, 1000);
        for (int i = 0; i < 50; i++) {
            smart_record_erase(&perf_sm, i % 10);
        }
        smart_get_health_pct(&perf_sm);
        smart_record_error(&perf_sm, "read_error", 0);
        smart_get_remaining_life_days(&perf_sm, 10);
        smart_destroy(&perf_sm);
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
