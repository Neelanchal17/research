#!/usr/bin/env python3
"""
Evaluation script for: Basic Implementation Question 4: Checkpoint Region Management
Compiles and runs the student's C code with the test harness.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from output_structure import Response_structure
import re
import subprocess
import tempfile


HEADER_CODE = '''
#include <stdio.h>
#include <stdint.h>
#include <stdbool.h>
#include <stddef.h>

#define MAX_IMAP_PIECES 32

typedef struct {
    uint32_t timestamp;
    uint32_t log_end;
    int32_t imap_addrs[MAX_IMAP_PIECES];
    int num_pieces;
    bool is_valid;
} CheckpointRegion;
'''

TEST_HARNESS = '''
int main(){
    int passed = 0;
    CheckpointRegion cr;

/* Test 1: Initialize and parse valid CR */
    cr_init(&cr);
    int32_t addrs[] = {100, 200, 300};
    if (cr_parse(&cr, 1000, addrs, 3, 500) == true) {
        printf("Test 1 (parse valid): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (parse valid): FAIL\\n");
    }

    /* Test 2: Get timestamp and log_end */
    if (cr_get_timestamp(&cr) == 1000 && cr_get_log_end(&cr) == 500) {
        printf("Test 2 (get values): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (get values): FAIL\\n");
    }

    /* Test 3: Get imap addresses */
    if (cr_get_imap_addr(&cr, 0) == 100 &&
        cr_get_imap_addr(&cr, 1) == 200 &&
        cr_get_imap_addr(&cr, 2) == 300 &&
        cr_get_num_pieces(&cr) == 3) {
        printf("Test 3 (imap addrs): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (imap addrs): FAIL\\n");
    }

    /* Test 4: Invalid index returns -1 */
    if (cr_get_imap_addr(&cr, 10) == -1 && cr_get_imap_addr(&cr, -1) == -1) {
        printf("Test 4 (invalid index): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (invalid index): FAIL\\n");
    }

    /* Test 5: Validate checkpoint */
    if (cr_validate(&cr) == true) {
        printf("Test 5 (validate): PASS\\n");
        passed++;
    } else {
        printf("Test 5 (validate): FAIL\\n");
    }

    /* Test 6: Empty CR is invalid */
    CheckpointRegion cr2;
    cr_init(&cr2);
    if (cr_validate(&cr2) == false) {
        printf("Test 6 (empty invalid): PASS\\n");
        passed++;
    } else {
        printf("Test 6 (empty invalid): FAIL\\n");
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
    response_str = response.code

    """Evaluate the student's C code implementation."""
    student_code = extract_c_code(response_str)

    full_code = HEADER_CODE + '\n' + student_code + '\n' + TEST_HARNESS

    with tempfile.TemporaryDirectory() as tmpdir:
        src_file = os.path.join(tmpdir, 'solution.c')
        exe_file = os.path.join(tmpdir, 'solution')

        with open(src_file, 'w') as f:
            f.write(full_code)

        compile_result = subprocess.run(
            ['gcc', '-o', exe_file, src_file, '-lm'],
            capture_output=True, text=True, timeout=30
        )

        if compile_result.returncode != 0:
            result_score = 0.0
            passed = result_score >= 0.5
            return (passed, {"score": result_score}, result_score, None)

        try:
            run_result = subprocess.run(
                [exe_file], capture_output=True, text=True, timeout=30
            )
            output = run_result.stdout

            score_match = re.search(r'Score:\s*(\d+)/(\d+)', output)
            if score_match:
                passed = int(score_match.group(1))
                total = int(score_match.group(2))
                result_score = passed / total
                passed = result_score >= 0.5
                return (passed, {"score": result_score}, result_score, None)
            result_score = 0.0
            passed = result_score >= 0.5
            return (passed, {"score": result_score}, result_score, None)
        except subprocess.TimeoutExpired:
            result_score = 0.0
            passed = result_score >= 0.5
            return (passed, {"score": result_score}, result_score, None)
        except Exception as e:
            result_score = 0.0
            passed = result_score >= 0.5
            return (passed, {"score": result_score}, result_score, None)


if __name__ == "__main__":
    # Simple test
    test_response = Response_structure(code="test code")
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")
