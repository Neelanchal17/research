#!/usr/bin/env python3
"""
Evaluation script for: Flash SSD Basic Implementation - Question 06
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
    int32_t *l2p_map;
    bool *trimmed;
    int num_logical_pages;
    int trimmed_count;
} TRIMHandler;
'''

TEST_HARNESS = '''
int main() {
    TRIMHandler handler;
    int passed = 0;
    trim_handler_init(&handler, 100);

    trim_handler_map_page(&handler, 0, 10);
    trim_handler_map_page(&handler, 1, 11);
    trim_handler_map_page(&handler, 2, 12);

    if (trim_handler_get_physical_page(&handler, 0) == 10) { printf("Test 1 (get physical): PASS\\n"); passed++; }
    else { printf("Test 1 (get physical): FAIL\\n"); }

    if (trim_handler_get_physical_page(&handler, 5) == -1) { printf("Test 2 (unmapped): PASS\\n"); passed++; }
    else { printf("Test 2 (unmapped): FAIL\\n"); }

    int freed = trim_handler_trim(&handler, 0);
    if (freed == 10) { printf("Test 3 (trim returns freed): PASS\\n"); passed++; }
    else { printf("Test 3 (trim returns freed): FAIL\\n"); }

    if (trim_handler_get_physical_page(&handler, 0) == -1) { printf("Test 4 (after trim): PASS\\n"); passed++; }
    else { printf("Test 4 (after trim): FAIL\\n"); }

    if (trim_handler_is_trimmed(&handler, 0) == true) { printf("Test 5 (is trimmed): PASS\\n"); passed++; }
    else { printf("Test 5 (is trimmed): FAIL\\n"); }

    if (trim_handler_is_trimmed(&handler, 1) == false) { printf("Test 6 (not trimmed): PASS\\n"); passed++; }
    else { printf("Test 6 (not trimmed): FAIL\\n"); }

    if (trim_handler_trim(&handler, 0) == -1) { printf("Test 7 (already trimmed): PASS\\n"); passed++; }
    else { printf("Test 7 (already trimmed): FAIL\\n"); }

    int freed_pages[10];
    int count = trim_handler_trim_range(&handler, 1, 2, freed_pages);
    if (count == 2) { printf("Test 8 (trim range): PASS\\n"); passed++; }
    else { printf("Test 8 (trim range): FAIL\\n"); }

    if (trim_handler_get_trimmed_count(&handler) == 3) { printf("Test 9 (trimmed count): PASS\\n"); passed++; }
    else { printf("Test 9 (trimmed count): FAIL\\n"); }

    trim_handler_destroy(&handler);
    printf("Score: %d/9\\n", passed);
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
