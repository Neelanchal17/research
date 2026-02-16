#!/usr/bin/env python3
import sys
import os

# Add current directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from output_structure import Response_structure

"""
Evaluation script for: Performance Optimization Question 1: Adaptive Polling Strategy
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
#include <stdlib.h>
#include <time.h>

#define STATUS_BUSY  0
#define STATUS_READY 1

static int device_ready_after_us = 100;
static int elapsed_us = 0;
static uint32_t sim_status = STATUS_BUSY;

struct device {
    volatile uint32_t *status_reg;
};

void busy_wait_us(int us) {
    elapsed_us += us;
    if (elapsed_us >= device_ready_after_us) {
        sim_status = STATUS_READY;
    }
}

void reset_device(int ready_after_us) {
    device_ready_after_us = ready_after_us;
    elapsed_us = 0;
    sim_status = STATUS_BUSY;
}

struct adaptive_poller {
    int min_interval_us;
    int max_interval_us;
    int current_interval_us;
    int total_polls;
    int successful_polls;
};

/* Student's implementation */
'''

TEST_HARNESS = '''
int main() {
struct device dev = {&sim_status};
    struct adaptive_poller p;
    int passed = 0;

    /* Test 1: Fast device - should have high efficiency */
    poller_init(&p, 5, 200);
    for (int i = 0; i < 100; i++) {
        reset_device(10);  /* Device ready after 10us */
        poller_wait_ready(&p, &dev);
    }
    double eff1 = poller_get_efficiency(&p);
    if (eff1 >= 0.7) {
        printf("Test 1 (fast device efficiency %.2f): PASS\\n", eff1);
        passed++;
    } else {
        printf("Test 1 (fast device efficiency %.2f): FAIL (target: >0.7)\\n", eff1);
    }

    /* Test 2: Slow device - should adapt and still be efficient */
    poller_init(&p, 5, 200);
    for (int i = 0; i < 100; i++) {
        reset_device(150);  /* Device ready after 150us */
        poller_wait_ready(&p, &dev);
    }
    double eff2 = poller_get_efficiency(&p);
    if (eff2 >= 0.5) {
        printf("Test 2 (slow device efficiency %.2f): PASS\\n", eff2);
        passed++;
    } else {
        printf("Test 2 (slow device efficiency %.2f): FAIL (target: >0.5)\\n", eff2);
    }

    /* Test 3: Interval adaptation - should increase for slow device */
    poller_init(&p, 5, 200);
    for (int i = 0; i < 50; i++) {
        reset_device(100);
        poller_wait_ready(&p, &dev);
    }
    int interval = poller_get_interval(&p);
    if (interval >= 30 && interval <= 150) {
        printf("Test 3 (interval adaptation %dus): PASS\\n", interval);
        passed++;
    } else {
        printf("Test 3 (interval adaptation %dus): FAIL (target: 30-150us)\\n", interval);
    }

    /* Test 4: Variable workload */
    poller_init(&p, 5, 200);
    srand(42);
    for (int i = 0; i < 100; i++) {
        int ready_time = 10 + (rand() % 150);  /* 10-160us */
        reset_device(ready_time);
        poller_wait_ready(&p, &dev);
    }
    double eff4 = poller_get_efficiency(&p);
    if (eff4 >= 0.4) {
        printf("Test 4 (variable workload efficiency %.2f): PASS\\n", eff4);
        passed++;
    } else {
        printf("Test 4 (variable workload efficiency %.2f): FAIL (target: >0.4)\\n", eff4);
    }

    printf("Score: %d/4\\n", passed);

    /* Performance test */
    struct timespec perf_ts_start, perf_ts_end;
        clock_gettime(CLOCK_MONOTONIC, &perf_ts_start);
    for (int perf_i = 0; perf_i < 10000; perf_i++) {
        poller_init(&p, 5, 200);
        for (int j = 0; j < 10; j++) {
            reset_device(50);
            poller_wait_ready(&p, &dev);
        }
        poller_get_efficiency(&p);
        poller_get_interval(&p);
    }
    clock_gettime(CLOCK_MONOTONIC, &perf_ts_end);
    double perf_time = (perf_ts_end.tv_sec - perf_ts_start.tv_sec) + (perf_ts_end.tv_nsec - perf_ts_start.tv_nsec) / 1e9;
    printf("PERF_TIME: %f\\n", perf_time);

    return passed >= 3 ? 0 : 1;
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
