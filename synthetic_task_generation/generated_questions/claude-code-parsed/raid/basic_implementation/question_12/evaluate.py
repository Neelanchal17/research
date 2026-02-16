#!/usr/bin/env python3
"""
Evaluation script for: RAID Hot Spare Management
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
#define MAX_SPARES 2
#define BLOCK_SIZE 64
#define BLOCKS_PER_DISK 100

typedef enum {
    DISK_HEALTHY,
    DISK_FAILED,
    DISK_REBUILDING,
    DISK_SPARE_STANDBY,
    DISK_SPARE_ACTIVE
} DiskState;

typedef struct {
    int disk_id;
    DiskState state;
    int rebuild_progress;
} DiskStatus;

typedef struct {
    uint8_t data[MAX_DISKS][BLOCKS_PER_DISK][BLOCK_SIZE];
    DiskState disk_states[MAX_DISKS];
    int num_data_disks;
    int spare_disks[MAX_SPARES];
    int num_spares;
    int active_spare;
} RAIDWithSpares;

typedef struct {
    bool array_healthy;
    bool degraded;
    bool rebuilding;
    int failed_disk;
    int spare_in_use;
    int rebuild_percent;
} ArrayHealth;

/* Student implementation */
__STUDENT_CODE__

int main() {
    RAIDWithSpares array;
    ArrayHealth health;
    DiskStatus status;
    int passed = 0;

    /* Test 1: Initialize with spare */
    int spares[] = {5};
    raid_spares_init(&array, 5, spares, 1);
    health = raid_get_health(&array);
    status = raid_get_disk_status(&array, 5);
    if (health.array_healthy && !health.degraded &&
        status.state == DISK_SPARE_STANDBY) {
        printf("Test 1 (init with spare): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (init with spare): FAIL\\n");
    }

    /* Test 2: Disk failure activates spare */
    raid_report_failure(&array, 2);
    health = raid_get_health(&array);
    if (health.degraded && health.rebuilding &&
        health.failed_disk == 2 && health.spare_in_use == 5) {
        printf("Test 2 (spare activated): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (spare activated): FAIL\\n");
    }

    /* Test 3: Rebuild progress tracking */
    for (int i = 0; i < 50; i++) {
        raid_rebuild_step(&array);
    }
    health = raid_get_health(&array);
    if (health.rebuild_percent == 50) {
        printf("Test 3 (rebuild progress): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (rebuild progress): FAIL (got %d%%)\\n",
               health.rebuild_percent);
    }

    /* Test 4: Complete rebuild restores health */
    raid_complete_rebuild(&array);
    health = raid_get_health(&array);
    status = raid_get_disk_status(&array, 5);
    if (health.array_healthy && !health.degraded && !health.rebuilding &&
        status.state == DISK_SPARE_ACTIVE) {
        printf("Test 4 (rebuild complete): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (rebuild complete): FAIL\\n");
    }

    /* Test 5: No spare available for second failure */
    raid_spares_init(&array, 5, spares, 1);
    raid_report_failure(&array, 2);
    raid_complete_rebuild(&array);
    /* Now fail another disk with no spare */
    int ret = raid_report_failure(&array, 3);
    health = raid_get_health(&array);
    if (health.degraded && !health.rebuilding && health.spare_in_use  < 0) {
        printf("Test 5 (no spare for second failure): PASS\\n");
        passed++;
    } else {
        printf("Test 5 (no spare for second failure): FAIL\\n");
    }

    /* Test 6: Add spare dynamically */
    if (raid_add_spare(&array, 6) == 0) {
        health = raid_get_health(&array);
        if (health.rebuilding && health.spare_in_use == 6) {
            printf("Test 6 (dynamic spare add): PASS\\n");
            passed++;
        } else {
            printf("Test 6 (dynamic spare add): FAIL\\n");
        }
    } else {
        printf("Test 6 (dynamic spare add): FAIL (add returned error)\\n");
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
