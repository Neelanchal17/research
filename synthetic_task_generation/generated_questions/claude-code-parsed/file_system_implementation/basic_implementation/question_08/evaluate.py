#!/usr/bin/env python3
"""
Evaluation script for implementation question.
Compiles C code with gcc, runs tests, and parses Score: X/Y output.
"""

import sys
import os
import subprocess
import tempfile
import re

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from output_structure import Response_structure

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
#define DIRECT_BLOCKS 12
#define PTRS_PER_BLOCK 128
#define BLOCK_SIZE 512

struct inode {
    uint32_t size;
    uint32_t direct[DIRECT_BLOCKS];
    uint32_t indirect;
    uint32_t double_indirect;
};

struct block_map {
    uint32_t indirect_block[PTRS_PER_BLOCK];
    uint32_t double_indirect_block[PTRS_PER_BLOCK];
    uint32_t second_level[PTRS_PER_BLOCK][PTRS_PER_BLOCK];
};

__STUDENT_CODE__

int main() {
    struct inode inode;
    struct block_map map;
    int passed = 0;

    memset(&map, 0, sizeof(map));
    inode_init(&inode);

    /* Test direct blocks */
    set_block_ptr(&inode, &map, 0, 100);
    set_block_ptr(&inode, &map, 5, 105);
    if (get_block_ptr(&inode, &map, 0) == 100 &&
        get_block_ptr(&inode, &map, 5) == 105) {
        printf("Test 1 (direct): PASS\\n"); passed++;
    } else { printf("Test 1 (direct): FAIL\\n"); }

    /* Test indirect block */
    inode.indirect = 1;  /* Mark as allocated */
    set_block_ptr(&inode, &map, 12, 200);  /* First indirect */
    set_block_ptr(&inode, &map, 50, 250);  /* Middle indirect */
    if (get_block_ptr(&inode, &map, 12) == 200 &&
        get_block_ptr(&inode, &map, 50) == 250) {
        printf("Test 2 (indirect): PASS\\n"); passed++;
    } else { printf("Test 2 (indirect): FAIL\\n"); }

    /* Test double indirect */
    inode.double_indirect = 1;
    set_block_ptr(&inode, &map, DIRECT_BLOCKS + PTRS_PER_BLOCK, 300);
    if (get_block_ptr(&inode, &map, DIRECT_BLOCKS + PTRS_PER_BLOCK) == 300) {
        printf("Test 3 (double indirect): PASS\\n"); passed++;
    } else { printf("Test 3 (double indirect): FAIL\\n"); }

    /* Test max blocks calculation */
    int max_blocks = max_file_blocks();
    int expected = DIRECT_BLOCKS + PTRS_PER_BLOCK + PTRS_PER_BLOCK * PTRS_PER_BLOCK;
    if (max_blocks == expected) {
        printf("Test 4 (max blocks %d): PASS\\n", max_blocks); passed++;
    } else { printf("Test 4 (max blocks %d != %d): FAIL\\n", max_blocks, expected); }

    printf("Score: %d/4\\n", passed);
    return passed == 4 ? 0 : 1;
}
"""


def evaluate_llm_response(response: Response_structure) -> tuple:
    """Evaluate the C implementation."""
    student_code = response.code

    if not student_code.strip():
        score = 0.0
        passed = False
        return (passed, {"score": score, "compiled": False, "error": "No code found in response"}, score, None)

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
            score = 0.0
            passed = False
            return (passed, {"score": score, "compiled": False, "error": "Compilation timed out"}, score, None)

        if compile_result.returncode != 0:
            score = 0.0
            passed = False
            return (passed, {"score": score, "compiled": False, "error": compile_result.stderr[:500]}, score, None)

        try:
            run_result = subprocess.run(
                [exe_file],
                capture_output=True,
                text=True,
                timeout=30
            )
            output = run_result.stdout

            score_match = re.search(r'Score:\s*(\d+)/(\d+)', output)
            if score_match:
                tests_passed = int(score_match.group(1))
                total = int(score_match.group(2))
                score = tests_passed / total if total > 0 else 0.0
                passed = score >= 0.5
                detailed_result = {
                    "score": score,
                    "compiled": True,
                    "passed": tests_passed,
                    "total": total,
                    "output": output
                }
                return (passed, detailed_result, score, None)
            else:
                score = 0.0
                passed = False
                return (passed, {"score": score, "compiled": True, "error": "Could not parse score from output", "output": output}, score, None)
        except subprocess.TimeoutExpired:
            score = 0.0
            passed = False
            return (passed, {"score": score, "compiled": True, "error": "Execution timed out"}, score, None)
        except Exception as e:
            score = 0.0
            passed = False
            return (passed, {"score": score, "compiled": True, "error": str(e)}, score, None)


if __name__ == "__main__":
    test_response = Response_structure(code="// Sample implementation placeholder")
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")
