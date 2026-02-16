#!/usr/bin/env python3
import sys
import os

# Add current directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from output_structure import Response_structure

"""
Evaluation script for: New Feature Development Question 1: Add Timeout Support to Device Driver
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
#include <stdint.h>
#include <stdbool.h>
#include <stddef.h>
#include <time.h>

#define STATUS_OK      0
#define STATUS_TIMEOUT 1
#define STATUS_ERROR   2

#define DEV_STATUS_BUSY  0
#define DEV_STATUS_READY 1
#define DEV_STATUS_ERROR 2

static uint32_t sim_status = DEV_STATUS_BUSY;
static uint32_t sim_data = 0;
static uint32_t device_ready_after_us = 100;
static uint32_t elapsed_us = 0;

struct device {
    volatile uint32_t *status_reg;
    volatile uint32_t *data_reg;
};

struct timeout_driver {
    struct device *dev;
    uint32_t default_timeout_us;
    uint32_t timeout_count;
    uint32_t total_ops;
};

/* Simulate busy waiting */
void busy_wait_us(uint32_t us) {
    elapsed_us += us;
    if (elapsed_us >= device_ready_after_us) {
        sim_status = DEV_STATUS_READY;
    }
}

uint32_t get_device_status(struct device *dev) {
    return sim_status;
}

void reset_device(uint32_t ready_after_us) {
    device_ready_after_us = ready_after_us;
    elapsed_us = 0;
    sim_status = DEV_STATUS_BUSY;
    sim_data = 0x12345678;
}

/* Student's implementation */
'''

TEST_HARNESS = '''
int main() {
    int passed = 0;
struct device dev = {&sim_status, &sim_data};
    struct timeout_driver drv;

    /* Test 1: Normal read completes before timeout */
    reset_device(100);
    driver_init(&drv, &dev, 1000);
    uint32_t data;
    int ret = driver_read_with_timeout(&drv, &data, 0);
    if (ret == STATUS_OK) {
        printf("Test 1 (normal read): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (normal read): FAIL (ret=%d)\\n", ret);
    }

    /* Test 2: Read times out */
    reset_device(2000);
    driver_init(&drv, &dev, 500);
    ret = driver_read_with_timeout(&drv, &data, 0);
    if (ret == STATUS_TIMEOUT) {
        printf("Test 2 (timeout read): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (timeout read): FAIL (ret=%d)\\n", ret);
    }

    /* Test 3: Custom timeout per operation */
    reset_device(500);
    driver_init(&drv, &dev, 100);  /* Default would timeout */
    ret = driver_read_with_timeout(&drv, &data, 1000);  /* Custom allows completion */
    if (ret == STATUS_OK) {
        printf("Test 3 (custom timeout): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (custom timeout): FAIL (ret=%d)\\n", ret);
    }

    /* Test 4: Timeout counter */
    driver_init(&drv, &dev, 100);
    reset_device(200);
    driver_read_with_timeout(&drv, &data, 0);  /* Should timeout */
    reset_device(200);
    driver_read_with_timeout(&drv, &data, 0);  /* Should timeout */
    reset_device(50);
    driver_read_with_timeout(&drv, &data, 0);  /* Should succeed */
    if (driver_get_timeout_count(&drv) == 2) {
        printf("Test 4 (timeout count): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (timeout count): FAIL (count=%d)\\n", driver_get_timeout_count(&drv));
    }

    /* Test 5: Total ops counter */
    if (driver_get_total_ops(&drv) == 3) {
        printf("Test 5 (total ops): PASS\\n");
        passed++;
    } else {
        printf("Test 5 (total ops): FAIL (count=%d)\\n", driver_get_total_ops(&drv));
    }

    /* Test 6: Set default timeout */
    reset_device(200);
    driver_init(&drv, &dev, 100);
    driver_set_default_timeout(&drv, 500);
    ret = driver_read_with_timeout(&drv, &data, 0);
    if (ret == STATUS_OK) {
        printf("Test 6 (set default timeout): PASS\\n");
        passed++;
    } else {
        printf("Test 6 (set default timeout): FAIL (ret=%d)\\n", ret);
    }

    /* Test 7: Edge case - zero default timeout causes immediate timeout */
    reset_device(10);
    driver_init(&drv, &dev, 0);
    ret = driver_read_with_timeout(&drv, &data, 0);
    if (ret == STATUS_TIMEOUT) {
        printf("Test 7 (zero default timeout): PASS\\n");
        passed++;
    } else {
        printf("Test 7 (zero default timeout): FAIL (ret=%d)\\n", ret);
    }

    /* Test 8: Edge case - device ready on first poll (boundary condition) */
    reset_device(0);
    sim_status = DEV_STATUS_READY;
    driver_init(&drv, &dev, 100);
    ret = driver_read_with_timeout(&drv, &data, 0);
    if (ret == STATUS_OK) {
        printf("Test 8 (device immediately ready): PASS\\n");
        passed++;
    } else {
        printf("Test 8 (device immediately ready): FAIL (ret=%d)\\n", ret);
    }

    /* Test 9: Edge case - device error handling */
    reset_device(50);
    sim_status = DEV_STATUS_ERROR;
    driver_init(&drv, &dev, 1000);
    ret = driver_read_with_timeout(&drv, &data, 0);
    if (ret == STATUS_ERROR) {
        printf("Test 9 (device error): PASS\\n");
        passed++;
    } else {
        printf("Test 9 (device error): FAIL (ret=%d)\\n", ret);
    }

    /* Test 10: Stress test - 500 sequential operations */
    driver_init(&drv, &dev, 1000);
    int success_count = 0;
    for (int i = 0; i < 500; i++) {
        reset_device(10 + (i % 50));
        ret = driver_read_with_timeout(&drv, &data, 0);
        if (ret == STATUS_OK) success_count++;
    }
    if (success_count == 500 && driver_get_total_ops(&drv) == 500) {
        printf("Test 10 (stress 500 ops): PASS\\n");
        passed++;
    } else {
        printf("Test 10 (stress 500 ops): FAIL (success=%d, total=%d)\\n",
               success_count, driver_get_total_ops(&drv));
    }

    /* Test 11: Mixed success/timeout operations with counter verification */
    driver_init(&drv, &dev, 100);
    int expected_timeouts = 0;
    for (int i = 0; i < 200; i++) {
        if (i % 3 == 0) {
            reset_device(200);  /* Will timeout */
            expected_timeouts++;
        } else {
            reset_device(50);   /* Will succeed */
        }
        driver_read_with_timeout(&drv, &data, 0);
    }
    if (driver_get_timeout_count(&drv) == expected_timeouts &&
        driver_get_total_ops(&drv) == 200) {
        printf("Test 11 (mixed ops counter): PASS\\n");
        passed++;
    } else {
        printf("Test 11 (mixed ops counter): FAIL (timeouts=%d expected=%d, ops=%d)\\n",
               driver_get_timeout_count(&drv), expected_timeouts, driver_get_total_ops(&drv));
    }

    /* Test 12: Rapid timeout changes - algorithmic correctness */
    driver_init(&drv, &dev, 500);
    reset_device(300);
    ret = driver_read_with_timeout(&drv, &data, 0);  /* Should succeed */
    int test12_pass = (ret == STATUS_OK);
    driver_set_default_timeout(&drv, 100);
    reset_device(300);
    ret = driver_read_with_timeout(&drv, &data, 0);  /* Should timeout now */
    test12_pass = test12_pass && (ret == STATUS_TIMEOUT);
    driver_set_default_timeout(&drv, 1000);
    reset_device(300);
    ret = driver_read_with_timeout(&drv, &data, 0);  /* Should succeed again */
    test12_pass = test12_pass && (ret == STATUS_OK);
    if (test12_pass) {
        printf("Test 12 (timeout changes): PASS\\n");
        passed++;
    } else {
        printf("Test 12 (timeout changes): FAIL\\n");
    }

    /* Test 13: Custom timeout override with stress - 1000 ops */
    driver_init(&drv, &dev, 10);  /* Very short default */
    success_count = 0;
    for (int i = 0; i < 1000; i++) {
        reset_device(50);
        ret = driver_read_with_timeout(&drv, &data, 100);  /* Custom override */
        if (ret == STATUS_OK) success_count++;
    }
    if (success_count == 1000) {
        printf("Test 13 (custom timeout stress): PASS\\n");
        passed++;
    } else {
        printf("Test 13 (custom timeout stress): FAIL (success=%d)\\n", success_count);
    }

    printf("Score: %d/13\\n", passed);

    /* Performance test */
    struct timespec perf_ts_start, perf_ts_end;
        clock_gettime(CLOCK_MONOTONIC, &perf_ts_start);
    for (int perf_i = 0; perf_i < 10000; perf_i++) {
        reset_device(50);
        driver_init(&drv, &dev, 1000);
        driver_read_with_timeout(&drv, &data, 0);
        driver_set_default_timeout(&drv, 500);
        reset_device(30);
        driver_read_with_timeout(&drv, &data, 200);
        driver_get_timeout_count(&drv);
        driver_get_total_ops(&drv);
    }
    clock_gettime(CLOCK_MONOTONIC, &perf_ts_end);
    double perf_time = (perf_ts_end.tv_sec - perf_ts_start.tv_sec) + (perf_ts_end.tv_nsec - perf_ts_start.tv_nsec) / 1e9;
    printf("PERF_TIME: %f\\n", perf_time);

    return passed == 13 ? 0 : 1;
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
