#!/usr/bin/env python3
import sys
import os

# Add current directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from output_structure import Response_structure

"""
Evaluation script for: Basic Implementation Question 19: Device Timeout Manager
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

#define MAX_OPERATIONS 256

struct operation {
    int op_id;
    uint64_t deadline_ms;
    bool active;
};

struct timeout_manager {
    struct operation operations[MAX_OPERATIONS];
    int active_count;
};

/* Forward declarations */
void timeout_init(struct timeout_manager *tm);
bool timeout_start_operation(struct timeout_manager *tm, int op_id, uint64_t timeout_ms);
bool timeout_check(struct timeout_manager *tm, int op_id, uint64_t current_time_ms);
bool timeout_complete_operation(struct timeout_manager *tm, int op_id);
int timeout_get_expired(struct timeout_manager *tm, uint64_t current_time_ms, int *out_ids, int max_ids);
int timeout_get_active_count(struct timeout_manager *tm);

/* Student's implementation */
'''

TEST_HARNESS = '''
int main() {
    int passed = 0;
    struct timeout_manager tm;
    int expired_ids[10];

    /* Test 1: Start operation */
    timeout_init(&tm);
    bool result = timeout_start_operation(&tm, 1, 100);
    if (result && timeout_get_active_count(&tm) == 1) {
        printf("Test 1 (start operation): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (start operation): FAIL\\n");
    }

    /* Test 2: Duplicate op_id rejected */
    timeout_init(&tm);
    timeout_start_operation(&tm, 1, 100);
    result = timeout_start_operation(&tm, 1, 50);
    if (!result) {
        printf("Test 2 (duplicate rejected): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (duplicate rejected): FAIL\\n");
    }

    /* Test 3: Check timeout - not expired */
    timeout_init(&tm);
    timeout_start_operation(&tm, 1, 100);
    if (!timeout_check(&tm, 1, 50)) {
        printf("Test 3 (not expired): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (not expired): FAIL\\n");
    }

    /* Test 4: Check timeout - expired */
    timeout_init(&tm);
    timeout_start_operation(&tm, 1, 100);
    if (timeout_check(&tm, 1, 150)) {
        printf("Test 4 (expired): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (expired): FAIL\\n");
    }

    /* Test 5: Complete operation */
    timeout_init(&tm);
    timeout_start_operation(&tm, 1, 100);
    timeout_start_operation(&tm, 2, 200);
    result = timeout_complete_operation(&tm, 1);
    if (result && timeout_get_active_count(&tm) == 1) {
        printf("Test 5 (complete operation): PASS\\n");
        passed++;
    } else {
        printf("Test 5 (complete operation): FAIL\\n");
    }

    /* Test 6: Get expired operations */
    timeout_init(&tm);
    timeout_start_operation(&tm, 1, 100);
    timeout_start_operation(&tm, 2, 200);
    timeout_start_operation(&tm, 3, 150);
    int count = timeout_get_expired(&tm, 160, expired_ids, 10);
    if (count == 2) {
        printf("Test 6 (get expired): PASS\\n");
        passed++;
    } else {
        printf("Test 6 (get expired): FAIL (count=%d)\\n", count);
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
