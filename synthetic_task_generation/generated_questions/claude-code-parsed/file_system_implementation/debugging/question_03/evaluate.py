#!/usr/bin/env python3
"""Evaluation script for debugging question."""

import sys
import os
import subprocess
import tempfile
import re

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from output_structure import Response_structure

MCQ_ANSWER = "B"

TEST_HARNESS = """
#include <stdio.h>
#include <stdint.h>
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
#define BLOCK_SIZE 4096
#define PTRS_PER_BLOCK (BLOCK_SIZE / sizeof(uint32_t))
#define DIRECT_BLOCKS 12
#define SINGLE_INDIRECT_BLOCKS (PTRS_PER_BLOCK)

struct inode {
    uint32_t direct[DIRECT_BLOCKS];
    uint32_t single_indirect;
    uint32_t double_indirect;
};

static char disk[2048 * BLOCK_SIZE];

uint32_t* read_block(uint32_t block_num) {
    return (uint32_t*)(disk + block_num * BLOCK_SIZE);
}

void init_disk(struct inode* inode) {
    memset(disk, 0, sizeof(disk));
    for (int i = 0; i < DIRECT_BLOCKS; i++) inode->direct[i] = 100 + i;
    inode->single_indirect = 200;
    uint32_t* si = read_block(200);
    for (uint32_t i = 0; i < PTRS_PER_BLOCK; i++) si[i] = 300 + i;
    inode->double_indirect = 400;
    uint32_t* di = read_block(400);
    for (int i = 0; i < 4; i++) {
        di[i] = 500 + i;
        uint32_t* si2 = read_block(500 + i);
        for (uint32_t j = 0; j < PTRS_PER_BLOCK; j++) si2[j] = 600 + i * PTRS_PER_BLOCK + j;
    }
}

__STUDENT_CODE__

int main() {
    struct inode inode;
    init_disk(&inode);
    int passed = 0;
    if (get_block_ptr(&inode, 0) == 100) { printf("Test 1: PASS\\n"); passed++; }
    else { printf("Test 1: FAIL\\n"); }
    if (get_block_ptr(&inode, 12) == 300) { printf("Test 2: PASS\\n"); passed++; }
    else { printf("Test 2: FAIL\\n"); }
    uint32_t di_start = DIRECT_BLOCKS + SINGLE_INDIRECT_BLOCKS;
    if (get_block_ptr(&inode, di_start) == 600) { printf("Test 3: PASS\\n"); passed++; }
    else { printf("Test 3: FAIL\\n"); }
    if (get_block_ptr(&inode, di_start + 5) == 605) { printf("Test 4: PASS\\n"); passed++; }
    else { printf("Test 4: FAIL\\n"); }
    printf("Score: %d/4\\n", passed);
    return passed == 4 ? 0 : 1;
}
"""

def check_mcq_answer(response: str) -> float:
    """Check if MCQ answer is correct."""
    response_upper = response.strip().upper()
    if response_upper.startswith('B') or response_upper == 'B':
        return 0.3
    return 0.0



def evaluate_llm_response(response: Response_structure) -> tuple:
    line_score = check_mcq_answer(response.answer)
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
            compile_result = subprocess.run(['gcc', '-o', exe_file, src_file, '-lm', '-w'], capture_output=True, text=True, timeout=30)
        except subprocess.TimeoutExpired:
            score = line_score
            return (score >= 0.5, {"score": score, "line_score": line_score, "compiled": False, "error": "Compilation timed out"}, score, None)
        if compile_result.returncode != 0:
            score = line_score + 0.2
            return (score >= 0.5, {"score": score, "line_score": line_score, "compiled": False, "error": compile_result.stderr[:500]}, score, None)
        try:
            run_result = subprocess.run([exe_file], capture_output=True, text=True, timeout=30)
            output = run_result.stdout
            score_match = re.search(r'Score:\s*(\d+)/(\d+)', output)
            if score_match:
                tests_passed = int(score_match.group(1))
                total = int(score_match.group(2))
                code_score = 0.2 + 0.5 * (tests_passed / total) if total > 0 else 0.2
                score = line_score + code_score
                return (score >= 0.5, {"score": score, "line_score": line_score, "compiled": True, "passed": tests_passed, "total": total, "output": output}, score, None)
            score = line_score + 0.2
            return (score >= 0.5, {"score": score, "line_score": line_score, "compiled": True, "error": "Could not parse score", "output": output}, score, None)
        except subprocess.TimeoutExpired:
            score = line_score + 0.2
            return (score >= 0.5, {"score": score, "line_score": line_score, "compiled": True, "error": "Execution timed out"}, score, None)
        except Exception as e:
            score = line_score + 0.2
            return (score >= 0.5, {"score": score, "line_score": line_score, "compiled": True, "error": str(e)}, score, None)

if __name__ == "__main__":
    test_response = Response_structure(answer="", code="// Test")
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")
