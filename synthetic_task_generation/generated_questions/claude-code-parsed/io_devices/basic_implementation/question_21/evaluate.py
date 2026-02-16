#!/usr/bin/env python3
import sys
import os

# Add current directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from output_structure import Response_structure

"""
Evaluation script for: Basic Implementation Question 21: Device Driver State Machine
Compiles and runs the student's C code with the test harness.
"""

import subprocess
import tempfile
import re

HEADER_CODE = '''
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <stdbool.h>
#include <string.h>

#define STATE_UNINITIALIZED 0
#define STATE_INITIALIZED   1
#define STATE_READY         2
#define STATE_BUSY          3
#define STATE_ERROR         4

struct device_driver {
    int state;
};

/* Forward declarations */
void driver_init(struct device_driver *drv);
bool driver_initialize(struct device_driver *drv);
bool driver_start(struct device_driver *drv);
bool driver_submit_request(struct device_driver *drv);
bool driver_complete_request(struct device_driver *drv);
bool driver_report_error(struct device_driver *drv);
bool driver_reset(struct device_driver *drv);
int driver_get_state(struct device_driver *drv);
const char *driver_get_state_name(struct device_driver *drv);

/* Student's implementation */
'''

TEST_HARNESS = '''
int main() {
    int passed = 0;
    struct device_driver drv;

    /* Test 1: Initial state */
    driver_init(&drv);
    if (driver_get_state(&drv) == STATE_UNINITIALIZED) {
        printf("Test 1 (initial state): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (initial state): FAIL (state=%d)\\n", driver_get_state(&drv));
    }

    /* Test 2: Valid transition sequence */
    driver_init(&drv);
    bool ok = driver_initialize(&drv);
    ok = ok && driver_start(&drv);
    if (ok && driver_get_state(&drv) == STATE_READY) {
        printf("Test 2 (valid sequence): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (valid sequence): FAIL (state=%d)\\n", driver_get_state(&drv));
    }

    /* Test 3: Invalid transition rejected */
    driver_init(&drv);
    ok = driver_start(&drv);  /* Can't start from UNINITIALIZED */
    if (!ok && driver_get_state(&drv) == STATE_UNINITIALIZED) {
        printf("Test 3 (invalid transition): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (invalid transition): FAIL (ok=%d, state=%d)\\n", ok, driver_get_state(&drv));
    }

    /* Test 4: BUSY state transition */
    driver_init(&drv);
    driver_initialize(&drv);
    driver_start(&drv);
    ok = driver_submit_request(&drv);
    if (ok && driver_get_state(&drv) == STATE_BUSY) {
        ok = driver_complete_request(&drv);
        if (ok && driver_get_state(&drv) == STATE_READY) {
            printf("Test 4 (busy state): PASS\\n");
            passed++;
        } else {
            printf("Test 4 (busy state): FAIL (complete)\\n");
        }
    } else {
        printf("Test 4 (busy state): FAIL (submit)\\n");
    }

    /* Test 5: Error state transition */
    driver_init(&drv);
    driver_initialize(&drv);
    ok = driver_report_error(&drv);
    if (ok && driver_get_state(&drv) == STATE_ERROR) {
        ok = driver_reset(&drv);
        if (ok && driver_get_state(&drv) == STATE_UNINITIALIZED) {
            printf("Test 5 (error state): PASS\\n");
            passed++;
        } else {
            printf("Test 5 (error state): FAIL (reset)\\n");
        }
    } else {
        printf("Test 5 (error state): FAIL (error)\\n");
    }

    /* Test 6: State name */
    driver_init(&drv);
    const char *name = driver_get_state_name(&drv);
    if (name != NULL && strcmp(name, "UNINITIALIZED") == 0) {
        printf("Test 6 (state name): PASS\\n");
        passed++;
    } else {
        printf("Test 6 (state name): FAIL (name=%s)\\n", name ? name : "NULL");
    }

    printf("Score: %d/6\\n", passed);
    return passed == 6 ? 0 : 1;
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
