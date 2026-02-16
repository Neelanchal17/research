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
#define MAX_BLOCKS 16
#define BLOCK_SIZE 64

struct file {
    uint32_t size;
    uint32_t blocks[MAX_BLOCKS];
    int block_count;
};

static int free_blocks = 100;

void block_free(uint32_t block) {
    free_blocks++;
}

__STUDENT_CODE__

int main() {
    struct file f;
    int passed = 0;

    f.size = 1024;
    f.block_count = 16;
    for (int i = 0; i < 16; i++) f.blocks[i] = 100 + i;
    free_blocks = 100;

    file_truncate(&f, 256);
    if (free_blocks == 112) {
        printf("Test 1 (blocks freed): PASS\\n"); passed++;
    } else { printf("Test 1 (free_blocks %d): FAIL\\n", free_blocks); }

    if (f.size == 256 && f.block_count == 4) {
        printf("Test 2 (size/count): PASS\\n"); passed++;
    } else { printf("Test 2 (size %d count %d): FAIL\\n", f.size, f.block_count); }

    f.size = 512;
    f.block_count = 8;
    for (int i = 0; i < 8; i++) f.blocks[i] = 200 + i;
    free_blocks = 100;

    file_truncate(&f, 0);
    if (free_blocks == 108 && f.block_count == 0) {
        printf("Test 3 (truncate zero): PASS\\n"); passed++;
    } else { printf("Test 3 (truncate zero): FAIL\\n"); }

    f.size = 128;
    f.block_count = 2;
    free_blocks = 100;

    file_truncate(&f, 256);
    if (free_blocks == 100) {
        printf("Test 4 (extend no free): PASS\\n"); passed++;
    } else { printf("Test 4 (extend no free): FAIL\\n"); }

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
        return (score >= 0.5, {"score": score, "line_score": line_score, "compiled": False, "error": "No code found"}, score, None)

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
