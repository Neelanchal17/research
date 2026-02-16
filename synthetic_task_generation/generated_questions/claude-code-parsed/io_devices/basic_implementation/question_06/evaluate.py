#!/usr/bin/env python3
import sys
import os

# Add current directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from output_structure import Response_structure

"""
Evaluation script for: Basic Implementation Question 6: Device Status Monitor
Compiles and runs the student's C code with the test harness.
"""

import subprocess
import tempfile
import re

HEADER_CODE = '''
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdbool.h>
#include <stdint.h>

#define STATUS_UNKNOWN  0
#define STATUS_ONLINE   1
#define STATUS_OFFLINE  2
#define STATUS_ERROR    3
#define STATUS_BUSY     4
#define STATUS_IDLE     5

#define MAX_HISTORY     32

struct status_entry {
    uint64_t timestamp;
    int status;
};

struct device_status_monitor {
    int device_count;
    int *statuses;
    struct status_entry **history;
    int *history_count;
    uint64_t current_time;
};

/* Student's implementation */
'''

TEST_HARNESS = '''
int main() {
struct device_status_monitor mon;
    int passed = 0;
    int device_ids[16];
    struct status_entry entries[MAX_HISTORY];

    monitor_init(&mon, 5);

    /* Test 1: Update status returns true */
    if (monitor_update_status(&mon, 0, STATUS_ONLINE)) {
        printf("Test 1 (update status): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (update status): FAIL\\n");
    }

    /* Setup more devices */
    monitor_update_status(&mon, 1, STATUS_OFFLINE);
    monitor_update_status(&mon, 2, STATUS_ERROR);

    /* Test 2: Get status */
    if (monitor_get_status(&mon, 0) == STATUS_ONLINE) {
        printf("Test 2 (get status): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (get status): FAIL\\n");
    }

    /* Test 3: is_healthy returns true for ONLINE */
    if (monitor_is_healthy(&mon, 0) == true) {
        printf("Test 3 (is_healthy ONLINE): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (is_healthy ONLINE): FAIL\\n");
    }

    /* Test 4: is_healthy returns false for OFFLINE */
    if (monitor_is_healthy(&mon, 1) == false) {
        printf("Test 4 (is_healthy OFFLINE): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (is_healthy OFFLINE): FAIL\\n");
    }

    /* Test 5: Get all by status */
    int count = monitor_get_all_by_status(&mon, STATUS_ONLINE, device_ids, 16);
    if (count == 1 && device_ids[0] == 0) {
        printf("Test 5 (get all by status): PASS\\n");
        passed++;
    } else {
        printf("Test 5 (get all by status): FAIL\\n");
    }

    /* Test 6: Get unhealthy devices */
    count = monitor_get_unhealthy_devices(&mon, device_ids, 16);
    bool found1 = false, found2 = false;
    for (int i = 0; i < count; i++) {
        if (device_ids[i] == 1) found1 = true;
        if (device_ids[i] == 2) found2 = true;
    }
    if (found1 && found2) {
        printf("Test 6 (unhealthy devices): PASS\\n");
        passed++;
    } else {
        printf("Test 6 (unhealthy devices): FAIL\\n");
    }

    /* Test 7: Status history */
    monitor_update_status(&mon, 0, STATUS_BUSY);
    int hist_count = monitor_get_status_history(&mon, 0, entries, MAX_HISTORY);
    if (hist_count >= 2) {
        printf("Test 7 (status history): PASS\\n");
        passed++;
    } else {
        printf("Test 7 (status history): FAIL (count=%d)\\n", hist_count);
    }

    monitor_destroy(&mon);

    printf("Score: %d/7\\n", passed);
    return passed == 7 ? 0 : 1;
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
