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
#define MAX_NAME_LEN 28
#define MAX_ENTRIES 64

struct dir_entry {
    char name[MAX_NAME_LEN];
    uint32_t inode;
    bool valid;
};

struct directory {
    struct dir_entry entries[MAX_ENTRIES];
    int count;
};

__STUDENT_CODE__

int main() {
    struct directory dir;
    int passed = 0;

    dir_init(&dir);
    if (dir_count(&dir) == 0) { printf("Test 1 (init): PASS\\n"); passed++; }
    else { printf("Test 1 (init): FAIL\\n"); }

    dir_add(&dir, "file.txt", 10);
    if (dir_lookup(&dir, "file.txt") == 10) { printf("Test 2 (add/lookup): PASS\\n"); passed++; }
    else { printf("Test 2 (add/lookup): FAIL\\n"); }

    dir_add(&dir, "data.bin", 20);
    dir_add(&dir, "readme.md", 30);
    if (dir_count(&dir) == 3) { printf("Test 3 (count): PASS\\n"); passed++; }
    else { printf("Test 3 (count): FAIL\\n"); }

    dir_remove(&dir, "data.bin");
    if (dir_lookup(&dir, "data.bin") == -1 && dir_count(&dir) == 2) {
        printf("Test 4 (remove): PASS\\n"); passed++;
    } else { printf("Test 4 (remove): FAIL\\n"); }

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
