#!/usr/bin/env python3
"""
Evaluation script for: New Feature Development Question 12: Segment Defragmentation
Compiles and runs the student's C code with the test harness.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from output_structure import Response_structure
import re
import subprocess
import time
import tempfile


HEADER_CODE = '''
#include <stdio.h>
#include <stdint.h>
#include <stdbool.h>

#define MAX_BLOCKS 32
#define MAX_FILES 8

typedef struct {
    int32_t blocks[MAX_BLOCKS];
    int block_count;
} FileLayout;

typedef struct {
    FileLayout files[MAX_FILES];
    int num_files;
    int32_t next_block;
} DefragContext;
'''

TEST_HARNESS = '''
int main(){
    int passed = 0;
    DefragContext dc;

/* Test 1: Contiguous file has 0 fragmentation */
    defrag_init(&dc);
    int32_t blocks1[] = {0, 1, 2, 3, 4};
    defrag_add_file(&dc, 0, blocks1, 5);
    if (defrag_get_fragmentation(&dc, 0) == 0) {
        printf("Test 1 (contiguous): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (contiguous): FAIL\\n");
    }

    /* Test 2: Fragmented file has high score */
    int32_t blocks2[] = {10, 20, 30, 40};  /* Non-contiguous */
    defrag_add_file(&dc, 1, blocks2, 4);
    if (defrag_get_fragmentation(&dc, 1) > 50) {
        printf("Test 2 (fragmented): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (fragmented): FAIL\\n");
    }

    /* Test 3: Is contiguous check */
    if (defrag_is_contiguous(&dc, 0) && !defrag_is_contiguous(&dc, 1)) {
        printf("Test 3 (is contiguous): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (is contiguous): FAIL\\n");
    }

    /* Test 4: Defragment makes file contiguous */
    defrag_file(&dc, 1);
    if (defrag_is_contiguous(&dc, 1)) {
        printf("Test 4 (defrag): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (defrag): FAIL\\n");
    }

    /* Test 5: Average fragmentation */
    defrag_init(&dc);
    int32_t c1[] = {0, 1, 2};
    int32_t f1[] = {10, 20, 30};
    defrag_add_file(&dc, 0, c1, 3);
    defrag_add_file(&dc, 1, f1, 3);
    int avg = defrag_get_avg_fragmentation(&dc);
    if (avg > 0 && avg < 100) {
        printf("Test 5 (avg frag): PASS\\n");
        passed++;
    } else {
        printf("Test 5 (avg frag): FAIL\\n");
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
