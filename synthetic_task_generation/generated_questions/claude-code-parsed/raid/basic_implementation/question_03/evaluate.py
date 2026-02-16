#!/usr/bin/env python3
"""
Evaluation script for: RAID Hot Spare Support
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
#include <stdint.h>
#include <stdbool.h>
#include <string.h>

#define MAX_DISKS 8
#define MAX_HOT_SPARES 2
#define BLOCK_SIZE 64
#define NUM_BLOCKS 100

typedef struct {
    uint8_t data[NUM_BLOCKS][BLOCK_SIZE];
    bool failed;
    bool is_hot_spare;
    bool in_rebuild;
} RAIDDisk;

typedef struct {
    RAIDDisk disks[MAX_DISKS];
    int num_data_disks;
    int num_hot_spares;
    int hot_spare_indices[MAX_HOT_SPARES];
    int rebuild_progress;
    int failed_disk;
    int active_spare;
} RAIDArray;

__STUDENT_CODE__

int main() {
    RAIDArray array;
    int passed = 0;

    /* Test 1: Initialize with hot spare */
    raid_init(&array, 4, 1);
    raid_add_hot_spare(&array, 5);
    if (array.num_hot_spares == 1) {
        printf("Test 1 (hot spare added): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (hot spare added): FAIL\\n");
    }

    /* Test 2: Array not degraded initially */
    if (!raid_is_degraded(&array)) {
        printf("Test 2 (not degraded): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (not degraded): FAIL\\n");
    }

    /* Test 3: Disk failure triggers hot spare */
    raid_fail_disk(&array, 2);
    if (array.disks[5].in_rebuild) {
        printf("Test 3 (hot spare activated): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (hot spare activated): FAIL\\n");
    }

    /* Test 4: Rebuild progress */
    for (int i = 0; i < 50; i++) {
        raid_rebuild_step(&array);
    }
    int progress = raid_get_rebuild_progress(&array);
    if (progress >= 45 && progress <= 55) {
        printf("Test 4 (rebuild progress %d%%): PASS\\n", progress);
        passed++;
    } else {
        printf("Test 4 (rebuild progress %d%%): FAIL\\n", progress);
    }

    printf("Score: %d/4\\n", passed);
    return passed == 4 ? 0 : 1;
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
