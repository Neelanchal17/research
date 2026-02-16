#!/usr/bin/env python3
"""
Evaluation script for: Basic Implementation Question 9: Write Buffer with Threshold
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

#define MAX_PENDING_BLOCKS 64

typedef struct {
    int inode_num;
    int block_num;
    bool is_inode;
    bool valid;
} PendingWrite;

typedef struct {
    PendingWrite pending[MAX_PENDING_BLOCKS];
    size_t segment_size;
    size_t block_size;
    size_t max_blocks;
    size_t pending_count;
    double flush_threshold;
} WriteBuffer;

/* Function prototypes */
double wbuf_get_utilization(WriteBuffer *wb);
'''

TEST_HARNESS = '''
int main(){
    int passed = 0;
    WriteBuffer wb;

    /* Test 1: Initialize (4096 seg, 512 block = 8 blocks, 7 usable, 0.8 threshold) */
    wbuf_init(&wb, 4096, 512, 0.8);
    if (wbuf_get_pending(&wb) == 0 && !wbuf_needs_flush(&wb)) {
        printf("Test 1 (init): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (init): FAIL\\n");
    }

    /* Test 2: Add data writes */
    wbuf_add_data(&wb, 1, 0);
    wbuf_add_data(&wb, 1, 1);
    if (wbuf_get_pending(&wb) == 2) {
        printf("Test 2 (add data): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (add data): FAIL\\n");
    }

    /* Test 3: Add inode */
    wbuf_add_inode(&wb, 1);
    if (wbuf_get_pending(&wb) == 3) {
        printf("Test 3 (add inode): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (add inode): FAIL\\n");
    }

    /* Test 4: Check utilization */
    double util = wbuf_get_utilization(&wb);
    if (fabs(util - 3.0/7.0) < 0.05) {
        printf("Test 4 (utilization): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (utilization): FAIL (%.2f)\\n", util);
    }

    /* Test 5: Threshold triggering (2048 seg = 4 blocks, 3 usable, 0.8 = 2.4) */
    WriteBuffer wb2;
    wbuf_init(&wb2, 2048, 512, 0.8);
    wbuf_add_data(&wb2, 1, 0);
    wbuf_add_data(&wb2, 1, 1);
    bool before = wbuf_needs_flush(&wb2);
    wbuf_add_data(&wb2, 1, 2);
    bool after = wbuf_needs_flush(&wb2);
    if (!before && after) {
        printf("Test 5 (threshold): PASS\\n");
        passed++;
    } else {
        printf("Test 5 (threshold): FAIL\\n");
    }

    /* Test 6: Cancel writes */
    WriteBuffer wb3;
    wbuf_init(&wb3, 4096, 512, 0.8);
    wbuf_add_data(&wb3, 1, 0);
    wbuf_add_data(&wb3, 2, 0);
    wbuf_add_inode(&wb3, 1);
    int cancelled = wbuf_cancel_inode(&wb3, 1);
    if (cancelled == 2 && wbuf_get_pending(&wb3) == 1) {
        printf("Test 6 (cancel): PASS\\n");
        passed++;
    } else {
        printf("Test 6 (cancel): FAIL\\n");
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
