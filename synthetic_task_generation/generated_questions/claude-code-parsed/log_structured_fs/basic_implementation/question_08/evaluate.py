#!/usr/bin/env python3
"""
Evaluation script for: Basic Implementation Question 8: Versioned Inode Map
Compiles and runs the student's C code with the test harness.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from output_structure import Response_structure
import re
import subprocess
import tempfile


HEADER_CODE = '''
#include <stdio.h>
#include <stdint.h>
#include <stdbool.h>
#include <stddef.h>

typedef struct {
    int32_t addr;
    uint32_t version;
} InodeEntry;

typedef struct {
    InodeEntry *entries;
    size_t max_inodes;
} VersionedImap;
'''

TEST_HARNESS = '''
int main(){
    int passed = 0;
    InodeEntry storage[10];
    VersionedImap vim;

/* Test 1: Allocate inode */
    vimap_init(&vim, storage, 10);
    uint32_t ver;
    int inum = vimap_allocate(&vim, &ver);
    if (inum == 0 && ver == 1) {
        printf("Test 1 (allocate): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (allocate): FAIL\\n");
    }

    /* Test 2: Update increments version */
    uint32_t new_ver = vimap_update(&vim, 0, 100);
    if (new_ver == 2) {
        printf("Test 2 (update version): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (update version): FAIL\\n");
    }

    /* Test 3: Get info */
    int32_t addr;
    uint32_t v = vimap_get_info(&vim, 0, &addr);
    if (addr == 100 && v == 2) {
        printf("Test 3 (get info): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (get info): FAIL\\n");
    }

    /* Test 4: Version check */
    if (vimap_is_version_current(&vim, 0, 2) == true &&
        vimap_is_version_current(&vim, 0, 1) == false) {
        printf("Test 4 (version check): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (version check): FAIL\\n");
    }

    /* Test 5: Free keeps version */
    vimap_free(&vim, 0);
    v = vimap_get_info(&vim, 0, &addr);
    if (addr == -1 && v == 2) {
        printf("Test 5 (free keeps version): PASS\\n");
        passed++;
    } else {
        printf("Test 5 (free keeps version): FAIL\\n");
    }

    /* Test 6: Liveness check */
    vimap_init(&vim, storage, 10);
    vimap_allocate(&vim, &ver);
    vimap_update(&vim, 0, 200);
    int live = vimap_check_liveness(&vim, 0, 2, 200);
    int dead_ver = vimap_check_liveness(&vim, 0, 1, 200);
    if (live == 0 && dead_ver == 1) {
        printf("Test 6 (liveness): PASS\\n");
        passed++;
    } else {
        printf("Test 6 (liveness): FAIL\\n");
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

    full_code = HEADER_CODE + '\n' + student_code + '\n' + TEST_HARNESS

    with tempfile.TemporaryDirectory() as tmpdir:
        src_file = os.path.join(tmpdir, 'solution.c')
        exe_file = os.path.join(tmpdir, 'solution')

        with open(src_file, 'w') as f:
            f.write(full_code)

        compile_result = subprocess.run(
            ['gcc', '-o', exe_file, src_file, '-lm'],
            capture_output=True, text=True, timeout=30
        )

        if compile_result.returncode != 0:
            result_score = 0.0
            passed = result_score >= 0.5
            return (passed, {"score": result_score}, result_score, None)

        try:
            run_result = subprocess.run(
                [exe_file], capture_output=True, text=True, timeout=30
            )
            output = run_result.stdout

            score_match = re.search(r'Score:\s*(\d+)/(\d+)', output)
            if score_match:
                passed = int(score_match.group(1))
                total = int(score_match.group(2))
                result_score = passed / total
                passed = result_score >= 0.5
                return (passed, {"score": result_score}, result_score, None)
            result_score = 0.0
            passed = result_score >= 0.5
            return (passed, {"score": result_score}, result_score, None)
        except subprocess.TimeoutExpired:
            result_score = 0.0
            passed = result_score >= 0.5
            return (passed, {"score": result_score}, result_score, None)
        except Exception as e:
            result_score = 0.0
            passed = result_score >= 0.5
            return (passed, {"score": result_score}, result_score, None)


if __name__ == "__main__":
    # Simple test
    test_response = Response_structure(code="test code")
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")
