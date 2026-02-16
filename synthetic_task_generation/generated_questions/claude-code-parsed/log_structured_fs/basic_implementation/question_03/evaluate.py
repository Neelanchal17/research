#!/usr/bin/env python3
"""
Evaluation script for: Basic Implementation Question 3: Block Liveness Check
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
#include <math.h>

#define MAX_BLOCK_POINTERS 16

typedef struct {
    int32_t block_pointers[MAX_BLOCK_POINTERS];
    int num_blocks;
} InodeData;

typedef struct {
    int32_t *imap;
    InodeData *inodes;
    size_t imap_size;
    size_t inodes_size;
    size_t blocks_per_segment;
} LivenessChecker;
'''

TEST_HARNESS = '''
int main(){
    int passed = 0;

/* Setup: imap and inodes */
    int32_t imap[10] = {-1, 5, 12, -1, -1, -1, -1, -1, -1, -1};
    imap[1] = 5;   /* Inode 1 at addr 5 */
    imap[2] = 12;  /* Inode 2 at addr 12 */

    InodeData inodes[20];
    memset(inodes, -1, sizeof(inodes));
    inodes[5].num_blocks = 3;
    inodes[5].block_pointers[0] = 0;
    inodes[5].block_pointers[1] = 1;
    inodes[5].block_pointers[2] = 2;
    inodes[12].num_blocks = 2;
    inodes[12].block_pointers[0] = 8;
    inodes[12].block_pointers[1] = 9;

    LivenessChecker lc;
    liveness_init(&lc, imap, 10, inodes, 20, 8);

    /* Test 1: Live data block */
    if (liveness_is_live(&lc, 0, 0, 1, 0) == true) {
        printf("Test 1 (live data block): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (live data block): FAIL\\n");
    }

    /* Test 2: Dead data block (old version) */
    if (liveness_is_live(&lc, 0, 3, 1, 0) == false) {
        printf("Test 2 (dead data block): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (dead data block): FAIL\\n");
    }

    /* Test 3: Live inode block */
    if (liveness_is_live(&lc, 0, 5, 1, -1) == true) {
        printf("Test 3 (live inode): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (live inode): FAIL\\n");
    }

    /* Test 4: Dead inode block */
    if (liveness_is_live(&lc, 0, 6, 1, -1) == false) {
        printf("Test 4 (dead inode): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (dead inode): FAIL\\n");
    }

    /* Test 5: Count live blocks */
    int sum_inodes[] = {1, 1, 1, 1, 99, 1, 1};
    int sum_offsets[] = {0, 1, 2, 0, 0, -1, -1};
    int live_count = liveness_count_live(&lc, 0, sum_inodes, sum_offsets, 7);
    if (live_count == 4) {  /* blocks 0,1,2 live data + block 5 live inode */
        printf("Test 5 (count live): PASS\\n");
        passed++;
    } else {
        printf("Test 5 (count live): FAIL (got %d)\\n", live_count);
    }

    /* Test 6: Utilization calculation */
    double util = liveness_utilization(&lc, 0, sum_inodes, sum_offsets, 7);
    if (fabs(util - (4.0/7.0)) < 0.01) {
        printf("Test 6 (utilization): PASS\\n");
        passed++;
    } else {
        printf("Test 6 (utilization): FAIL (got %.2f)\\n", util);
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
