#!/usr/bin/env python3
"""
Evaluation script for: Basic Implementation Question 12: LFS Directory Entry Management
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
#include <string.h>

#define MAX_NAME_LEN 255
#define MAX_ENTRIES 32

typedef struct {
    char name[MAX_NAME_LEN + 1];
    int32_t inode_num;
    bool valid;
} DirEntry;

typedef struct {
    DirEntry entries[MAX_ENTRIES];
    int32_t dir_inode;
    size_t count;
} LFSDirectory;
'''

TEST_HARNESS = '''
int main(){
    int passed = 0;
    LFSDirectory dir;

/* Test 1: Add and lookup */
    dir_init(&dir, 2);
    if (dir_add(&dir, "file1.txt", 10) && dir_add(&dir, "file2.txt", 11) &&
        dir_lookup(&dir, "file1.txt") == 10) {
        printf("Test 1 (add/lookup): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (add/lookup): FAIL\\n");
    }

    /* Test 2: Lookup non-existent */
    if (dir_lookup(&dir, "notexist") == -1) {
        printf("Test 2 (not found): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (not found): FAIL\\n");
    }

    /* Test 3: Duplicate add fails */
    if (dir_add(&dir, "file1.txt", 20) == false) {
        printf("Test 3 (duplicate): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (duplicate): FAIL\\n");
    }

    /* Test 4: Remove entry */
    int32_t removed = dir_remove(&dir, "file1.txt");
    if (removed == 10 && dir_lookup(&dir, "file1.txt") == -1) {
        printf("Test 4 (remove): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (remove): FAIL\\n");
    }

    /* Test 5: Rename entry */
    if (dir_rename(&dir, "file2.txt", "renamed.txt") &&
        dir_lookup(&dir, "file2.txt") == -1 &&
        dir_lookup(&dir, "renamed.txt") == 11) {
        printf("Test 5 (rename): PASS\\n");
        passed++;
    } else {
        printf("Test 5 (rename): FAIL\\n");
    }

    /* Test 6: Count and empty check */
    if (dir_count(&dir) == 1 && !dir_is_empty(&dir)) {
        dir_remove(&dir, "renamed.txt");
        if (dir_is_empty(&dir)) {
            printf("Test 6 (count/empty): PASS\\n");
            passed++;
        } else {
            printf("Test 6 (count/empty): FAIL\\n");
        }
    } else {
        printf("Test 6 (count/empty): FAIL\\n");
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
