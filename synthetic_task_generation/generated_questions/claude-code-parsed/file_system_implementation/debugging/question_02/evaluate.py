#!/usr/bin/env python3
"""
Evaluation script for debugging question.
"""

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
#define BLOCK_SIZE 4096
#define BITS_PER_BYTE 8

struct block_bitmap {
uint8_t* bitmap;
    int total_blocks;
    int free_blocks;
};

__STUDENT_CODE__

int main() {
    int passed = 0;
    uint8_t bitmap[8];
    memset(bitmap, 0, sizeof(bitmap));
    struct block_bitmap bm = {bitmap, 64, 64};

    int b1 = allocate_block(&bm);
    if (b1 == 0) { printf("Test 1 (first alloc): PASS\\n"); passed++; }
    else { printf("Test 1 (first alloc): FAIL\\n"); }

    int b2 = allocate_block(&bm);
    if (b2 == 1) { printf("Test 2 (second alloc): PASS\\n"); passed++; }
    else { printf("Test 2 (second alloc): FAIL\\n"); }

    int b3 = allocate_block(&bm);
    if (b3 == 2) { printf("Test 3 (third alloc): PASS\\n"); passed++; }
    else { printf("Test 3 (third alloc): FAIL\\n"); }

    free_block(&bm, 1);
    int b4 = allocate_block(&bm);
    if (b4 == 1) { printf("Test 4 (realloc): PASS\\n"); passed++; }
    else { printf("Test 4 (realloc): FAIL\\n"); }

    if (bm.free_blocks == 61) { printf("Test 5 (count): PASS\\n"); passed++; }
    else { printf("Test 5 (count): FAIL\\n"); }

    printf("Score: %d/5\\n", passed);
    return passed == 5 ? 0 : 1;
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
    test_response = Response_structure(answer="", code="// Test")
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")
