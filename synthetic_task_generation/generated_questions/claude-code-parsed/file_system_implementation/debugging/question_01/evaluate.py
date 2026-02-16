#!/usr/bin/env python3
"""
Evaluation script for line identification debugging question.
Checks line identification and compiles/runs code fix.
"""

import sys
import os
import subprocess
import tempfile
import re

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from output_structure import Response_structure

EXPECTED_LINES = "Lines 24 and 29 (inode_to_block and inode_offset do not account for 1-based inode numbering)"

MCQ_ANSWER = "B"

TEST_HARNESS = """
#include <stdio.h>
#include <stdint.h>
#include <stdlib.h>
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
#define INODES_PER_BLOCK 16
#define INODE_START_BLOCK 3
#define BLOCK_SIZE 4096

struct inode {
    uint32_t mode;
    uint32_t uid;
    uint32_t size;
    uint32_t blocks[12];
};

static char disk_data[1024 * BLOCK_SIZE];

char* read_block(int block_num) {
    return &disk_data[block_num * BLOCK_SIZE];
}

void init_disk(void) {
    for (int i = 1; i <= 64; i++) {
        int expected_block = INODE_START_BLOCK + ((i - 1) / INODES_PER_BLOCK);
        int expected_offset = (i - 1) % INODES_PER_BLOCK;
        struct inode* inode_ptr = (struct inode*)(disk_data +
            expected_block * BLOCK_SIZE + expected_offset * sizeof(struct inode));
        inode_ptr->mode = i;
        inode_ptr->uid = i * 100;
        inode_ptr->size = i * 1000;
    }
}

__STUDENT_CODE__

int main() {
    init_disk();
    int passed = 0;

    struct inode* inode = read_inode(1);
    if (inode->mode == 1) { printf("Test 1 (inode 1): PASS\\n"); passed++; }
    else { printf("Test 1 (inode 1): FAIL\\n"); }

    inode = read_inode(16);
    if (inode->mode == 16) { printf("Test 2 (inode 16): PASS\\n"); passed++; }
    else { printf("Test 2 (inode 16): FAIL\\n"); }

    inode = read_inode(17);
    if (inode->mode == 17) { printf("Test 3 (inode 17): PASS\\n"); passed++; }
    else { printf("Test 3 (inode 17): FAIL\\n"); }

    inode = read_inode(32);
    if (inode->mode == 32) { printf("Test 4 (inode 32): PASS\\n"); passed++; }
    else { printf("Test 4 (inode 32): FAIL\\n"); }

    if (inode_to_block(1) == 3) { printf("Test 5 (block calc): PASS\\n"); passed++; }
    else { printf("Test 5 (block calc): FAIL\\n"); }

    if (inode_offset(1) == 0) { printf("Test 6 (offset calc): PASS\\n"); passed++; }
    else { printf("Test 6 (offset calc): FAIL\\n"); }

    printf("Score: %d/6\\n", passed);
    return passed == 6 ? 0 : 1;
}
"""


def check_mcq_answer(response: str) -> float:
    """Check if MCQ answer is correct."""
    response_upper = response.strip().upper()
    if response_upper.startswith('B') or response_upper == 'B':
        return 0.3
    return 0.0



def evaluate_llm_response(response: Response_structure) -> tuple:
    """Evaluate the debugging response."""
    # Check line identification (worth 30%)
    line_score = check_mcq_answer(response.answer)

    # Check code fix with test harness (worth 70%)
    student_code = response.code
    if not student_code.strip():
        score = line_score
        passed = score >= 0.5
        return (passed, {"score": score, "line_score": line_score, "compiled": False, "error": "No code found"}, score, None)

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
            score = line_score
            passed = score >= 0.5
            return (passed, {"score": score, "line_score": line_score, "compiled": False, "error": "Compilation timed out"}, score, None)

        if compile_result.returncode != 0:
            score = line_score + 0.2
            passed = score >= 0.5
            return (passed, {"score": score, "line_score": line_score, "compiled": False, "error": compile_result.stderr[:500]}, score, None)

        try:
            run_result = subprocess.run([exe_file], capture_output=True, text=True, timeout=30)
            output = run_result.stdout

            score_match = re.search(r'Score:\s*(\d+)/(\d+)', output)
            if score_match:
                tests_passed = int(score_match.group(1))
                total = int(score_match.group(2))
                code_score = 0.2 + 0.5 * (tests_passed / total) if total > 0 else 0.2
                score = line_score + code_score
                passed = score >= 0.5
                detailed_result = {
                    "score": score,
                    "line_score": line_score,
                    "compiled": True,
                    "passed": tests_passed,
                    "total": total,
                    "output": output
                }
                return (passed, detailed_result, score, None)
            score = line_score + 0.2
            passed = score >= 0.5
            return (passed, {"score": score, "line_score": line_score, "compiled": True, "error": "Could not parse score", "output": output}, score, None)
        except subprocess.TimeoutExpired:
            score = line_score + 0.2
            passed = score >= 0.5
            return (passed, {"score": score, "line_score": line_score, "compiled": True, "error": "Execution timed out"}, score, None)
        except Exception as e:
            score = line_score + 0.2
            passed = score >= 0.5
            return (passed, {"score": score, "line_score": line_score, "compiled": True, "error": str(e)}, score, None)


if __name__ == "__main__":
    test_response = Response_structure(
        answer="Lines 24 and 29",
        code="""
int inode_to_block(int inode_num) {
    return INODE_START_BLOCK + ((inode_num - 1) / INODES_PER_BLOCK);
}

int inode_offset(int inode_num) {
    return (inode_num - 1) % INODES_PER_BLOCK;
}

struct inode* read_inode(int inode_num) {
    int block = inode_to_block(inode_num);
    int offset = inode_offset(inode_num);
    char* block_data = read_block(block);
    return (struct inode*)(block_data + offset * sizeof(struct inode));
}
"""
    )
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")
