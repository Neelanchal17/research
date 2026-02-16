#!/usr/bin/env python3
"""
Evaluation script - transformed for test_eval_unified.py
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from output_structure import Response_structure

import re
import subprocess
import tempfile

TEST_HARNESS = """
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdbool.h>
#include <stdint.h>


/* Kernel-style types */
typedef uint8_t u8;
typedef uint16_t u16;
typedef uint32_t u32;
typedef uint64_t u64;
typedef int8_t s8;
typedef int16_t s16;
typedef int32_t s32;
typedef int64_t s64;
#define BLOCK_SIZE 4096
#define MAX_BLOCKS 256

typedef struct {
    uint8_t *data;
    size_t size;
    size_t capacity;
    int block_count;
    uint32_t blocks[MAX_BLOCKS];
} file_data_t;

__STUDENT_CODE__

int main() {
    int passed = 0;
    file_data_t fd;

    /* Test 1: Initialize empty file */
    file_data_init(&fd);
    if (file_get_size(&fd) == 0 && file_get_block_count(&fd) == 0) {
        printf("Test 1 (init): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (init): FAIL\\n");
    }

    /* Test 2: Extend file */
    int ret = file_truncate(&fd, 5000);
    if (ret == 0 && file_get_size(&fd) == 5000 && file_get_block_count(&fd) == 2) {
        printf("Test 2 (extend): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (extend): FAIL (size=%zu, blocks=%d)\\n",
               file_get_size(&fd), file_get_block_count(&fd));
    }

    /* Test 3: Extended area is zero-filled */
    bool zeros = true;
    for (size_t i = 0; i < 5000 && zeros; i++) {
        if (fd.data[i] != 0) zeros = false;
    }
    if (zeros) {
        printf("Test 3 (zero-filled): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (zero-filled): FAIL\\n");
    }

    /* Test 4: Shrink file */
    ret = file_truncate(&fd, 1000);
    if (ret == 0 && file_get_size(&fd) == 1000 && file_get_block_count(&fd) == 1) {
        printf("Test 4 (shrink): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (shrink): FAIL\\n");
    }

    /* Test 5: Truncate to zero */
    ret = file_truncate(&fd, 0);
    if (ret == 0 && file_get_size(&fd) == 0 && file_get_block_count(&fd) == 0) {
        printf("Test 5 (truncate to zero): PASS\\n");
        passed++;
    } else {
        printf("Test 5 (truncate to zero): FAIL\\n");
    }

    /* Test 6: Blocks needed calculation */
    if (blocks_needed(0) == 0 && blocks_needed(1) == 1 &&
        blocks_needed(4096) == 1 && blocks_needed(4097) == 2) {
        printf("Test 6 (blocks_needed): PASS\\n");
        passed++;
    } else {
        printf("Test 6 (blocks_needed): FAIL\\n");
    }

    /* Test 7: Large file truncation */
    file_truncate(&fd, BLOCK_SIZE * 10 + 500);
    if (file_get_block_count(&fd) == 11) {
        printf("Test 7 (large file): PASS\\n");
        passed++;
    } else {
        printf("Test 7 (large file): FAIL (blocks=%d)\\n", file_get_block_count(&fd));
    }

    file_data_free(&fd);
    printf("Score: %d/7\\n", passed);
    return passed == 7 ? 0 : 1;
}
"""

def extract_c_code(response: str) -> str:
    """Extract C code from response."""
    # Try to find code in ```c blocks
    pattern = r'```c\s*(.*?)```'
    matches = re.findall(pattern, response, re.DOTALL)
    if matches:
        return '\n'.join(matches)
    # Try generic code blocks
    pattern = r'```\s*(.*?)```'
    matches = re.findall(pattern, response, re.DOTALL)
    if matches:
        return '\n'.join(matches)
    # Return raw response as fallback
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
    """Evaluate the response and return a tuple (passed, details, score, None)."""
    response_str = response.code

    student_code = extract_c_code(response_str)

    if not student_code.strip():
        details = {"score": 0.0, "compiled": False, "error": "No code found in response_str"}

        score = details["score"]

        passed = score >= 0.5

        return (passed, details, score, None)
    # Replace placeholder with student code
    full_code = TEST_HARNESS.replace("__STUDENT_CODE__", student_code)

    with tempfile.TemporaryDirectory() as tmpdir:
        src_file = os.path.join(tmpdir, 'solution.c')
        exe_file = os.path.join(tmpdir, 'solution')

        with open(src_file, 'w') as f:
            f.write(full_code)

        # Compile
        try:
            compile_result = subprocess.run(
                ['gcc', '-o', exe_file, src_file, '-lm', '-w'],
                capture_output=True, text=True, timeout=30
            )
        except subprocess.TimeoutExpired:
            details = {"score": 0.0, "compiled": False, "error": "Compilation timed out"}

            score = details["score"]

            passed = score >= 0.5

            return (passed, details, score, None)
        if compile_result.returncode != 0:
            details = {
                "score": 0.0,
                "compiled": False,
                "error": compile_result.stderr[:500]
            }

            score = details["score"]

            passed = score >= 0.5

            return (passed, details, score, None)
        # Run
        try:
            run_result = subprocess.run(
                [exe_file],
                capture_output=True,
                text=True,
                timeout=30
            )
            output = run_result.stdout

            # Parse score
            score_match = re.search(r'Score:\s*(\d+)/(\d+)', output)
            if score_match:

                passed_count = int(score_match.group(1))

                total = int(score_match.group(2))

                score = passed_count / total if total > 0 else 0.0

                test_results = parse_test_results(output)

                details = {

                    "score": score,

                    "compiled": True,

                    "tests_passed": passed_count,

                    "tests_total": total,

                    "passed_tests": test_results["passed_tests"],

                    "failed_tests": test_results["failed_tests"],

                    "output": output

                }

                score = details["score"]

                passed = score >= 0.5

                return (passed, details, score, None)
            else:
                details = {
                    "score": 0.0,
                    "compiled": True,
                    "error": "Could not parse score from output",
                    "output": output
                }

                score = details["score"]

                passed = score >= 0.5

                return (passed, details, score, None)
        except subprocess.TimeoutExpired:
            details = {"score": 0.0, "compiled": True, "error": "Execution timed out"}

            score = details["score"]

            passed = score >= 0.5

            return (passed, details, score, None)
        except Exception as e:
            details = {"score": 0.0, "compiled": True, "error": str(e)}

            score = details["score"]

            passed = score >= 0.5

            return (passed, details, score, None)


if __name__ == "__main__":
    test_response = Response_structure(code="test")
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")
