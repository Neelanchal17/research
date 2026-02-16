#!/usr/bin/env python3
import sys
import os

# Add current directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from output_structure import Response_structure

"""
Evaluation script for: Basic Implementation Question 13: Device Status Polling
Compiles and runs the student's C code with the test harness.
"""

import subprocess
import tempfile
import re

HEADER_CODE = '''
#include <stdio.h>
#include <stdint.h>
#include <stdbool.h>
#include <string.h>

typedef struct {
    volatile uint8_t status;
    volatile uint8_t command;
    volatile uint32_t data;
} Device;

#define STATUS_READY  0x01
#define STATUS_BUSY   0x80

/* Simulation variables */
static int sim_ready_after = 0;
static int sim_poll_count = 0;

/* Simulated status read hook */
static Device* sim_device = NULL;
void simulate_poll(Device* dev) {
    sim_poll_count++;
    if (sim_poll_count >= sim_ready_after) {
        dev->status = STATUS_READY;  /* READY=1, BUSY=0 */
    }
}

/* Student's implementation */
'''

TEST_HARNESS = '''
int main() {
    Device dev;
    int passed = 0;
    int result;

    /* Test 1: Device ready after 5 polls */
    memset(&dev, 0, sizeof(dev));
    dev.status = STATUS_BUSY;
    sim_ready_after = 5;
    sim_poll_count = 0;
    sim_device = &dev;
    result = poll_device_ready(&dev, 100);
    if (result == 5) {
        printf("Test 1 (ready after 5): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (ready after 5): FAIL (got %d)\\n", result);
    }

    /* Test 2: Already ready */
    memset(&dev, 0, sizeof(dev));
    dev.status = STATUS_READY;
    sim_ready_after = 0;
    sim_poll_count = 0;
    result = poll_device_ready(&dev, 100);
    if (result == 1) {
        printf("Test 2 (already ready): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (already ready): FAIL (got %d)\\n", result);
    }

    /* Test 3: Timeout */
    memset(&dev, 0, sizeof(dev));
    dev.status = STATUS_BUSY;
    sim_ready_after = 150;
    sim_poll_count = 0;
    result = poll_device_ready(&dev, 100);
    if (result  < 0) {
        printf("Test 3 (timeout): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (timeout): FAIL (got %d)\\n", result);
    }

    /* Test 4: Ready after 10 polls */
    memset(&dev, 0, sizeof(dev));
    dev.status = 0x00;
    sim_ready_after = 10;
    sim_poll_count = 0;
    result = poll_device_ready(&dev, 20);
    if (result == 10) {
        printf("Test 4 (ready after 10): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (ready after 10): FAIL (got %d)\\n", result);
    }

    /* Test 5: Both READY and BUSY initially set */
    memset(&dev, 0, sizeof(dev));
    dev.status = STATUS_READY | STATUS_BUSY;
    sim_ready_after = 3;
    sim_poll_count = 0;
    result = poll_device_ready(&dev, 50);
    if (result == 3) {
        printf("Test 5 (busy+ready): PASS\\n");
        passed++;
    } else {
        printf("Test 5 (busy+ready): FAIL (got %d)\\n", result);
    }

    printf("Score: %d/5\\n", passed);
    return passed == 5 ? 0 : 1;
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


def evaluate_llm_response(response: Response_structure) -> tuple:
    """Evaluate the student's C code implementation."""
    # Extract the response field
    response_text = response.code

    student_code = extract_c_code(response_text)

    full_code = HEADER_CODE + '\n' + student_code + '\n' + TEST_HARNESS

    with tempfile.TemporaryDirectory() as tmpdir:
        src_file = os.path.join(tmpdir, 'solution.c')
        exe_file = os.path.join(tmpdir, 'solution')

        with open(src_file, 'w') as f:
            f.write(full_code)

        compile_result = subprocess.run(
            ['gcc', '-o', exe_file, src_file, '-lm'],
            capture_output=True,
            text=True,
            timeout=30
        )

        if compile_result.returncode != 0:
            _score = 0.0
            _passed = _score >= 0.5
            _result = {
                "score": 0.0,
                "compiled": False,
                "error": compile_result.stderr
            }
            return (_passed, _result, _score, None)

        try:
            run_result = subprocess.run(
                [exe_file],
                capture_output=True,
                text=True,
                timeout=30
            )
            output = run_result.stdout

            score_match = re.search(r'Score:\s*(\d+)/(\d+)', output)
            if score_match:
                passed = int(score_match.group(1))
                total = int(score_match.group(2))
                _score = passed / total
                _passed = _score >= 0.5
                _result = {
                    "score": passed / total,
                    "passed": passed,
                    "total": total,
                    "compiled": True,
                    "output": output
                }
                return (_passed, _result, _score, None)
            else:
                _score = 0.0
                _passed = _score >= 0.5
                _result = {
                    "score": 0.0,
                    "compiled": True,
                    "error": "Could not parse score from output",
                    "output": output
                }
                return (_passed, _result, _score, None)
        except subprocess.TimeoutExpired:
            _score = 0.0
            _passed = _score >= 0.5
            _result = {
                "score": 0.0,
                "compiled": True,
                "error": "Execution timed out"
            }
            return (_passed, _result, _score, None)
        except Exception as e:
            _score = 0.0
            _passed = _score >= 0.5
            _result = {
                "score": 0.0,
                "compiled": True,
                "error": str(e)
            }
            return (_passed, _result, _score, None)


if __name__ == "__main__":
    test_response = Response_structure(code="test")
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")
