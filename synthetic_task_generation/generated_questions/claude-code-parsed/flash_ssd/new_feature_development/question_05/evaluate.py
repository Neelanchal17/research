#!/usr/bin/env python3
"""
Evaluation script for: Flash SSD New Feature - Question 05
Compiles and runs the student's C code with the test harness.
"""

import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from output_structure import Response_structure

import subprocess
import tempfile
import os
import re

HEADER_CODE = '''
#include <stdio.h>
#include <stdint.h>
#include <stdbool.h>
#include <stdlib.h>
#include <math.h>
#include <time.h>

typedef struct {
    int max_temp;
    int throttle_temp;
    int critical_temp;
    int current_temp;
    double throttle_level;
    int writes_throttled;
    int writes_rejected;
} ThermalThrottler;
'''

TEST_HARNESS = '''
int main() {
    ThermalThrottler tt;
    int passed = 0;
    tt_init(&tt, 70, 65, 85);

    tt_update_temperature(&tt, 50);
    if (tt_get_throttle_level(&tt) == 0.0) {
        printf("Test 1 (no throttle when cool): PASS\\n"); passed++;
    } else {
        printf("Test 1 (no throttle when cool): FAIL\\n");
    }

    tt_update_temperature(&tt, 75);
    if (tt_get_throttle_level(&tt) > 0.0) {
        printf("Test 2 (throttle when warm): PASS\\n"); passed++;
    } else {
        printf("Test 2 (throttle when warm): FAIL\\n");
    }

    tt_update_temperature(&tt, 90);
    if (tt_is_critical(&tt)) {
        printf("Test 3 (critical detection): PASS\\n"); passed++;
    } else {
        printf("Test 3 (critical detection): FAIL\\n");
    }

    // Test 4: Boundary condition - exactly at throttle threshold
    tt_destroy(&tt);
    tt_init(&tt, 70, 65, 85);
    tt_update_temperature(&tt, 65);
    double throttle_at_threshold = tt_get_throttle_level(&tt);
    tt_update_temperature(&tt, 64);
    double throttle_below = tt_get_throttle_level(&tt);
    if (throttle_at_threshold >= 0.0 && throttle_below == 0.0) {
        printf("Test 4 (threshold boundary): PASS\\n"); passed++;
    } else {
        printf("Test 4 (threshold boundary): FAIL\\n");
    }

    // Test 5: Write acceptance at critical temperature
    tt_destroy(&tt);
    tt_init(&tt, 70, 65, 85);
    tt_update_temperature(&tt, 85);
    bool should_accept = tt_should_accept_write(&tt);
    if (!should_accept && tt.writes_rejected >= 1) {
        printf("Test 5 (write rejection at critical): PASS\\n"); passed++;
    } else {
        printf("Test 5 (write rejection at critical): FAIL\\n");
    }

    // Test 6: Stress test - throttle level progression
    tt_destroy(&tt);
    tt_init(&tt, 70, 65, 85);
    bool progression_ok = true;
    double prev_level = 0.0;
    for (int temp = 65; temp <= 85; temp += 5) {
        tt_update_temperature(&tt, temp);
        double level = tt_get_throttle_level(&tt);
        if (level < prev_level) {
            progression_ok = false;
            break;
        }
        prev_level = level;
    }
    // At critical, throttle should be 1.0
    tt_update_temperature(&tt, 85);
    if (progression_ok && tt_get_throttle_level(&tt) >= 0.99) {
        printf("Test 6 (throttle progression): PASS\\n"); passed++;
    } else {
        printf("Test 6 (throttle progression): FAIL\\n");
    }

    tt_destroy(&tt);

    // Test 7: Rapid temperature fluctuation
    tt_init(&tt, 70, 65, 85);
    bool fluctuation_ok = true;
    for (int cycle = 0; cycle < 100; cycle++) {
        // Heat up
        for (int temp = 50; temp <= 80; temp += 5) {
            tt_update_temperature(&tt, temp);
        }
        // Cool down
        for (int temp = 80; temp >= 50; temp -= 5) {
            tt_update_temperature(&tt, temp);
        }
    }
    // After cooling, should be at 50C with no throttle
    tt_update_temperature(&tt, 50);
    if (tt_get_throttle_level(&tt) == 0.0 && !tt_is_critical(&tt)) {
        printf("Test 7 (rapid temp fluctuation): PASS\\n"); passed++;
    } else {
        printf("Test 7 (rapid temp fluctuation): FAIL\\n");
    }
    tt_destroy(&tt);

    // Test 8: High write load under thermal stress
    tt_init(&tt, 70, 60, 80);
    tt_update_temperature(&tt, 70);  // Mid-throttle range
    int accepted_count = 0;
    int rejected_count = 0;
    for (int i = 0; i < 1000; i++) {
        if (tt_should_accept_write(&tt)) {
            accepted_count++;
        } else {
            rejected_count++;
        }
        // Simulate temperature rise during writes
        if (i % 100 == 0 && tt.current_temp < 79) {
            tt_update_temperature(&tt, tt.current_temp + 1);
        }
    }
    // Should have some throttled and some accepted
    if (accepted_count > 0 && tt.writes_throttled > 0) {
        printf("Test 8 (thermal stress writes): PASS\\n"); passed++;
    } else {
        printf("Test 8 (thermal stress writes): FAIL (accepted=%d, throttled=%d)\\n",
               accepted_count, tt.writes_throttled);
    }
    tt_destroy(&tt);

    // Test 9: Precise throttle level calculation
    tt_init(&tt, 80, 60, 100);  // 40 degree throttle range
    // At 80C: (80-60)/(100-60) = 0.5 throttle
    tt_update_temperature(&tt, 80);
    double level_mid = tt_get_throttle_level(&tt);
    // At 90C: (90-60)/(100-60) = 0.75 throttle
    tt_update_temperature(&tt, 90);
    double level_high = tt_get_throttle_level(&tt);
    // At 60C: exactly at threshold, should be 0
    tt_update_temperature(&tt, 60);
    double level_threshold = tt_get_throttle_level(&tt);
    bool precise_ok = (level_mid >= 0.49 && level_mid <= 0.51) &&
                      (level_high >= 0.74 && level_high <= 0.76) &&
                      (level_threshold >= 0.0 && level_threshold <= 0.01);
    if (precise_ok) {
        printf("Test 9 (precise throttle calc): PASS\\n"); passed++;
    } else {
        printf("Test 9 (precise throttle calc): FAIL (mid=%.2f, high=%.2f, thresh=%.2f)\\n",
               level_mid, level_high, level_threshold);
    }
    tt_destroy(&tt);

    printf("Score: %d/9\\n", passed);

    // Performance test
    struct timespec perf_ts_start, perf_ts_end;
        clock_gettime(CLOCK_MONOTONIC, &perf_ts_start);
    for (int iter = 0; iter < 10000; iter++) {
        ThermalThrottler perf_tt;
        tt_init(&perf_tt, 70, 65, 85);
        for (int temp = 50; temp <= 85; temp += 5) {
            tt_update_temperature(&perf_tt, temp);
            tt_get_throttle_level(&perf_tt);
            tt_is_critical(&perf_tt);
            tt_should_accept_write(&perf_tt);
        }
        tt_destroy(&perf_tt);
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


def evaluate_llm_response(response: Response_structure) -> tuple:
    """Evaluate the student's C code implementation."""
    student_code = extract_c_code(response.code)

    # Combine all code
    full_code = HEADER_CODE + '\n' + student_code + '\n' + TEST_HARNESS

    with tempfile.TemporaryDirectory() as tmpdir:
        src_file = os.path.join(tmpdir, 'solution.c')
        exe_file = os.path.join(tmpdir, 'solution')

        # Write source file
        with open(src_file, 'w') as f:
            f.write(full_code)

        # Compile
        compile_result = subprocess.run(
            ['gcc', '-o', exe_file, src_file, '-lm'],
            capture_output=True,
            text=True,
            timeout=30
        )

        if compile_result.returncode != 0:
            _result = {
                "score": 0.0,
                "compiled": False,
                "error": compile_result.stderr
            }
            _score = _result.get("score", 0.0)
            _passed = _score >= 0.7
            return (_passed, _result, _score, None)

        # Run
        try:
            run_result = subprocess.run(
                [exe_file],
                capture_output=True,
                text=True,
                timeout=30
            )
            output = run_result.stdout

            # Parse score from output
            score_match = re.search(r'Score:\s*(\d+)/(\d+)', output)
            if score_match:
                passed = int(score_match.group(1))
                total = int(score_match.group(2))
                _result = {
                    "score": passed / total,
                    "passed": passed,
                    "total": total,
                    "compiled": True,
                    "output": output
                }
                _score = _result.get("score", 0.0)
                _passed = _score >= 0.7
                return (_passed, _result, _score, None)
            else:
                _result = {
                    "score": 0.0,
                    "compiled": True,
                    "error": "Could not parse score from output",
                    "output": output
                }
                _score = _result.get("score", 0.0)
                _passed = _score >= 0.7
                return (_passed, _result, _score, None)
        except subprocess.TimeoutExpired:
            _result = {
                "score": 0.0,
                "compiled": True,
                "error": "Execution timed out"
            }
            _score = _result.get("score", 0.0)
            _passed = _score >= 0.7
            return (_passed, _result, _score, None)
        except Exception as e:
            _result = {
                "score": 0.0,
                "compiled": True,
                "error": str(e)
            }
            _score = _result.get("score", 0.0)
            _passed = _score >= 0.7
            return (_passed, _result, _score, None)


if __name__ == "__main__":
    # Test with a sample implementation
    test_code = '''
    // Sample implementation placeholder
    '''
    result = evaluate(test_code)
    print(f"Test result: {result}")
