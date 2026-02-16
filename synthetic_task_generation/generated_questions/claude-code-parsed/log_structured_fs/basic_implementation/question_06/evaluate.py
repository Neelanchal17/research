#!/usr/bin/env python3
"""
Evaluation script for: Basic Implementation Question 6: Segment Summary Block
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

#define BLOCK_TYPE_DATA  0
#define BLOCK_TYPE_INODE 1
#define BLOCK_TYPE_IMAP  2

typedef struct {
    int32_t inode_num;
    int32_t block_offset;
    uint8_t block_type;
} SummaryEntry;

typedef struct {
    SummaryEntry *entries;
    size_t capacity;
    size_t count;
    int segment_num;
} SegmentSummary;
'''

TEST_HARNESS = '''
int main(){
    int passed = 0;
    SummaryEntry storage[8];
    SegmentSummary ss;

/* Test 1: Initialize and add entries */
    summary_init(&ss, storage, 8, 0);
    if (summary_add(&ss, 1, 0, BLOCK_TYPE_DATA) &&
        summary_add(&ss, 1, 1, BLOCK_TYPE_DATA) &&
        summary_add(&ss, 1, -1, BLOCK_TYPE_INODE)) {
        printf("Test 1 (init/add): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (init/add): FAIL\\n");
    }

    /* Test 2: Get entry */
    SummaryEntry *e = summary_get(&ss, 0);
    if (e != NULL && e->inode_num == 1 && e->block_offset == 0 &&
        e->block_type == BLOCK_TYPE_DATA) {
        printf("Test 2 (get entry): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (get entry): FAIL\\n");
    }

    /* Test 3: Get non-existent */
    if (summary_get(&ss, 10) == NULL) {
        printf("Test 3 (not found): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (not found): FAIL\\n");
    }

    /* Test 4: Count entries */
    if (summary_count(&ss) == 3) {
        printf("Test 4 (count): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (count): FAIL\\n");
    }

    /* Test 5: Get blocks for inode */
    int blocks[10];
    int num = summary_get_inode_blocks(&ss, 1, blocks, 10);
    if (num == 3) {
        printf("Test 5 (inode blocks): PASS\\n");
        passed++;
    } else {
        printf("Test 5 (inode blocks): FAIL (got %d)\\n", num);
    }

    /* Test 6: Multiple inodes */
    summary_add(&ss, 2, 0, BLOCK_TYPE_DATA);
    summary_add(&ss, 2, 1, BLOCK_TYPE_DATA);
    int blocks2[10];
    if (summary_get_inode_blocks(&ss, 2, blocks2, 10) == 2 &&
        summary_get_inode_blocks(&ss, 99, blocks2, 10) == 0) {
        printf("Test 6 (multi inode): PASS\\n");
        passed++;
    } else {
        printf("Test 6 (multi inode): FAIL\\n");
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
