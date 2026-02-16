#!/usr/bin/env python3
"""
Evaluation script for: Basic Implementation Question 2: Segment Buffer Management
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

#define BLOCK_TYPE_DATA  0
#define BLOCK_TYPE_INODE 1

typedef struct {
    uint8_t *data;
    int *summary_inode;
    int *summary_offset;
    size_t segment_size;
    size_t block_size;
    size_t blocks_per_segment;
    size_t max_data_blocks;
    size_t used_blocks;
} SegmentBuffer;
'''

TEST_HARNESS = '''
int main(){
    int passed = 0;
    uint8_t data_storage[4096];
    int sum_inode[8], sum_offset[8];
    SegmentBuffer buf;

    /* Test 1: Basic initialization */
    segbuf_init(&buf, data_storage, sum_inode, sum_offset, 4096, 512);
    if (segbuf_get_used(&buf) == 0 && !segbuf_is_full(&buf)) {
        printf("Test 1 (init): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (init): FAIL\\n");
    }

    /* Test 2: Add data blocks */
    uint8_t test_data[] = "test_block_1";
    int off1 = segbuf_add_data(&buf, 1, 0, test_data, sizeof(test_data));
    int off2 = segbuf_add_data(&buf, 1, 1, test_data, sizeof(test_data));
    if (off1 == 0 && off2 == 1 && segbuf_get_used(&buf) == 2) {
        printf("Test 2 (add data): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (add data): FAIL\\n");
    }

    /* Test 3: Add inode */
    int off3 = segbuf_add_inode(&buf, 1, test_data, sizeof(test_data));
    if (off3 == 2 && segbuf_get_used(&buf) == 3) {
        printf("Test 3 (add inode): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (add inode): FAIL\\n");
    }

    /* Test 4: Fill to capacity (7 usable blocks with 8 total) */
    uint8_t data2[2048];
    int sum2_inode[4], sum2_offset[4];
    SegmentBuffer buf2;
    segbuf_init(&buf2, data2, sum2_inode, sum2_offset, 2048, 512);
    segbuf_add_data(&buf2, 1, 0, test_data, sizeof(test_data));
    segbuf_add_data(&buf2, 1, 1, test_data, sizeof(test_data));
    if (!segbuf_is_full(&buf2)) {
        segbuf_add_data(&buf2, 1, 2, test_data, sizeof(test_data));
    }
    if (segbuf_is_full(&buf2) && segbuf_add_data(&buf2, 1, 3, test_data, sizeof(test_data)) == -1) {
        printf("Test 4 (full check): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (full check): FAIL\\n");
    }

    /* Test 5: Flush clears buffer */
    size_t flushed = segbuf_flush(&buf2);
    if (flushed == 3 && segbuf_get_used(&buf2) == 0 && !segbuf_is_full(&buf2)) {
        printf("Test 5 (flush): PASS\\n");
        passed++;
    } else {
        printf("Test 5 (flush): FAIL\\n");
    }

    printf("Score: %d/5\\n", passed);
    return passed == 5 ? 0 : 1;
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
