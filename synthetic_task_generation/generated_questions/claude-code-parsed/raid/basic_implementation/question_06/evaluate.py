#!/usr/bin/env python3
"""
Evaluation script for: RAID Rebuild Process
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
#include <errno.h>

#define BLOCK_SIZE 64
#define NUM_DISKS 5
#define BLOCKS_PER_DISK 100

typedef struct {
    uint8_t data[NUM_DISKS][BLOCKS_PER_DISK][BLOCK_SIZE];
    bool disk_failed[NUM_DISKS];
    int failed_disk;
} RAIDArray;

typedef struct {
    int stripes_total;
    int stripes_rebuilt;
    bool complete;
    int target_disk;
} RebuildStatus;

/* Student implementation */
__STUDENT_CODE__

int main() {
    RAIDArray array;
    RebuildStatus status;
    int passed = 0;

    /* Test 1: Array integrity before failure */
    raid_init_test_data(&array);
    if (raid_verify_integrity(&array)) {
        printf("Test 1 (initial integrity): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (initial integrity): FAIL\\n");
    }

    /* Test 2: Single stripe rebuild */
    uint8_t original_block[BLOCK_SIZE];
    memcpy(original_block, array.data[2][0], BLOCK_SIZE);
    raid_fail_disk(&array, 2);
    memset(array.data[2][0], 0xFF, BLOCK_SIZE);  /* Corrupt failed disk */

    if (raid_rebuild_stripe(&array, 0, 2) == 0 &&
        memcmp(array.data[2][0], original_block, BLOCK_SIZE) == 0) {
        printf("Test 2 (single stripe rebuild): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (single stripe rebuild): FAIL\\n");
    }

    /* Test 3: Full rebuild */
    raid_init_test_data(&array);
    raid_fail_disk(&array, 1);
    /* Corrupt all blocks on failed disk */
    memset(array.data[1], 0xFF, BLOCKS_PER_DISK * BLOCK_SIZE);

    if (raid_rebuild_all(&array, 1, &status) == 0) {
        printf("Test 3 (full rebuild): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (full rebuild): FAIL\\n");
    }

    /* Test 4: Integrity after rebuild */
    if (raid_verify_integrity(&array)) {
        printf("Test 4 (integrity after rebuild): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (integrity after rebuild): FAIL\\n");
    }

    /* Test 5: Rebuild status tracking */
    if (status.complete && status.stripes_rebuilt == BLOCKS_PER_DISK) {
        printf("Test 5 (rebuild status): PASS\\n");
        passed++;
    } else {
        printf("Test 5 (rebuild status): FAIL (complete=%d, rebuilt=%d)\\n",
               status.complete, status.stripes_rebuilt);
    }

    /* Test 6: Cannot rebuild with two failed disks */
    raid_init_test_data(&array);
    raid_fail_disk(&array, 0);
    raid_fail_disk(&array, 1);
    if (raid_start_rebuild(&array, 0, &status) < 0) {
        printf("Test 6 (double failure detection): PASS\\n");
        passed++;
    } else {
        printf("Test 6 (double failure detection): FAIL\\n");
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
