#!/usr/bin/env python3
"""
Evaluation script for: Basic Implementation Question 1: Polling-Based Device Driver
Compiles and runs the student's C code with the test harness.
"""

import sys
import os

# Add current directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from output_structure import Response_structure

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
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <assert.h>
#include <time.h>

#define STATUS_BUSY  0
#define STATUS_READY 1
#define STATUS_ERROR 2
#define BLOCK_SIZE   512

/* Simulated device */
static int ready_after = 5;
static int poll_count_sim = 0;
static int error_on_block = -1;
static uint32_t sim_status = STATUS_BUSY;
static uint32_t sim_data[BLOCK_SIZE/4];
static uint32_t sim_command;

struct device {
    volatile uint32_t *status_reg;
    volatile uint32_t *data_reg;
    volatile uint32_t *command_reg;
};

struct polling_driver {
    struct device *dev;
    int poll_count;
};

static struct device sim_dev = {&sim_status, sim_data, &sim_command};

void reset_simulation(int ready_at, int err_block) {
    ready_after = ready_at;
    error_on_block = err_block;
    poll_count_sim = 0;
    sim_status = STATUS_BUSY;
    memset(sim_data, 0, sizeof(sim_data));
}

/* Hook called when status is read */
uint32_t read_status_hook(void) {
    poll_count_sim++;
    if (error_on_block >= 0 && (int)sim_command == error_on_block) {
        sim_status = STATUS_ERROR;
    } else if (poll_count_sim >= ready_after) {
        sim_status = STATUS_READY;
        /* Fill data buffer */
        for (int i = 0; i < BLOCK_SIZE/4; i++) {
            sim_data[i] = 0xDEAD0000 | (sim_command << 8) | i;
        }
    }
    return sim_status;
}

/* Student's implementation */
'''

TEST_HARNESS = '''
int main() {
struct polling_driver drv;
    char buf[BLOCK_SIZE];
    int passed = 0;

    /* Test 1: Single block read with polling */
    reset_simulation(5, -1);
    driver_init(&drv, &sim_dev);
    int ret = driver_read_block(&drv, 0, buf);
    if (ret == 0 && driver_get_poll_count(&drv) >= 5) {
        printf("Test 1 (single block read): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (single block read): FAIL\\n");
    }

    /* Test 2: Multiple block reads */
    reset_simulation(3, -1);
    driver_init(&drv, &sim_dev);
    for (int i = 0; i < 3; i++) {
        poll_count_sim = 0;  /* Reset per block */
        sim_status = STATUS_BUSY;  /* Reset status to busy for next block */
        driver_read_block(&drv, i, buf);
    }
    if (driver_get_poll_count(&drv) >= 9) {
        printf("Test 2 (multiple blocks): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (multiple blocks): FAIL\\n");
    }

    /* Test 3: Error handling */
    reset_simulation(5, 5);
    driver_init(&drv, &sim_dev);
    ret = driver_read_block(&drv, 5, buf);
    if (ret  < 0) {
        printf("Test 3 (error handling): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (error handling): FAIL\\n");
    }

    /* Test 4: Edge case - device ready immediately (ready_after = 1) */
    reset_simulation(1, -1);
    driver_init(&drv, &sim_dev);
    ret = driver_read_block(&drv, 0, buf);
    if (ret == 0 && driver_get_poll_count(&drv) >= 1) {
        printf("Test 4 (immediate ready): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (immediate ready): FAIL\\n");
    }

    /* Test 5: Edge case - large block number boundary */
    reset_simulation(3, -1);
    driver_init(&drv, &sim_dev);
    ret = driver_read_block(&drv, 65535, buf);
    if (ret == 0) {
        printf("Test 5 (large block number): PASS\\n");
        passed++;
    } else {
        printf("Test 5 (large block number): FAIL\\n");
    }

    /* Test 6: Edge case - poll count accumulates correctly after error */
    reset_simulation(2, -1);
    driver_init(&drv, &sim_dev);
    driver_read_block(&drv, 0, buf);
    int count_before = driver_get_poll_count(&drv);
    poll_count_sim = 0;
    sim_status = STATUS_BUSY;
    reset_simulation(3, 1);
    driver_read_block(&drv, 1, buf);  /* This will error */
    if (driver_get_poll_count(&drv) > count_before) {
        printf("Test 6 (poll count after error): PASS\\n");
        passed++;
    } else {
        printf("Test 6 (poll count after error): FAIL\\n");
    }

    /* Test 7: Stress test - 500 sequential block reads */
    driver_init(&drv, &sim_dev);
    int success_count = 0;
    for (int i = 0; i < 500; i++) {
        poll_count_sim = 0;
        sim_status = STATUS_BUSY;
        reset_simulation(2, -1);
        ret = driver_read_block(&drv, i % 256, buf);
        if (ret == 0) success_count++;
    }
    if (success_count == 500 && driver_get_poll_count(&drv) >= 1000) {
        printf("Test 7 (stress 500 reads): PASS\\n");
        passed++;
    } else {
        printf("Test 7 (stress 500 reads): FAIL (success=%d, polls=%d)\\n",
               success_count, driver_get_poll_count(&drv));
    }

    /* Test 8: Mixed success/error pattern - correctness check */
    driver_init(&drv, &sim_dev);
    int errors = 0, successes = 0;
    for (int i = 0; i < 100; i++) {
        poll_count_sim = 0;
        sim_status = STATUS_BUSY;
        if (i % 5 == 0) {
            reset_simulation(3, i);  /* Every 5th will error */
        } else {
            reset_simulation(3, -1);  /* Will succeed */
        }
        ret = driver_read_block(&drv, i, buf);
        if (ret < 0) errors++;
        else successes++;
    }
    if (errors == 20 && successes == 80) {
        printf("Test 8 (mixed pattern): PASS\\n");
        passed++;
    } else {
        printf("Test 8 (mixed pattern): FAIL (errors=%d, successes=%d)\\n",
               errors, successes);
    }

    /* Test 9: Rapid consecutive reads - queue management */
    driver_init(&drv, &sim_dev);
    reset_simulation(1, -1);  /* Device ready immediately */
    int total_polls_before = driver_get_poll_count(&drv);
    for (int i = 0; i < 1000; i++) {
        poll_count_sim = 0;
        sim_status = STATUS_BUSY;
        reset_simulation(1, -1);
        driver_read_block(&drv, 0, buf);
    }
    if (driver_get_poll_count(&drv) >= total_polls_before + 1000) {
        printf("Test 9 (1000 rapid reads): PASS\\n");
        passed++;
    } else {
        printf("Test 9 (1000 rapid reads): FAIL (polls=%d)\\n",
               driver_get_poll_count(&drv));
    }

    /* Test 10: Variable polling delays - algorithmic correctness */
    driver_init(&drv, &sim_dev);
    int poll_counts[5];
    int expected_polls[5] = {1, 5, 10, 20, 50};
    int test10_pass = 1;
    for (int i = 0; i < 5; i++) {
        poll_count_sim = 0;
        sim_status = STATUS_BUSY;
        int polls_before = driver_get_poll_count(&drv);
        reset_simulation(expected_polls[i], -1);
        driver_read_block(&drv, i, buf);
        poll_counts[i] = driver_get_poll_count(&drv) - polls_before;
        if (poll_counts[i] < expected_polls[i]) test10_pass = 0;
    }
    if (test10_pass) {
        printf("Test 10 (variable polling): PASS\\n");
        passed++;
    } else {
        printf("Test 10 (variable polling): FAIL\\n");
    }

    printf("Score: %d/10\\n", passed);

    /* Performance test */
    struct timespec perf_ts_start, perf_ts_end;
        clock_gettime(CLOCK_MONOTONIC, &perf_ts_start);
    for (int perf_i = 0; perf_i < 20000; perf_i++) {
        driver_init(&drv, &sim_dev);
        reset_simulation(2, -1);
        driver_read_block(&drv, perf_i % 256, buf);
        driver_get_poll_count(&drv);
    }
    clock_gettime(CLOCK_MONOTONIC, &perf_ts_end);
    double perf_time = (perf_ts_end.tv_sec - perf_ts_start.tv_sec) + (perf_ts_end.tv_nsec - perf_ts_start.tv_nsec) / 1e9;
    printf("PERF_TIME: %f\\n", perf_time);

    return passed == 10 ? 0 : 1;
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
    test_response = Response_structure(code="// test code")
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")
