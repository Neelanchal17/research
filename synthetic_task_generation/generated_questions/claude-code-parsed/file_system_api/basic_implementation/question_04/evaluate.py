#!/usr/bin/env python3
"""
Evaluation script - transformed for test_eval_unified.py
Correctness testing only (no performance testing).
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from output_structure import Response_structure

import re
import subprocess
import tempfile

TEST_HARNESS_CORRECTNESS = """
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdbool.h>
#include <stdint.h>


/* Kernel-style types */
typedef uint8_t u8;
typedef uint16_t u16;
typedef uint32_t u32;
typedef uint64_t u64;
typedef int8_t s8;
typedef int16_t s16;
typedef int32_t s32;
typedef int64_t s64;
#define MAX_NAME_LEN 255
#define MAX_DIR_ENTRIES 128

typedef struct {
    char name[MAX_NAME_LEN + 1];
    uint32_t inode;
    uint8_t type;
    bool in_use;
} dir_entry_t;

typedef struct {
    dir_entry_t entries[MAX_DIR_ENTRIES];
    int count;
    uint32_t parent_inode;
} directory_t;

__STUDENT_CODE__

int main() {
    int passed = 0;
    directory_t dir;

    /* Test 1: Initialize directory */
    dir_init(&dir, 1);  /* Parent inode = 1 */
    if (dir.parent_inode == 1 && dir_is_empty(&dir)) {
        printf("Test 1 (init directory): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (init directory): FAIL\\n");
    }

    /* Test 2: Add file entry */
    int ret = dir_add(&dir, "file1.txt", 10, 1);
    if (ret == 0 && dir_lookup(&dir, "file1.txt") == 10) {
        printf("Test 2 (add file): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (add file): FAIL\\n");
    }

    /* Test 3: Add directory entry */
    ret = dir_add(&dir, "subdir", 20, 2);
    if (ret == 0 && dir_get_type(&dir, "subdir") == 2) {
        printf("Test 3 (add directory): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (add directory): FAIL\\n");
    }

    /* Test 4: Duplicate name fails */
    ret = dir_add(&dir, "file1.txt", 30, 1);
    if (ret  < 0) {
        printf("Test 4 (duplicate name): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (duplicate name): FAIL\\n");
    }

    /* Test 5: Entry count */
    dir_add(&dir, "file2.txt", 11, 1);
    if (dir_count(&dir) == 3 && !dir_is_empty(&dir)) {
        printf("Test 5 (entry count): PASS\\n");
        passed++;
    } else {
        printf("Test 5 (entry count): FAIL (count=%d)\\n", dir_count(&dir));
    }

    /* Test 6: Remove entry */
    ret = dir_remove(&dir, "file1.txt");
    if (ret == 0 && dir_lookup(&dir, "file1.txt") == -1 && dir_count(&dir) == 2) {
        printf("Test 6 (remove entry): PASS\\n");
        passed++;
    } else {
        printf("Test 6 (remove entry): FAIL\\n");
    }

    /* Test 7: Remove non-existent */
    ret = dir_remove(&dir, "nonexistent");
    if (ret  < 0) {
        printf("Test 7 (remove non-existent): PASS\\n");
        passed++;
    } else {
        printf("Test 7 (remove non-existent): FAIL\\n");
    }

    printf("Score: %d/7\\n", passed);
    return passed == 7 ? 0 : 1;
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


def compile_and_run(code: str, harness: str, timeout: int = 30) -> tuple:
    """Compile and run C code with given harness. Returns (success, output, error)."""
    full_code = harness.replace("__STUDENT_CODE__", code)

    with tempfile.TemporaryDirectory() as tmpdir:
        src_file = os.path.join(tmpdir, 'solution.c')
        exe_file = os.path.join(tmpdir, 'solution')

        with open(src_file, 'w') as f:
            f.write(full_code)

        try:
            compile_result = subprocess.run(
                ['gcc', '-O2', '-o', exe_file, src_file, '-lm', '-w'],
                capture_output=True, text=True, timeout=30
            )
        except subprocess.TimeoutExpired:
            return (False, "", "Compilation timed out")

        if compile_result.returncode != 0:
            return (False, "", f"Compilation failed: {compile_result.stderr[:500]}")

        try:
            run_result = subprocess.run(
                [exe_file],
                capture_output=True,
                text=True,
                timeout=timeout
            )
            return (True, run_result.stdout, "")
        except subprocess.TimeoutExpired:
            return (False, "", "Execution timed out")
        except Exception as e:
            return (False, "", str(e))


def evaluate_llm_response(response: Response_structure) -> tuple:
    """Evaluate the response and return a tuple (passed, details, score, None).

    Scoring: 100% correctness (tests passed / total tests).
    """
    import traceback

    try:
        response_str = response.code
        student_code = extract_c_code(response_str)

        if not student_code.strip():
            details = {"score": 0.0, "compiled": False, "error": "No code found in response"}
            return (False, details, 0.0, None)

        # Run correctness tests
        success, output, error = compile_and_run(student_code, TEST_HARNESS_CORRECTNESS)

        if not success:
            details = {"score": 0.0, "compiled": False, "error": error}
            return (False, details, 0.0, None)

        score_match = re.search(r'Score:\s*(\d+)/(\d+)', output)
        if not score_match:
            details = {
                "score": 0.0,
                "compiled": True,
                "error": "Could not parse score from output",
                "output": output
            }
            return (False, details, 0.0, None)

        tests_passed = int(score_match.group(1))
        total = int(score_match.group(2))
        correctness_score = tests_passed / total if total > 0 else 0.0

        test_results = parse_test_results(output)

        # Final score is just the correctness score
        final_score = correctness_score

        details = {
            "score": final_score,
            "compiled": True,
            "correctness_score": correctness_score,
            "tests_passed": tests_passed,
            "total": total,
            "passed_tests": test_results["passed_tests"],
            "failed_tests": test_results["failed_tests"],
            "output": output
        }

        passed = final_score >= 0.5
        return (passed, details, final_score, None)

    except Exception as e:
        details = {
            "score": 0.0,
            "compiled": False,
            "error": f"Python evaluation error: {str(e)}",
            "traceback": traceback.format_exc()
        }
        return (False, details, 0.0, None)


if __name__ == "__main__":
    from output_structure import Response_structure
    # Simple test
    test_response = Response_structure(code="// test code")
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")
    print(f"Score: {result[2]}")
