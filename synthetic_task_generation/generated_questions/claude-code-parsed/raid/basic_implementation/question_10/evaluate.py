#!/usr/bin/env python3
"""
Evaluation script for: RAID-4 Full Stripe Write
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
#define MAX_DISKS 8

typedef struct {
    int num_data_disks;
    int parity_disk;
    int blocks_per_disk;
    uint8_t disks[MAX_DISKS][1000][BLOCK_SIZE];
} RAID4Array;

typedef struct {
    int data_writes;
    int parity_writes;
    int data_reads;
    int parity_reads;
} RAID4IOStats;

/* Student implementation */
__STUDENT_CODE__

int main() {
    RAID4Array array;
    RAID4IOStats stats;
    int passed = 0;

    /* Test 1: Full stripe write with 4 data disks */
    raid4_init(&array, 4, 100);

    uint8_t block0[BLOCK_SIZE], block1[BLOCK_SIZE];
    uint8_t block2[BLOCK_SIZE], block3[BLOCK_SIZE];
    memset(block0, 0x11, BLOCK_SIZE);
    memset(block1, 0x22, BLOCK_SIZE);
    memset(block2, 0x33, BLOCK_SIZE);
    memset(block3, 0x44, BLOCK_SIZE);

    uint8_t *blocks[] = {block0, block1, block2, block3};
    stats = raid4_write_full_stripe(&array, 0, blocks);

    /* Full stripe: 4 data writes + 1 parity write, 0 reads */
    if (stats.data_writes == 4 && stats.parity_writes == 1 &&
        stats.data_reads == 0 && stats.parity_reads == 0) {
        printf("Test 1 (full stripe IO count): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (full stripe IO count): FAIL\\n");
    }

    /* Test 2: Verify parity is correct after full stripe write */
    if (raid4_verify_stripe(&array, 0)) {
        printf("Test 2 (parity correctness): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (parity correctness): FAIL\\n");
    }

    /* Test 3: Partial write IO count (subtractive parity) */
    uint8_t new_block[BLOCK_SIZE];
    memset(new_block, 0xAA, BLOCK_SIZE);
    stats = raid4_write_partial(&array, 0, 1, new_block);

    /* Partial: 1 data read, 1 parity read, 1 data write, 1 parity write */
    if (stats.data_writes == 1 && stats.parity_writes == 1 &&
        stats.data_reads == 1 && stats.parity_reads == 1) {
        printf("Test 3 (partial write IO count): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (partial write IO count): FAIL (dr=%d pr=%d dw=%d pw=%d)\\n",
               stats.data_reads, stats.parity_reads,
               stats.data_writes, stats.parity_writes);
    }

    /* Test 4: Parity still correct after partial write */
    if (raid4_verify_stripe(&array, 0)) {
        printf("Test 4 (parity after partial): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (parity after partial): FAIL\\n");
    }

    /* Test 5: Data actually updated */
    if (memcmp(array.disks[1][0], new_block, BLOCK_SIZE) == 0) {
        printf("Test 5 (data updated): PASS\\n");
        passed++;
    } else {
        printf("Test 5 (data updated): FAIL\\n");
    }

    /* Test 6: Read full stripe */
    uint8_t *read_blocks[4];
    uint8_t rb0[BLOCK_SIZE], rb1[BLOCK_SIZE], rb2[BLOCK_SIZE], rb3[BLOCK_SIZE];
    read_blocks[0] = rb0; read_blocks[1] = rb1;
    read_blocks[2] = rb2; read_blocks[3] = rb3;

    stats = raid4_read_full_stripe(&array, 0, read_blocks);
    bool read_ok = (memcmp(rb0, block0, BLOCK_SIZE) == 0) &&
                   (memcmp(rb1, new_block, BLOCK_SIZE) == 0) &&
                   (memcmp(rb2, block2, BLOCK_SIZE) == 0) &&
                   (memcmp(rb3, block3, BLOCK_SIZE) == 0);
    if (read_ok && stats.data_reads == 4) {
        printf("Test 6 (read full stripe): PASS\\n");
        passed++;
    } else {
        printf("Test 6 (read full stripe): FAIL\\n");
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
