#!/usr/bin/env python3
"""
Evaluation script for: XOR Parity Computation
Compiles and runs the student's C code with the test harness.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from output_structure import Response_structure

import re
import subprocess
import tempfile

TEST_HARNESS = '''
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdbool.h>
#include <stdint.h>
#include <stddef.h>

typedef struct {
    size_t block_size;
} XORParity;

/* Student implementation */
__STUDENT_CODE__

int main() {
    XORParity xp;
    int passed = 0;
    
    xor_parity_init(&xp, 4);
    
    /* Test 1: Simple parity computation */
    uint8_t b1[] = {0x12, 0x34, 0x56, 0x78};
    uint8_t b2[] = {0xAB, 0xCD, 0xEF, 0x01};
    uint8_t *blocks2[] = {b1, b2};
    uint8_t parity[4];
    uint8_t expected[] = {0x12^0xAB, 0x34^0xCD, 0x56^0xEF, 0x78^0x01};
    
    xor_compute_parity(&xp, blocks2, 2, parity);
    if (memcmp(parity, expected, 4) == 0) {
        printf("Test 1 (two block parity): PASS");
        passed++;
    } else {
        printf("Test 1 (two block parity): FAIL");
    }
    
    /* Test 2: Three block parity */
    uint8_t b3[] = {0xFF, 0x00, 0xAA, 0x55};
    uint8_t *blocks3[] = {b1, b2, b3};
    uint8_t parity3[4];
    uint8_t expected3[] = {0x12^0xAB^0xFF, 0x34^0xCD^0x00, 0x56^0xEF^0xAA, 0x78^0x01^0x55};
    
    xor_compute_parity(&xp, blocks3, 3, parity3);
    if (memcmp(parity3, expected3, 4) == 0) {
        printf("Test 2 (three block parity): PASS");
        passed++;
    } else {
        printf("Test 2 (three block parity): FAIL");
    }
    
    /* Test 3: Block reconstruction */
    uint8_t *remaining[] = {b1, b2};
    uint8_t reconstructed[4];
    
    xor_reconstruct_block(&xp, parity3, remaining, 2, reconstructed);
    if (memcmp(reconstructed, b3, 4) == 0) {
        printf("Test 3 (block reconstruction): PASS");
        passed++;
    } else {
        printf("Test 3 (block reconstruction): FAIL");
    }
    
    /* Test 4: Verify valid stripe */
    if (xor_verify_stripe(&xp, blocks3, 3, parity3)) {
        printf("Test 4 (verify valid stripe): PASS");
        passed++;
    } else {
        printf("Test 4 (verify valid stripe): FAIL");
    }
    
    /* Test 5: Detect invalid stripe */
    uint8_t bad_parity[] = {0x00, 0x00, 0x00, 0x00};
    if (!xor_verify_stripe(&xp, blocks3, 3, bad_parity)) {
        printf("Test 5 (detect invalid stripe): PASS");
        passed++;
    } else {
        printf("Test 5 (detect invalid stripe): FAIL");
    }
    
    printf("Score: %d/5", passed);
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
    response_str = response.code

    """Evaluate the student's C code implementation."""
    student_code = extract_c_code(response_str)

    full_code = TEST_HARNESS.replace('__STUDENT_CODE__', student_code)

    with tempfile.TemporaryDirectory() as tmpdir:
        src_file = os.path.join(tmpdir, 'solution.c')
        exe_file = os.path.join(tmpdir, 'solution')

        with open(src_file, 'w') as f:
            f.write(full_code)

        try:
            compile_result = subprocess.run(
                ['gcc', '-o', exe_file, src_file, '-lm'],
                capture_output=True,
                text=True,
                timeout=30
            )
        except subprocess.TimeoutExpired:
            _result = {
                "score": 0.0,
                "compiled": False,
                "error": "Compilation timed out"
            }

            _score = _result["score"]

            _passed = _score >= 0.5

            return (_passed, _result, _score, None)
        if compile_result.returncode != 0:
            _result = {
                "score": 0.0,
                "compiled": False,
                "error": compile_result.stderr
            }

            _score = _result["score"]

            _passed = _score >= 0.5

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
                _result = {
                    "score": passed / total,
                    "passed": passed,
                    "total": total,
                    "compiled": True,
                    "output": output
                }

                _score = _result["score"]

                _passed = _score >= 0.5

                return (_passed, _result, _score, None)
            else:
                _result = {
                    "score": 0.0,
                    "compiled": True,
                    "error": "Could not parse score from output",
                    "output": output
                }

                _score = _result["score"]

                _passed = _score >= 0.5

                return (_passed, _result, _score, None)
        except subprocess.TimeoutExpired:
            _result = {
                "score": 0.0,
                "compiled": True,
                "error": "Execution timed out"
            }

            _score = _result["score"]

            _passed = _score >= 0.5

            return (_passed, _result, _score, None)
        except Exception as e:
            _result = {
                "score": 0.0,
                "compiled": True,
                "error": str(e)
            }

            _score = _result["score"]

            _passed = _score >= 0.5

            return (_passed, _result, _score, None)


if __name__ == "__main__":
    # Simple test
    test_response = Response_structure(code="test")
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")
