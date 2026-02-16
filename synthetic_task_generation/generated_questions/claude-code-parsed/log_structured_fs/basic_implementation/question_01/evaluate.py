#!/usr/bin/env python3
"""
Evaluation script for: Basic Implementation Question 1: Inode Map Lookup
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

#define INODE_UNMAPPED -1

typedef struct {
    int32_t *entries;
    size_t max_inodes;
    size_t allocated_count;
} InodeMap;
'''

TEST_HARNESS = '''
int main(){
    int passed = 0;
    int32_t storage1[10];
    int32_t storage2[5];
    int32_t storage3[3];
    InodeMap imap, imap2, imap3;

    /* Test 1: Basic initialization and lookup */
    imap_init(&imap, storage1, 10);
    if (imap_lookup(&imap, 0) == -1 && imap_lookup(&imap, 5) == -1 &&
        imap_get_allocated_count(&imap) == 0) {
        printf("Test 1 (initialization): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (initialization): FAIL\\n");
    }

    /* Test 2: Update and lookup */
    if (imap_update(&imap, 0, 100) == true &&
        imap_lookup(&imap, 0) == 100 &&
        imap_update(&imap, 5, 500) == true &&
        imap_lookup(&imap, 5) == 500 &&
        imap_get_allocated_count(&imap) == 2) {
        printf("Test 2 (update/lookup): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (update/lookup): FAIL\\n");
    }

    /* Test 3: Out of range operations */
    if (imap_lookup(&imap, 15) == -1 &&
        imap_update(&imap, 15, 1500) == false &&
        imap_lookup(&imap, -1) == -1) {
        printf("Test 3 (out of range): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (out of range): FAIL\\n");
    }

    /* Test 4: Allocate inodes */
    imap_init(&imap2, storage2, 5);
    if (imap_allocate(&imap2) == 0 &&
        imap_allocate(&imap2) == 1 &&
        imap_allocate(&imap2) == 2 &&
        imap_get_allocated_count(&imap2) == 3) {
        printf("Test 4 (allocate): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (allocate): FAIL\\n");
    }

    /* Test 5: Free and reallocate */
    if (imap_free(&imap2, 1) == true &&
        imap_lookup(&imap2, 1) == -1 &&
        imap_allocate(&imap2) == 1) {
        printf("Test 5 (free/reallocate): PASS\\n");
        passed++;
    } else {
        printf("Test 5 (free/reallocate): FAIL\\n");
    }

    /* Test 6: Fill up imap */
    imap_init(&imap3, storage3, 3);
    imap_allocate(&imap3);
    imap_allocate(&imap3);
    imap_allocate(&imap3);
    if (imap_allocate(&imap3) == -1) {
        printf("Test 6 (full imap): PASS\\n");
        passed++;
    } else {
        printf("Test 6 (full imap): FAIL\\n");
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
