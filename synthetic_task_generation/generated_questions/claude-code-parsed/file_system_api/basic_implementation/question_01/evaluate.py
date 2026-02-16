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


/* Kernel-style types */
typedef uint8_t u8;
typedef uint16_t u16;
typedef uint32_t u32;
typedef uint64_t u64;
typedef int8_t s8;
typedef int16_t s16;
typedef int32_t s32;
typedef int64_t s64;
#define MAX_FD 256
#define MAX_PATH 256

typedef struct {
    bool in_use;
    char path[MAX_PATH];
    int flags;
    size_t offset;
    int inode;
} fd_entry_t;

typedef struct {
    fd_entry_t entries[MAX_FD];
    int num_open;
} fd_table_t;

__STUDENT_CODE__

int main() {
    int passed = 0;
    fd_table_t table;

    /* Test 1: Initialize and allocate first fd */
    fd_table_init(&table);
    int fd1 = fd_alloc(&table, "/test/file1.txt", 0, 100);
    if (fd1 >= 3) {
        printf("Test 1 (first alloc fd=%d): PASS\\n", fd1);
        passed++;
    } else {
        printf("Test 1 (first alloc): FAIL (fd=%d)\\n", fd1);
    }

    /* Test 2: Allocate multiple fds */
    int fd2 = fd_alloc(&table, "/test/file2.txt", 1, 101);
    int fd3 = fd_alloc(&table, "/test/file3.txt", 2, 102);
    if (fd2 != fd1 && fd3 != fd2 && fd3 != fd1 && fd2 >= 3 && fd3 >= 3) {
        printf("Test 2 (multiple allocs): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (multiple allocs): FAIL\\n");
    }

    /* Test 3: Get fd entry and verify contents */
    fd_entry_t *entry = fd_get(&table, fd1);
    if (entry != NULL && entry->in_use && strcmp(entry->path, "/test/file1.txt") == 0 &&
        entry->flags == 0 && entry->inode == 100) {
        printf("Test 3 (get entry): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (get entry): FAIL\\n");
    }

    /* Test 4: Check validity */
    if (fd_is_valid(&table, fd1) && fd_is_valid(&table, fd2) && !fd_is_valid(&table, 999)) {
        printf("Test 4 (validity check): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (validity check): FAIL\\n");
    }

    /* Test 5: Free fd and verify */
    int ret = fd_free(&table, fd2);
    if (ret == 0 && !fd_is_valid(&table, fd2)) {
        printf("Test 5 (free fd): PASS\\n");
        passed++;
    } else {
        printf("Test 5 (free fd): FAIL\\n");
    }

    /* Test 6: Reuse freed fd */
    int fd4 = fd_alloc(&table, "/test/file4.txt", 0, 103);
    if (fd4 == fd2) {
        printf("Test 6 (reuse freed fd): PASS\\n");
        passed++;
    } else {
        printf("Test 6 (reuse freed fd): FAIL (got %d, expected %d)\\n", fd4, fd2);
    }

    /* Test 7: Invalid fd operations */
    if (fd_free(&table, 999) == -1 && fd_get(&table, 999) == NULL) {
        printf("Test 7 (invalid fd ops): PASS\\n");
        passed++;
    } else {
        printf("Test 7 (invalid fd ops): FAIL\\n");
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
    """Evaluate the response and return a tuple (passed, details, score, None).

    Details dict includes: score, compiled, error (if any), output (if any).
    """
    import traceback

    try:
        response_str = response.code

        student_code = extract_c_code(response_str)

        if not student_code.strip():
            details = {"score": 0.0, "compiled": False, "error": "No code found in response_str"}
            return (False, details, 0.0, None)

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
                return (False, details, 0.0, None)

            if compile_result.returncode != 0:
                details = {
                    "score": 0.0,
                    "compiled": False,
                    "error": f"Compilation failed: {compile_result.stderr[:1000]}"
                }
                return (False, details, 0.0, None)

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
                    tests_passed = int(score_match.group(1))
                    total = int(score_match.group(2))
                    score = tests_passed / total if total > 0 else 0.0
                    details = {
                        "score": score,
                        "compiled": True,
                        "tests_passed": tests_passed,
                        "total": total,
                        "output": output
                    }
                    passed = score >= 0.5
                    return (passed, details, score, None)
                else:
                    details = {
                        "score": 0.0,
                        "compiled": True,
                        "error": "Could not parse score from output",
                        "output": output
                    }
                    return (False, details, 0.0, None)
            except subprocess.TimeoutExpired:
                details = {"score": 0.0, "compiled": True, "error": "Execution timed out"}
                return (False, details, 0.0, None)
            except Exception as e:
                details = {
                    "score": 0.0,
                    "compiled": True,
                    "error": str(e),
                    "traceback": traceback.format_exc()
                }
                return (False, details, 0.0, None)

    except Exception as e:
        # Catch any unexpected Python errors in the evaluation itself
        details = {
            "score": 0.0,
            "compiled": False,
            "error": f"Python evaluation error: {str(e)}",
            "traceback": traceback.format_exc()
        }
        return (False, details, 0.0, None)


if __name__ == "__main__":
    test_response = Response_structure(code="test")
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")
