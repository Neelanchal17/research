#!/usr/bin/env python3
"""
Evaluation script - transformed for test_eval_unified.py
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from output_structure import Response_structure

import re
import subprocess
import tempfile

TEST_HARNESS = """
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdbool.h>
#include <stdint.h>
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
#define MAX_OPEN_FILES 1024
#define MAX_PATH 256

typedef struct {
    int inode;
    int flags;
    size_t offset;
    int ref_count;
    bool in_use;
} open_file_entry_t;

typedef struct {
    open_file_entry_t entries[MAX_OPEN_FILES];
    int num_open;
} open_file_table_t;

__STUDENT_CODE__

int main() {
    int passed = 0;
    open_file_table_t table;

    /* Test 1: Initialize and add entry */
    oft_init(&table);
    int idx1 = oft_add(&table, 100, 2);  /* inode 100, O_RDWR */
    if (idx1 >= 0) {
        printf("Test 1 (add entry): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (add entry): FAIL\\n");
    }

    /* Test 2: Get entry and verify */
    open_file_entry_t *entry = oft_get(&table, idx1);
    if (entry != NULL && entry->inode == 100 && entry->flags == 2 && entry->ref_count == 1) {
        printf("Test 2 (get entry): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (get entry): FAIL\\n");
    }

    /* Test 3: Reference counting */
    oft_ref(&table, idx1);
    oft_ref(&table, idx1);
    entry = oft_get(&table, idx1);
    if (entry->ref_count == 3) {
        printf("Test 3 (ref count): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (ref count): FAIL (count=%d)\\n", entry->ref_count);
    }

    /* Test 4: Unreference */
    int count = oft_unref(&table, idx1);
    if (count == 2) {
        printf("Test 4 (unref): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (unref): FAIL\\n");
    }

    /* Test 5: Find by inode */
    int idx2 = oft_add(&table, 200, 0);
    int found = oft_find_by_inode(&table, 200);
    if (found == idx2) {
        printf("Test 5 (find by inode): PASS\\n");
        passed++;
    } else {
        printf("Test 5 (find by inode): FAIL\\n");
    }

    /* Test 6: Count open files */
    if (oft_count(&table) == 2) {
        printf("Test 6 (count): PASS\\n");
        passed++;
    } else {
        printf("Test 6 (count): FAIL\\n");
    }

    /* Test 7: Unref to zero removes entry */
    oft_unref(&table, idx1);
    oft_unref(&table, idx1);  /* ref_count now 0, should remove */
    if (oft_find_by_inode(&table, 100) < 0 && oft_count(&table) == 1) {
        printf("Test 7 (remove on zero ref): PASS\\n");
        passed++;
    } else {
        printf("Test 7 (remove on zero ref): FAIL\\n");
    }

    printf("Score: %d/7\\n", passed);
    return passed == 7 ? 0 : 1;
}
"""

def extract_c_code(response: str) -> str:
    """Extract C code from response."""
    # Try to find code in ```c blocks
    pattern = r'```c\s*(.*?)```'
    matches = re.findall(pattern, response, re.DOTALL)
    if matches:
        return '\n'.join(matches)
    # Try generic code blocks
    pattern = r'```\s*(.*?)```'
    matches = re.findall(pattern, response, re.DOTALL)
    if matches:
        return '\n'.join(matches)
    # Return raw response as fallback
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
    """Evaluate the response and return a tuple (passed, details, score, None)."""
    response_str = response.code

    student_code = extract_c_code(response_str)

    if not student_code.strip():
        details = {"score": 0.0, "compiled": False, "error": "No code found in response_str"}

        score = details["score"]

        passed = score >= 0.5

        return (passed, details, score, None)
    # Replace placeholder with student code
    full_code = TEST_HARNESS.replace("__STUDENT_CODE__", student_code)

    with tempfile.TemporaryDirectory() as tmpdir:
        src_file = os.path.join(tmpdir, 'solution.c')
        exe_file = os.path.join(tmpdir, 'solution')

        with open(src_file, 'w') as f:
            f.write(full_code)

        # Compile
        try:
            compile_result = subprocess.run(
                ['gcc', '-o', exe_file, src_file, '-lm', '-w'],
                capture_output=True, text=True, timeout=30
            )
        except subprocess.TimeoutExpired:
            details = {"score": 0.0, "compiled": False, "error": "Compilation timed out"}

            score = details["score"]

            passed = score >= 0.5

            return (passed, details, score, None)
        if compile_result.returncode != 0:
            details = {
                "score": 0.0,
                "compiled": False,
                "error": compile_result.stderr[:500]
            }

            score = details["score"]

            passed = score >= 0.5

            return (passed, details, score, None)
        # Run
        try:
            run_result = subprocess.run(
                [exe_file],
                capture_output=True,
                text=True,
                timeout=30
            )
            output = run_result.stdout

            # Parse score
            score_match = re.search(r'Score:\s*(\d+)/(\d+)', output)
            if score_match:

                passed_count = int(score_match.group(1))

                total = int(score_match.group(2))

                score = passed_count / total if total > 0 else 0.0

                test_results = parse_test_results(output)

                details = {

                    "score": score,

                    "compiled": True,

                    "tests_passed": passed_count,

                    "tests_total": total,

                    "passed_tests": test_results["passed_tests"],

                    "failed_tests": test_results["failed_tests"],

                    "output": output

                }

                score = details["score"]

                passed = score >= 0.5

                return (passed, details, score, None)
            else:
                details = {
                    "score": 0.0,
                    "compiled": True,
                    "error": "Could not parse score from output",
                    "output": output
                }

                score = details["score"]

                passed = score >= 0.5

                return (passed, details, score, None)
        except subprocess.TimeoutExpired:
            details = {"score": 0.0, "compiled": True, "error": "Execution timed out"}

            score = details["score"]

            passed = score >= 0.5

            return (passed, details, score, None)
        except Exception as e:
            details = {"score": 0.0, "compiled": True, "error": str(e)}

            score = details["score"]

            passed = score >= 0.5

            return (passed, details, score, None)


if __name__ == "__main__":
    test_response = Response_structure(code="test")
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")
