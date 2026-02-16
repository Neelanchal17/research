#!/usr/bin/env python3
"""
Evaluation script for: RAID-5 Rotating Parity Mapper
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


typedef struct {
    int num_disks;
    int blocks_per_disk;
} RAID5Mapper;

typedef struct {
    int disk;
    int offset;
    bool is_parity;
} PhysicalBlock;

typedef struct {
    PhysicalBlock data_block;
    PhysicalBlock parity_block;
    PhysicalBlock other_data[16];
    int num_other_data;
} StripeInfo;

/* Student implementation */
__STUDENT_CODE__

int main() {
    RAID5Mapper mapper;
    PhysicalBlock block;
    StripeInfo info;
    int passed = 0;

    /* Test 1: Parity rotation - 4 disks */
    raid5_init(&mapper, 4, 100);
    int expected_parity[] = {0, 1, 2, 3, 0, 1, 2, 3};
    int parity_correct = 1;
    for (int s = 0; s < 8; s++) {
        if (raid5_get_parity_disk(&mapper, s) != expected_parity[s]) {
            parity_correct = 0;
            break;
        }
    }
    if (parity_correct) {
        printf("Test 1 (parity rotation): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (parity rotation): FAIL\\n");
    }

    /* Test 2: Logical block 0 mapping (stripe 0, parity on disk 0) */
    /* Data blocks on disks 1,2,3 - block 0 -> disk 1, offset 0 */
    raid5_init(&mapper, 4, 100);
    if (raid5_logical_to_physical(&mapper, 0, &block) == 0 &&
        block.disk == 1 && block.offset == 0 && !block.is_parity) {
        printf("Test 2 (block 0 mapping): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (block 0 mapping): FAIL (disk=%d, offset=%d)\\n",
               block.disk, block.offset);
    }

    /* Test 3: Block 3 should be on stripe 1 (parity on disk 1) */
    /* Stripe 1: data on disks 0,2,3 - logical 3 is first of stripe 1 -> disk 0 */
    if (raid5_logical_to_physical(&mapper, 3, &block) == 0 &&
        block.disk == 0 && block.offset == 1) {
        printf("Test 3 (block 3 mapping): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (block 3 mapping): FAIL (disk=%d, offset=%d)\\n",
               block.disk, block.offset);
    }

    /* Test 4: Capacity calculation */
    raid5_init(&mapper, 5, 200);
    /* 5 disks, 200 blocks each, 4 data blocks per stripe */
    /* Total stripes = 200, capacity = 200 * 4 = 800 */
    if (raid5_get_capacity(&mapper) == 800) {
        printf("Test 4 (capacity): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (capacity): FAIL (got %d, expected 800)\\n",
               raid5_get_capacity(&mapper));
    }

    /* Test 5: Stripe info for reconstruction */
    raid5_init(&mapper, 4, 100);
    if (raid5_get_stripe_info(&mapper, 0, &info) == 0 &&
        info.parity_block.disk == 0 &&
        info.num_other_data == 2) {
        printf("Test 5 (stripe info): PASS\\n");
        passed++;
    } else {
        printf("Test 5 (stripe info): FAIL\\n");
    }

    /* Test 6: Out of range returns error */
    raid5_init(&mapper, 4, 100);
    if (raid5_logical_to_physical(&mapper, 500, &block) < 0) {
        printf("Test 6 (out of range): PASS\\n");
        passed++;
    } else {
        printf("Test 6 (out of range): FAIL\\n");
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
