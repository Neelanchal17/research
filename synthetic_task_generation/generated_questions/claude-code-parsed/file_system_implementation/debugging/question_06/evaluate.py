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
#define CACHE_SIZE 4
#define BLOCK_SIZE 64

struct cache_entry {
    int block_num;
    uint8_t data[BLOCK_SIZE];
    bool valid;
    bool dirty;
};

static struct cache_entry cache[CACHE_SIZE];
static uint8_t disk[100][BLOCK_SIZE];
static int write_count = 0;

void disk_write(int block, uint8_t *data) {
    memcpy(disk[block], data, BLOCK_SIZE);
    write_count++;
}

void reset_test() {
    memset(cache, 0, sizeof(cache));
    memset(disk, 0, sizeof(disk));
    write_count = 0;
}

__STUDENT_CODE__

int main() {
    int passed = 0;
    uint8_t data[BLOCK_SIZE];

    reset_test();
    memset(data, 0xAA, BLOCK_SIZE);
    cache_write(5, data);
    if (memcmp(cache[0].data, data, BLOCK_SIZE) == 0) {
        printf("Test 1 (cache write): PASS\\n"); passed++;
    } else { printf("Test 1 (cache write): FAIL\\n"); }

    reset_test();
    for (int i = 0; i < CACHE_SIZE + 1; i++) {
        memset(data, i, BLOCK_SIZE);
        cache_write(i, data);
    }
    uint8_t expected[BLOCK_SIZE];
    memset(expected, 0, BLOCK_SIZE);
    if (memcmp(disk[0], expected, BLOCK_SIZE) == 0) {
        printf("Test 2 (eviction write): PASS\\n"); passed++;
    } else { printf("Test 2 (eviction write): FAIL\\n"); }

    reset_test();
    memset(data, 0xBB, BLOCK_SIZE);
    cache_write(10, data);
    int writes_before = write_count;
    memset(data, 0xCC, BLOCK_SIZE);
    cache_write(10, data);
    if (write_count == writes_before) {
        printf("Test 3 (no extra write): PASS\\n"); passed++;
    } else { printf("Test 3 (no extra write): FAIL\\n"); }

    reset_test();
    memset(data, 0xDD, BLOCK_SIZE);
    cache_write(0, data);
    for (int i = 1; i <= CACHE_SIZE; i++) {
        memset(data, i, BLOCK_SIZE);
        cache_write(i, data);
    }
    memset(expected, 0xDD, BLOCK_SIZE);
    if (memcmp(disk[0], expected, BLOCK_SIZE) == 0) {
        printf("Test 4 (correct evict data): PASS\\n"); passed++;
    } else { printf("Test 4 (correct evict data): FAIL\\n"); }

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
