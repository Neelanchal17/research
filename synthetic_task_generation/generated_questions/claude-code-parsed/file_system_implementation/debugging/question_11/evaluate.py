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
#include <errno.h>


/* Kernel-style types */
typedef uint8_t u8;
typedef uint16_t u16;
typedef uint32_t u32;
typedef uint64_t u64;
typedef int8_t s8;
typedef int16_t s16;
typedef int32_t s32;
typedef int64_t s64;
#define MAX_INODES 32

struct inode {
    int ref_count;
    bool allocated;
    uint32_t size;
};

static struct inode inodes[MAX_INODES];

struct inode* inode_get(int inum) {
    if (inum < 0 || inum >= MAX_INODES) return NULL;
    if (!inodes[inum].allocated) return NULL;
    inodes[inum].ref_count++;
    return &inodes[inum];
}

void inode_put(struct inode *inode) {
    if (inode) inode->ref_count--;
}

void setup_inode(int inum, uint32_t size) {
    inodes[inum].allocated = true;
    inodes[inum].ref_count = 0;
    inodes[inum].size = size;
}

__STUDENT_CODE__

int main() {
    int passed = 0;

    memset(inodes, 0, sizeof(inodes));
    setup_inode(5, 100);
    file_open(5, -1);
    if (inodes[5].ref_count == 0) {
        printf("Test 1 (flags error): PASS\\n"); passed++;
    } else { printf("Test 1 (ref_count %d): FAIL\\n", inodes[5].ref_count); }

    memset(inodes, 0, sizeof(inodes));
    setup_inode(10, 2000000);
    file_open(10, 0);
    if (inodes[10].ref_count == 0) {
        printf("Test 2 (size error): PASS\\n"); passed++;
    } else { printf("Test 2 (ref_count %d): FAIL\\n", inodes[10].ref_count); }

    memset(inodes, 0, sizeof(inodes));
    setup_inode(15, 100);
    int fd = file_open(15, 0);
    if (fd == 15 && inodes[15].ref_count == 1) {
        printf("Test 3 (success): PASS\\n"); passed++;
    } else { printf("Test 3 (success): FAIL\\n"); }

    memset(inodes, 0, sizeof(inodes));
    setup_inode(20, 100);
    for (int i = 0; i < 10; i++) {
        file_open(20, -1);
    }
    if (inodes[20].ref_count == 0) {
        printf("Test 4 (no leak): PASS\\n"); passed++;
    } else { printf("Test 4 (ref_count %d): FAIL\\n", inodes[20].ref_count); }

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
