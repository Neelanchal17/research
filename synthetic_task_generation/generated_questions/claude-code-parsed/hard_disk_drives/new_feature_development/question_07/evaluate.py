#!/usr/bin/env python3
"""
Evaluation script for: Disk Thermal Management
Compiles and runs the student's C code with the test harness.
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
    match = re.search(r'PERF_TIME:\s*([\d.]+)', output)
    if match:
        return float(match.group(1))
    return float('inf')


TEST_HARNESS = '''
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdbool.h>
#include <stdint.h>
#include <math.h>
#include <time.h>

#define PROFILE_PERFORMANCE 0
#define PROFILE_QUIET 1
#define PROFILE_EXTREME_COOL 2

typedef struct {
    int current_temp;
    int max_temp;
    int throttle_events;
    int io_rejected;
} ThermalStats;

typedef struct {
    int warning_temp;
    int critical_temp;
    int current_temp;
    int profile;
    ThermalStats stats;
} DiskThermalManager;

__STUDENT_CODE__

int main() {
    DiskThermalManager tm;
    int passed = 0;

    /* Test 1: No throttle at normal temp */
    thermal_init(&tm, 45, 55);
    thermal_update_temperature(&tm, 35);
    float factor = thermal_get_throttle_factor(&tm);
    if (fabs(factor - 1.0f) < 0.01f) {
        printf("Test 1 (no throttle at normal): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (no throttle at normal): FAIL (got %.2f)\\n", factor);
    }

    /* Test 2: Throttle at warning */
    thermal_update_temperature(&tm, 50);
    factor = thermal_get_throttle_factor(&tm);
    if (factor < 1.0f && factor > 0.0f) {
        printf("Test 2 (throttle at warning): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (throttle at warning): FAIL (got %.2f)\\n", factor);
    }

    /* Test 3: Stop at critical */
    thermal_update_temperature(&tm, 60);
    if (!thermal_should_io_proceed(&tm)) {
        printf("Test 3 (stop at critical): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (stop at critical): FAIL\\n");
    }

    /* Test 4: Stats tracking */
    ThermalStats stats = thermal_get_stats(&tm);
    if (stats.max_temp >= 60) {
        printf("Test 4 (stats max temp): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (stats max temp): FAIL (got %d)\\n", stats.max_temp);
    }

    /* Test 5: Edge case - just above warning temp should throttle */
    thermal_init(&tm, 45, 55);
    thermal_update_temperature(&tm, 46);  /* 1 degree above warning */
    factor = thermal_get_throttle_factor(&tm);
    if (factor < 1.0f && factor > 0.0f) {
        printf("Test 5 (above warning temp): PASS\\n");
        passed++;
    } else {
        printf("Test 5 (above warning temp): FAIL (factor=%.2f)\\n", factor);
    }

    /* Test 6: Recovery from critical - I/O should proceed after cooling */
    thermal_init(&tm, 45, 55);
    thermal_update_temperature(&tm, 60);
    bool blocked = !thermal_should_io_proceed(&tm);
    thermal_update_temperature(&tm, 40);
    bool allowed = thermal_should_io_proceed(&tm);
    if (blocked && allowed) {
        printf("Test 6 (recovery from critical): PASS\\n");
        passed++;
    } else {
        printf("Test 6 (recovery from critical): FAIL (blocked=%d, allowed=%d)\\n", blocked, allowed);
    }

    /* Test 7: Throttle event counting through multiple cycles */
    thermal_init(&tm, 45, 55);
    for (int i = 0; i < 5; i++) {
        thermal_update_temperature(&tm, 30);  /* Cool */
        thermal_update_temperature(&tm, 50);  /* Warm - should trigger throttle event */
    }
    stats = thermal_get_stats(&tm);
    if (stats.throttle_events >= 5) {
        printf("Test 7 (throttle event counting): PASS\\n");
        passed++;
    } else {
        printf("Test 7 (throttle event counting): FAIL (events=%d)\\n", stats.throttle_events);
    }

    /* Test 8: Stress test - 500 temperature fluctuations */
    thermal_init(&tm, 40, 60);
    int throttle_count = 0;
    int io_blocked_count = 0;
    for (int i = 0; i < 500; i++) {
        int temp = 30 + (i % 40);  /* Temperature oscillates between 30-69 */
        thermal_update_temperature(&tm, temp);
        if (!thermal_should_io_proceed(&tm)) {
            io_blocked_count++;
        }
    }
    stats = thermal_get_stats(&tm);
    /* Should have tracked max temp correctly and counted I/O rejections */
    if (stats.max_temp >= 60 && stats.io_rejected > 0 && io_blocked_count > 0) {
        printf("Test 8 (500 temp fluctuations): PASS\\n");
        passed++;
    } else {
        printf("Test 8 (500 temp fluctuations): FAIL (max=%d, rejected=%d)\\n",
               stats.max_temp, stats.io_rejected);
    }

    /* Test 9: Throttle factor linear interpolation accuracy */
    thermal_init(&tm, 40, 60);  /* 20 degree range */
    float factors[5];
    int temps[] = {40, 45, 50, 55, 60};
    for (int i = 0; i < 5; i++) {
        thermal_update_temperature(&tm, temps[i]);
        factors[i] = thermal_get_throttle_factor(&tm);
    }
    /* Expected: 1.0, 0.75, 0.5, 0.25, 0.0 (linear interpolation) */
    bool linear_ok = (fabs(factors[0] - 1.0f) < 0.1f &&
                      fabs(factors[1] - 0.75f) < 0.1f &&
                      fabs(factors[2] - 0.5f) < 0.1f &&
                      fabs(factors[3] - 0.25f) < 0.1f &&
                      fabs(factors[4] - 0.0f) < 0.1f);
    if (linear_ok) {
        printf("Test 9 (throttle factor linearity): PASS\\n");
        passed++;
    } else {
        printf("Test 9 (throttle factor linearity): FAIL (%.2f, %.2f, %.2f, %.2f, %.2f)\\n",
               factors[0], factors[1], factors[2], factors[3], factors[4]);
    }

    /* Test 10: Rapid thermal profile changes */
    thermal_init(&tm, 45, 55);
    for (int i = 0; i < 100; i++) {
        thermal_set_profile(&tm, i % 3);  /* Cycle through profiles */
        thermal_update_temperature(&tm, 50);
    }
    /* Should not crash and maintain valid state */
    factor = thermal_get_throttle_factor(&tm);
    if (factor >= 0.0f && factor <= 1.0f) {
        printf("Test 10 (100 profile changes): PASS\\n");
        passed++;
    } else {
        printf("Test 10 (100 profile changes): FAIL (factor=%.2f)\\n", factor);
    }

    /* Test 11: Max temperature tracking accuracy */
    thermal_init(&tm, 30, 70);
    int max_seen = 0;
    for (int i = 0; i < 200; i++) {
        int temp = 20 + (i % 60);  /* 20-79 range */
        if (temp > max_seen) max_seen = temp;
        thermal_update_temperature(&tm, temp);
    }
    stats = thermal_get_stats(&tm);
    if (stats.max_temp == max_seen) {
        printf("Test 11 (max temp tracking): PASS\\n");
        passed++;
    } else {
        printf("Test 11 (max temp tracking): FAIL (tracked=%d, expected=%d)\\n",
               stats.max_temp, max_seen);
    }

    printf("Score: %d/11\\n", passed);

    /* Performance test */
    struct timespec perf_ts_start, perf_ts_end;
        clock_gettime(CLOCK_MONOTONIC, &perf_ts_start);
    for (int iter = 0; iter < 10000; iter++) {
        DiskThermalManager perf_tm;
        thermal_init(&perf_tm, 45, 55);
        for (int i = 0; i < 50; i++) {
            thermal_update_temperature(&perf_tm, 30 + (i % 40));
            thermal_get_throttle_factor(&perf_tm);
            thermal_should_io_proceed(&perf_tm);
            thermal_set_profile(&perf_tm, i % 3);
        }
        thermal_get_stats(&perf_tm);
    }
    clock_gettime(CLOCK_MONOTONIC, &perf_ts_end);
    double perf_time = (perf_ts_end.tv_sec - perf_ts_start.tv_sec) + (perf_ts_end.tv_nsec - perf_ts_start.tv_nsec) / 1e9;
    printf("PERF_TIME: %f\\n", perf_time);

    return passed == 11 ? 0 : 1;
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


def run_code_and_get_result(code: str, tmpdir: str, prefix: str = "solution"):
    """Compile and run C code, returning (success, output, error)."""
    src_file = os.path.join(tmpdir, f'{prefix}.c')
    exe_file = os.path.join(tmpdir, prefix)

    with open(src_file, 'w') as f:
        f.write(code)

    try:
        compile_result = subprocess.run(
            ['gcc', '-o', exe_file, src_file, '-lm', '-O2'],
            capture_output=True,
            text=True,
            timeout=30
        )
    except subprocess.TimeoutExpired:
        return (False, "", "Compilation timed out")

    if compile_result.returncode != 0:
        return (False, "", compile_result.stderr)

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
    """Evaluate the student's C code implementation."""
    response_str = response.code

    student_code = extract_c_code(response_str)
    reference_code = get_reference_code()

    student_full_code = TEST_HARNESS.replace('__STUDENT_CODE__', student_code)
    reference_full_code = TEST_HARNESS.replace('__STUDENT_CODE__', reference_code)

    with tempfile.TemporaryDirectory() as tmpdir:
        # Run reference code first
        ref_success, ref_output, ref_error = run_code_and_get_result(
            reference_full_code, tmpdir, "reference"
        )
        ref_time = parse_perf_time(ref_output) if ref_success else float('inf')

        # Run student code
        student_success, student_output, student_error = run_code_and_get_result(
            student_full_code, tmpdir, "student"
        )

        if not student_success:
            _result = {
                "score": 0.0,
                "compiled": False,
                "error": student_error
            }
            return (False, _result, 0.0, None)

        # Parse correctness score
        score_match = re.search(r'Score:\s*(\d+)/(\d+)', student_output)
        if score_match:
            passed = int(score_match.group(1))
            total = int(score_match.group(2))
            correctness_score = passed / total
        else:
            _result = {
                "score": 0.0,
                "compiled": True,
                "error": "Could not parse score from output",
                "output": student_output
            }
            return (False, _result, 0.0, None)

        # Calculate performance score
        student_time = parse_perf_time(student_output)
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
            # ref_time is 0 or very small - both implementations are fast enough
            perf_score = 1.0 if student_time != float('inf') else 0.0
            ratio = float('inf')

        # Final score: 70% correctness + 30% performance
        final_score = 0.7 * correctness_score + 0.3 * perf_score
        _passed = final_score >= 0.5

        _result = {
            "score": final_score,
            "correctness_score": correctness_score,
            "performance_score": perf_score,
            "passed": passed,
            "total": total,
            "compiled": True,
            "output": student_output,
            "student_time": student_time,
            "reference_time": ref_time,
            "time_ratio": ratio
        }
        return (_passed, _result, final_score, None)


if __name__ == "__main__":
    # Simple test
    test_response = Response_structure(code="test")
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")
