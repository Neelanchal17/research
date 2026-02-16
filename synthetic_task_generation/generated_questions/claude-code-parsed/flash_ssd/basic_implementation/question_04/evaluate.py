#!/usr/bin/env python3
"""
Evaluation script for: Flash SSD Basic Implementation - Question 04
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
    int *valid_counts;
    int num_blocks;
    int pages_per_block;
} GreedyGCSelector;
'''

TEST_HARNESS = '''
int main() {
    GreedyGCSelector gc;
    int passed = 0;
    gc_selector_init(&gc, 8, 64);

    // Initialize ALL blocks with non-zero valid counts to avoid uninitialized blocks
    // being selected as victims (blocks with 0 valid pages would otherwise win)
    for (int i = 0; i < 8; i++) {
        gc_selector_update_valid_count(&gc, i, 64);  // Start all blocks as full
    }

    // Now set specific valid counts for the blocks we want to test
    gc_selector_update_valid_count(&gc, 0, 32);
    gc_selector_update_valid_count(&gc, 1, 10);
    gc_selector_update_valid_count(&gc, 2, 50);
    gc_selector_update_valid_count(&gc, 3, 10);

    // Block 1 and 3 both have 10 valid pages - the minimum among blocks 0-3
    // Blocks 4-7 have 64 valid pages, so they won't be selected
    int victim = gc_selector_select_victim(&gc, NULL, 0);
    if (victim == 1 || victim == 3) { printf("Test 1 (select victim): PASS\\n"); passed++; }
    else { printf("Test 1 (select victim): FAIL (got %d, expected 1 or 3)\\n", victim); }

    int exclude[] = {1};
    victim = gc_selector_select_victim(&gc, exclude, 1);
    if (victim == 3) { printf("Test 2 (select with exclude): PASS\\n"); passed++; }
    else { printf("Test 2 (select with exclude): FAIL (got %d, expected 3)\\n", victim); }

    int reclaimable = gc_selector_get_reclaimable_pages(&gc, 1);
    if (reclaimable == 54) { printf("Test 3 (reclaimable pages): PASS\\n"); passed++; }
    else { printf("Test 3 (reclaimable pages): FAIL (got %d, expected 54)\\n", reclaimable); }

    gc_selector_decrement_valid(&gc, 0);
    gc_selector_decrement_valid(&gc, 0);
    gc_selector_increment_valid(&gc, 1);
    // After: block 0 has 30, block 1 has 11, block 3 has 10 (minimum)
    victim = gc_selector_select_victim(&gc, NULL, 0);
    if (victim == 3) { printf("Test 4 (after decrement): PASS\\n"); passed++; }
    else { printf("Test 4 (after decrement): FAIL (got %d, expected 3)\\n", victim); }

    gc_selector_destroy(&gc);
    printf("Score: %d/4\\n", passed);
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
