#!/usr/bin/env python3
"""
Evaluation script for: RAID-0 Striping Mapper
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
    int total_capacity;
} RAID0Mapper;

typedef struct {
    int disk;
    int offset;
} PhysicalLocation;

/* Student implementation */
__STUDENT_CODE__

int main() {
    RAID0Mapper mapper;
    PhysicalLocation loc;
    int passed = 0;

    /* Test 1: First block maps to disk 0, offset 0 */
    raid0_init(&mapper, 4, 100);
    if (raid0_logical_to_physical(&mapper, 0, &loc) == 0 &&
        loc.disk == 0 && loc.offset == 0) {
        printf("Test 1 (first block mapping): PASS");
        passed++;
    } else {
        printf("Test 1 (first block mapping): FAIL");
    }

    /* Test 2: Verify striping pattern for blocks 0-7 */
    raid0_init(&mapper, 4, 100);
    int expected_disks[] = {0, 1, 2, 3, 0, 1, 2, 3};
    int expected_offsets[] = {0, 0, 0, 0, 1, 1, 1, 1};
    int correct = 1;
    for (int i = 0; i < 8; i++) {
        if (raid0_logical_to_physical(&mapper, i, &loc) != 0 ||
            loc.disk != expected_disks[i] || loc.offset != expected_offsets[i]) {
            correct = 0;
            break;
        }
    }
    if (correct) {
        printf("Test 2 (striping pattern): PASS");
        passed++;
    } else {
        printf("Test 2 (striping pattern): FAIL");
    }

    /* Test 3: Physical to logical mapping */
    raid0_init(&mapper, 4, 100);
    if (raid0_physical_to_logical(&mapper, 2, 5) == 22) {
        printf("Test 3 (physical to logical): PASS");
        passed++;
    } else {
        printf("Test 3 (physical to logical): FAIL (got %d, expected 22)",
               raid0_physical_to_logical(&mapper, 2, 5));
    }

    /* Test 4: Round-trip consistency */
    raid0_init(&mapper, 5, 200);
    int test_lbas[] = {0, 1, 17, 99, 456, 999};
    correct = 1;
    for (int i = 0; i < 6; i++) {
        if (raid0_logical_to_physical(&mapper, test_lbas[i], &loc) != 0 ||
            raid0_physical_to_logical(&mapper, loc.disk, loc.offset) != test_lbas[i]) {
            correct = 0;
            break;
        }
    }
    if (correct) {
        printf("Test 4 (round-trip consistency): PASS");
        passed++;
    } else {
        printf("Test 4 (round-trip consistency): FAIL");
    }

    /* Test 5: Total capacity calculation */
    raid0_init(&mapper, 8, 1000);
    if (raid0_get_total_capacity(&mapper) == 8000) {
        printf("Test 5 (total capacity): PASS");
        passed++;
    } else {
        printf("Test 5 (total capacity): FAIL (got %d, expected 8000)",
               raid0_get_total_capacity(&mapper));
    }

    /* Test 6: Out of range logical block */
    raid0_init(&mapper, 4, 100);
    if (raid0_logical_to_physical(&mapper, 400, &loc) < 0) {
        printf("Test 6 (out of range): PASS");
        passed++;
    } else {
        printf("Test 6 (out of range): FAIL");
    }

    printf("Score: %d/6", passed);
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
