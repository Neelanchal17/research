#!/usr/bin/env python3
"""
Evaluation script for: RAID-10 Striped Mirrors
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

#define MAX_DISKS 8
#define BLOCK_SIZE 64
#define BLOCKS_PER_DISK 100

typedef struct {
    int num_disks;
    int num_pairs;
    uint8_t data[MAX_DISKS][BLOCKS_PER_DISK][BLOCK_SIZE];
    bool disk_failed[MAX_DISKS];
} RAID10Array;

typedef struct {
    int primary_disk;
    int mirror_disk;
    int offset;
} RAID10Location;

/* Student implementation */
__STUDENT_CODE__

int main() {
    RAID10Array array;
    RAID10Location loc;
    int passed = 0;

    /* Test 1: Initialization and capacity */
    if (raid10_init(&array, 6) == 0 && raid10_get_capacity(&array) == 300) {
        printf("Test 1 (init and capacity): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (init and capacity): FAIL\\n");
    }

    /* Test 2: Block mapping */
    /* 6 disks = 3 pairs. Block 0 -> pair 0 (disks 0,1), Block 1 -> pair 1 (disks 2,3) */
    raid10_map(&array, 0, &loc);
    bool map_ok = (loc.primary_disk == 0 && loc.mirror_disk == 1 && loc.offset == 0);
    raid10_map(&array, 1, &loc);
    map_ok = map_ok && (loc.primary_disk == 2 && loc.mirror_disk == 3 && loc.offset == 0);
    raid10_map(&array, 3, &loc);
    map_ok = map_ok && (loc.primary_disk == 0 && loc.mirror_disk == 1 && loc.offset == 1);
    if (map_ok) {
        printf("Test 2 (block mapping): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (block mapping): FAIL\\n");
    }

    /* Test 3: Write to both mirrors */
    uint8_t test_data[BLOCK_SIZE];
    memset(test_data, 0xAB, BLOCK_SIZE);
    raid10_write(&array, 5, test_data);
    raid10_map(&array, 5, &loc);
    bool write_ok = (memcmp(array.data[loc.primary_disk][loc.offset], test_data, BLOCK_SIZE) == 0) &&
                    (memcmp(array.data[loc.mirror_disk][loc.offset], test_data, BLOCK_SIZE) == 0);
    if (write_ok) {
        printf("Test 3 (mirrored write): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (mirrored write): FAIL\\n");
    }

    /* Test 4: Read from primary */
    uint8_t read_data[BLOCK_SIZE];
    raid10_read(&array, 5, read_data);
    if (memcmp(read_data, test_data, BLOCK_SIZE) == 0) {
        printf("Test 4 (read from primary): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (read from primary): FAIL\\n");
    }

    /* Test 5: Read from mirror after primary failure */
    raid10_fail_disk(&array, loc.primary_disk);
    memset(read_data, 0, BLOCK_SIZE);
    raid10_read(&array, 5, read_data);
    if (memcmp(read_data, test_data, BLOCK_SIZE) == 0) {
        printf("Test 5 (read from mirror): PASS\\n");
        passed++;
    } else {
        printf("Test 5 (read from mirror): FAIL\\n");
    }

    /* Test 6: Fault tolerance check */
    raid10_init(&array, 4);
    if (raid10_is_fault_tolerant(&array)) {
        raid10_fail_disk(&array, 0);
        if (raid10_is_fault_tolerant(&array)) {
            raid10_fail_disk(&array, 1);  /* Same pair - should lose tolerance */
            if (!raid10_is_fault_tolerant(&array)) {
                printf("Test 6 (fault tolerance check): PASS\\n");
                passed++;
            } else {
                printf("Test 6 (fault tolerance check): FAIL (should not be tolerant)\\n");
            }
        } else {
            printf("Test 6 (fault tolerance check): FAIL (should still be tolerant)\\n");
        }
    } else {
        printf("Test 6 (fault tolerance check): FAIL (initial not tolerant)\\n");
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
