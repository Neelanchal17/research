#!/usr/bin/env python3
"""
Evaluation script for: Flash SSD Basic Implementation - Question 10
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

typedef struct {
    int total_blocks;
    int user_blocks;
    int reserved_blocks;
    bool *user_block_free;
    bool *reserved_block_free;
    int free_user_count;
    int free_reserved_count;
} OverProvisioningManager;
'''

TEST_HARNESS = '''
int main() {
    OverProvisioningManager mgr;
    int passed = 0;
    // Use 100 total blocks with 0.28 over-provisioning fraction
    // reserved_blocks = (int)(100 * 0.28) = 28
    // user_blocks = 100 - 28 = 72
    op_manager_init(&mgr, 100, 0.28);

    if (op_manager_get_user_blocks(&mgr) == 72) { printf("Test 1 (user blocks): PASS\\n"); passed++; }
    else { printf("Test 1 (user blocks): FAIL (got %d, expected 72)\\n", op_manager_get_user_blocks(&mgr)); }

    if (op_manager_get_reserved_blocks(&mgr) == 28) { printf("Test 2 (reserved blocks): PASS\\n"); passed++; }
    else { printf("Test 2 (reserved blocks): FAIL (got %d, expected 28)\\n", op_manager_get_reserved_blocks(&mgr)); }

    if (op_manager_get_free_user_blocks(&mgr) == 72) { printf("Test 3 (free user blocks): PASS\\n"); passed++; }
    else { printf("Test 3 (free user blocks): FAIL (got %d, expected 72)\\n", op_manager_get_free_user_blocks(&mgr)); }

    int b1 = op_manager_allocate_user_block(&mgr);
    if (b1 == 0) { printf("Test 4 (allocate user): PASS\\n"); passed++; }
    else { printf("Test 4 (allocate user): FAIL (got %d, expected 0)\\n", b1); }

    op_manager_allocate_user_block(&mgr);
    if (op_manager_get_free_user_blocks(&mgr) == 70) { printf("Test 5 (after alloc): PASS\\n"); passed++; }
    else { printf("Test 5 (after alloc): FAIL (got %d, expected 70)\\n", op_manager_get_free_user_blocks(&mgr)); }

    op_manager_return_block(&mgr, 0);
    if (op_manager_get_free_user_blocks(&mgr) == 71) { printf("Test 6 (after return): PASS\\n"); passed++; }
    else { printf("Test 6 (after return): FAIL (got %d, expected 71)\\n", op_manager_get_free_user_blocks(&mgr)); }

    op_manager_destroy(&mgr);
    printf("Score: %d/6\\n", passed);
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
            _passed = _score >= 0.5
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
                _passed = _score >= 0.5
                return (_passed, _result, _score, None)
            else:
                _result = {
                    "score": 0.0,
                    "compiled": True,
                    "error": "Could not parse score from output",
                    "output": output
                }
                _score = _result.get("score", 0.0)
                _passed = _score >= 0.5
                return (_passed, _result, _score, None)
        except subprocess.TimeoutExpired:
            _result = {
                "score": 0.0,
                "compiled": True,
                "error": "Execution timed out"
            }
            _score = _result.get("score", 0.0)
            _passed = _score >= 0.5
            return (_passed, _result, _score, None)
        except Exception as e:
            _result = {
                "score": 0.0,
                "compiled": True,
                "error": str(e)
            }
            _score = _result.get("score", 0.0)
            _passed = _score >= 0.5
            return (_passed, _result, _score, None)


if __name__ == "__main__":
    # Test with a sample implementation
    test_code = '''
    // Sample implementation placeholder
    '''
    result = evaluate(test_code)
    print(f"Test result: {result}")
