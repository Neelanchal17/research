#!/usr/bin/env python3
"""
Evaluation script for: Flash SSD Basic Implementation - Question 01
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
#include <string.h>

#define MAX_DATA_LEN 64
#define INVALID_PPA -1

typedef struct {
    int32_t *l2p_map;
    int32_t *p2l_map;
    char **page_data;
    bool *page_valid;
    int num_logical_pages;
    int num_physical_pages;
    int pages_per_block;
    int next_free_page;
} PageLevelFTL;
'''

TEST_HARNESS = '''
int main() {
    PageLevelFTL ftl;
    int passed = 0;
    ftl_init(&ftl, 16, 32, 4);

    int p1 = ftl_write(&ftl, 0, "A");
    if (p1 == 0) { printf("Test 1 (first write): PASS\\n"); passed++; }
    else { printf("Test 1 (first write): FAIL\\n"); }

    int p2 = ftl_write(&ftl, 1, "B");
    if (p2 == 1) { printf("Test 2 (second write): PASS\\n"); passed++; }
    else { printf("Test 2 (second write): FAIL\\n"); }

    int p3 = ftl_write(&ftl, 0, "A2");
    if (p3 == 2) { printf("Test 3 (overwrite): PASS\\n"); passed++; }
    else { printf("Test 3 (overwrite): FAIL\\n"); }

    char *data = ftl_read(&ftl, 0);
    if (data && strcmp(data, "A2") == 0) { printf("Test 4 (read updated): PASS\\n"); passed++; }
    else { printf("Test 4 (read updated): FAIL\\n"); }

    data = ftl_read(&ftl, 1);
    if (data && strcmp(data, "B") == 0) { printf("Test 5 (read original): PASS\\n"); passed++; }
    else { printf("Test 5 (read original): FAIL\\n"); }

    data = ftl_read(&ftl, 5);
    if (data == NULL) { printf("Test 6 (read unmapped): PASS\\n"); passed++; }
    else { printf("Test 6 (read unmapped): FAIL\\n"); }

    int valid = ftl_get_valid_page_count(&ftl, 0);
    if (valid == 2) { printf("Test 7 (valid page count): PASS\\n"); passed++; }
    else { printf("Test 7 (valid page count): FAIL\\n"); }

    int free_count = ftl_get_free_page_count(&ftl);
    if (free_count == 29) { printf("Test 8 (free page count): PASS\\n"); passed++; }
    else { printf("Test 8 (free page count): FAIL\\n"); }

    ftl_destroy(&ftl);
    printf("Score: %d/8\\n", passed);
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
