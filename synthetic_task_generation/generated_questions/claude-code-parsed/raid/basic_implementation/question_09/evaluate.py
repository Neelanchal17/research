#!/usr/bin/env python3
"""
Evaluation script for: RAID Capacity Calculator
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
#include <math.h>

typedef enum {
    RAID_0,
    RAID_1,
    RAID_4,
    RAID_5,
    RAID_6,
    RAID_10
} RAIDLevel;

typedef struct {
    RAIDLevel level;
    int num_disks;
    uint64_t disk_size_bytes;
    int mirror_count;
} RAIDConfig;

typedef struct {
    uint64_t usable_capacity;
    uint64_t raw_capacity;
    double efficiency;
    int fault_tolerance;
    int min_disks_required;
    bool valid_config;
    const char *error_msg;
} RAIDCapacityResult;

/* Student implementation */
__STUDENT_CODE__

int main() {
    RAIDConfig config;
    RAIDCapacityResult result;
    int passed = 0;

    /* Test 1: RAID-0 - 4 disks x 1TB each = 4TB usable */
    config = (RAIDConfig){RAID_0, 4, 1000000000000ULL, 0};
    result = raid_calculate_capacity(&config);
    if (result.valid_config &&
        result.usable_capacity == 4000000000000ULL &&
        result.fault_tolerance == 0 &&
        fabs(result.efficiency - 1.0) < 0.01) {
        printf("Test 1 (RAID-0): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (RAID-0): FAIL\\n");
    }

    /* Test 2: RAID-1 - 2 disks x 1TB = 1TB usable */
    config = (RAIDConfig){RAID_1, 2, 1000000000000ULL, 2};
    result = raid_calculate_capacity(&config);
    if (result.valid_config &&
        result.usable_capacity == 1000000000000ULL &&
        result.fault_tolerance == 1 &&
        fabs(result.efficiency - 0.5) < 0.01) {
        printf("Test 2 (RAID-1): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (RAID-1): FAIL (eff=%.2f)\\n", result.efficiency);
    }

    /* Test 3: RAID-5 - 5 disks x 1TB = 4TB usable */
    config = (RAIDConfig){RAID_5, 5, 1000000000000ULL, 0};
    result = raid_calculate_capacity(&config);
    if (result.valid_config &&
        result.usable_capacity == 4000000000000ULL &&
        result.fault_tolerance == 1 &&
        fabs(result.efficiency - 0.8) < 0.01) {
        printf("Test 3 (RAID-5): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (RAID-5): FAIL\\n");
    }

    /* Test 4: RAID-6 - 6 disks x 1TB = 4TB usable, 2 disk tolerance */
    config = (RAIDConfig){RAID_6, 6, 1000000000000ULL, 0};
    result = raid_calculate_capacity(&config);
    if (result.valid_config &&
        result.usable_capacity == 4000000000000ULL &&
        result.fault_tolerance == 2) {
        printf("Test 4 (RAID-6): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (RAID-6): FAIL (ft=%d)\\n", result.fault_tolerance);
    }

    /* Test 5: RAID-10 - 4 disks x 1TB = 2TB usable */
    config = (RAIDConfig){RAID_10, 4, 1000000000000ULL, 0};
    result = raid_calculate_capacity(&config);
    if (result.valid_config &&
        result.usable_capacity == 2000000000000ULL &&
        result.fault_tolerance == 1 &&
        fabs(result.efficiency - 0.5) < 0.01) {
        printf("Test 5 (RAID-10): PASS\\n");
        passed++;
    } else {
        printf("Test 5 (RAID-10): FAIL\\n");
    }

    /* Test 6: Invalid config - RAID-5 with only 2 disks */
    config = (RAIDConfig){RAID_5, 2, 1000000000000ULL, 0};
    result = raid_calculate_capacity(&config);
    if (!result.valid_config) {
        printf("Test 6 (invalid config): PASS\\n");
        passed++;
    } else {
        printf("Test 6 (invalid config): FAIL\\n");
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
