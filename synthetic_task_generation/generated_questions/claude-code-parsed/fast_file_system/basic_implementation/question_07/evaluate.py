#!/usr/bin/env python3
"""
Evaluation script for basic implementation question.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from output_structure import Response_structure

import subprocess
import tempfile
import re

TEST_HARNESS = """
#include <stdio.h>
#include <stdint.h>
#include <stdbool.h>
#include <string.h>


/* Kernel-style types */
typedef uint8_t u8;
typedef uint16_t u16;
typedef uint32_t u32;
typedef uint64_t u64;
typedef int8_t s8;
typedef int16_t s16;
typedef int32_t s32;
typedef int64_t s64;
#define NUM_CG 8
#define BLOCKS_PER_CG 256
#define DIR_BLOCK_RESERVE 8

struct dir_allocator {
    int dir_reserve[NUM_CG];
    int data_free[NUM_CG];
    int dir_count[NUM_CG];
};

__STUDENT_CODE__

int main() {
    struct dir_allocator da;
    int passed = 0;

    dir_alloc_init(&da);

    /* Test 1: Initial reserves set */
    int total_reserve = 0;
    for (int i = 0; i < NUM_CG; i++) {
        total_reserve += da.dir_reserve[i];
    }
    if (total_reserve == DIR_BLOCK_RESERVE * NUM_CG) {
        printf("Test 1 (init): PASS\\n"); passed++;
    } else { printf("Test 1 (init): FAIL\\n"); }

    /* Test 2: New directory uses least-loaded CG */
    /* Initialize ALL CGs to ensure algorithm considers only these values */
    for (int i = 0; i < NUM_CG; i++) {
        da.dir_count[i] = 100;  /* Set high baseline */
    }
    da.dir_count[0] = 10;
    da.dir_count[1] = 2;
    da.dir_count[2] = 5;
    int cg = dir_alloc_first_block(&da);
    if (cg == 1) {
        printf("Test 2 (new dir): PASS\\n"); passed++;
    } else { printf("Test 2 (new dir): FAIL (got %d)\\n", cg); }

    /* Test 3: Extend stays in same CG if possible */
    dir_alloc_init(&da);
    int first_cg = dir_alloc_first_block(&da);
    int ext_cg = dir_alloc_extend(&da, first_cg);
    if (ext_cg == first_cg) {
        printf("Test 3 (extend same): PASS\\n"); passed++;
    } else { printf("Test 3 (extend same): FAIL\\n"); }

    /* Test 4: Uses reserve pool for directories */
    dir_alloc_init(&da);
    int before = da.dir_reserve[0];
    da.dir_count[0] = 0;  /* Make CG 0 preferred */
    for (int i = 1; i < NUM_CG; i++) da.dir_count[i] = 100;
    dir_alloc_first_block(&da);
    if (da.dir_reserve[0] < before) {
        printf("Test 4 (use reserve): PASS\\n"); passed++;
    } else { printf("Test 4 (use reserve): FAIL\\n"); }

    printf("Score: %d/4\\n", passed);
    return passed == 4 ? 0 : 1;
}
"""

def extract_c_code(response: str) -> str:
    """Extract C code from response."""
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
    """
    Evaluate the LLM response by compiling and running the code.

    Args:
        response: The structured response from the LLM

    Returns:
        tuple: (passed, detailed_result, score, None)
    """
    student_code = extract_c_code(response.code)

    if not student_code.strip():
        return (False, {"score": 0.0, "compiled": False, "error": "No code found"}, 0.0, None)

    full_code = TEST_HARNESS.replace("__STUDENT_CODE__", student_code)

    with tempfile.TemporaryDirectory() as tmpdir:
        src_file = os.path.join(tmpdir, 'solution.c')
        exe_file = os.path.join(tmpdir, 'solution')

        with open(src_file, 'w') as f:
            f.write(full_code)

        try:
            compile_result = subprocess.run(
                ['gcc', '-o', exe_file, src_file, '-lm', '-w'],
                capture_output=True, text=True, timeout=30
            )
        except subprocess.TimeoutExpired:
            return (False, {"score": 0.0, "compiled": False, "error": "Compilation timed out"}, 0.0, None)

        if compile_result.returncode != 0:
            return (False, {"score": 0.0, "compiled": False, "error": compile_result.stderr[:500]}, 0.0, None)

        try:
            run_result = subprocess.run([exe_file], capture_output=True, text=True, timeout=30)
            output = run_result.stdout

            score_match = re.search(r'Score:\s*(\d+)/(\d+)', output)
            if score_match:
                passed_tests = int(score_match.group(1))
                total_tests = int(score_match.group(2))
                score = passed_tests / total_tests if total_tests > 0 else 0.0
                result = {"score": score, "compiled": True, "passed": passed_tests, "total": total_tests, "output": output}
                return (score >= 0.5, result, score, None)

            return (False, {"score": 0.0, "compiled": True, "error": "Could not parse score", "output": output}, 0.0, None)
        except subprocess.TimeoutExpired:
            return (False, {"score": 0.0, "compiled": True, "error": "Execution timed out"}, 0.0, None)
        except Exception as e:
            return (False, {"score": 0.0, "compiled": True, "error": str(e)}, 0.0, None)


if __name__ == "__main__":
    test_response = Response_structure(code="// test code")
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")
