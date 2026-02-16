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
#define BLOCKS_PER_CG 256
#define INODES_PER_CG 64
#define NUM_CYLINDER_GROUPS 8

struct cylinder_group {
    uint32_t cg_num;
    uint32_t cg_start_block;
    uint8_t block_bitmap[BLOCKS_PER_CG / 8];
    uint8_t inode_bitmap[INODES_PER_CG / 8];
    int free_blocks;
    int free_inodes;
    int num_directories;
};

struct ffs_superblock {
    struct cylinder_group cg[NUM_CYLINDER_GROUPS];
    int total_cgs;
    int total_free_blocks;
    int total_free_inodes;
};

__STUDENT_CODE__

int main() {
    struct ffs_superblock sb;
    int passed = 0;

    ffs_init(&sb);

    /* Test 1: Initial state */
    if (sb.total_cgs == NUM_CYLINDER_GROUPS &&
        sb.total_free_blocks == BLOCKS_PER_CG * NUM_CYLINDER_GROUPS) {
        printf("Test 1 (init): PASS\\n"); passed++;
    } else { printf("Test 1 (init): FAIL\\n"); }

    /* Test 2: CG start blocks are sequential */
    if (sb.cg[0].cg_start_block == 0 &&
        sb.cg[1].cg_start_block == BLOCKS_PER_CG) {
        printf("Test 2 (layout): PASS\\n"); passed++;
    } else { printf("Test 2 (layout): FAIL\\n"); }

    /* Test 3: Allocate block from CG */
    int blk = cg_alloc_block(&sb.cg[0]);
    if (blk >= 0 && sb.cg[0].free_blocks == BLOCKS_PER_CG - 1) {
        printf("Test 3 (alloc block): PASS\\n"); passed++;
    } else { printf("Test 3 (alloc block): FAIL\\n"); }

    /* Test 4: Allocate inode from CG */
    int ino = cg_alloc_inode(&sb.cg[0]);
    if (ino >= 0 && sb.cg[0].free_inodes == INODES_PER_CG - 1) {
        printf("Test 4 (alloc inode): PASS\\n"); passed++;
    } else { printf("Test 4 (alloc inode): FAIL\\n"); }

    /* Test 5: Free and reallocate */
    cg_free_block(&sb.cg[0], blk);
    int blk2 = cg_alloc_block(&sb.cg[0]);
    if (blk2 == blk) {
        printf("Test 5 (free/realloc): PASS\\n"); passed++;
    } else { printf("Test 5 (free/realloc): FAIL\\n"); }

    printf("Score: %d/5\\n", passed);
    return passed == 5 ? 0 : 1;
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
