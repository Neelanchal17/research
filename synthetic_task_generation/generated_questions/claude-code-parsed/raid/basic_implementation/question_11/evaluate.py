#!/usr/bin/env python3
"""
Evaluation script for: RAID Degraded Mode Operations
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

#define BLOCK_SIZE 64
#define NUM_DISKS 5
#define BLOCKS_PER_DISK 100

typedef struct {
    uint8_t disks[NUM_DISKS][BLOCKS_PER_DISK][BLOCK_SIZE];
    bool disk_failed[NUM_DISKS];
    int failed_disk_id;
    bool degraded;
} RAID5Degraded;

typedef struct {
    bool success;
    int reads_performed;
    int writes_performed;
    bool reconstructed;
} DegradedIOResult;

/* Student implementation */
__STUDENT_CODE__

/* Helper to initialize with known data and parity */
void setup_test_stripe(RAID5Degraded *array, int stripe) {
    for (int d = 0; d < NUM_DISKS - 1; d++) {
        for (int i = 0; i < BLOCK_SIZE; i++) {
            array->disks[d][stripe][i] = (uint8_t)(d * 10 + i);
        }
    }
    /* Compute parity in last disk */
    memset(array->disks[NUM_DISKS-1][stripe], 0, BLOCK_SIZE);
    for (int d = 0; d < NUM_DISKS - 1; d++) {
        for (int i = 0; i < BLOCK_SIZE; i++) {
            array->disks[NUM_DISKS-1][stripe][i] ^= array->disks[d][stripe][i];
        }
    }
}

int main() {
    RAID5Degraded array;
    DegradedIOResult result;
    int passed = 0;
    uint8_t data[BLOCK_SIZE];

    /* Test 1: Normal read (no degradation) */
    raid5d_init(&array);
    setup_test_stripe(&array, 0);
    result = raid5d_read_block(&array, 0, 1, data);
    if (result.success && !result.reconstructed && result.reads_performed == 1) {
        printf("Test 1 (normal read): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (normal read): FAIL\\n");
    }

    /* Test 2: Enter degraded mode */
    raid5d_fail_disk(&array, 2);
    if (raid5d_is_degraded(&array) && raid5d_get_failed_disk(&array) == 2) {
        printf("Test 2 (enter degraded): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (enter degraded): FAIL\\n");
    }

    /* Test 3: Read from healthy disk in degraded mode */
    result = raid5d_read_block(&array, 0, 1, data);
    if (result.success && !result.reconstructed && result.reads_performed == 1) {
        printf("Test 3 (degraded read healthy): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (degraded read healthy): FAIL\\n");
    }

    /* Test 4: Reconstruct read from failed disk */
    /* Save original data for comparison */
    uint8_t original[BLOCK_SIZE];
    memcpy(original, array.disks[2][0], BLOCK_SIZE);
    /* Clear the failed disk data to simulate loss */
    memset(array.disks[2][0], 0xFF, BLOCK_SIZE);

    result = raid5d_read_block(&array, 0, 2, data);
    if (result.success && result.reconstructed &&
        result.reads_performed == NUM_DISKS - 1 &&
        memcmp(data, original, BLOCK_SIZE) == 0) {
        printf("Test 4 (reconstruct read): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (reconstruct read): FAIL\\n");
    }

    /* Test 5: Write to healthy disk in degraded mode */
    raid5d_init(&array);
    setup_test_stripe(&array, 1);
    raid5d_fail_disk(&array, 2);

    uint8_t new_data[BLOCK_SIZE];
    memset(new_data, 0xBB, BLOCK_SIZE);
    result = raid5d_write_block(&array, 1, 0, new_data);
    if (result.success && memcmp(array.disks[0][1], new_data, BLOCK_SIZE) == 0) {
        printf("Test 5 (degraded write): PASS\\n");
        passed++;
    } else {
        printf("Test 5 (degraded write): FAIL\\n");
    }

    /* Test 6: Cannot fail second disk */
    int ret = raid5d_fail_disk(&array, 3);
    if (ret  < 0) {
        printf("Test 6 (prevent double failure): PASS\\n");
        passed++;
    } else {
        printf("Test 6 (prevent double failure): FAIL\\n");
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
