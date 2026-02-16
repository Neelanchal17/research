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
#include <time.h>
#include <unistd.h>


/* Kernel-style types */
typedef uint8_t u8;
typedef uint16_t u16;
typedef uint32_t u32;
typedef uint64_t u64;
typedef int8_t s8;
typedef int16_t s16;
typedef int32_t s32;
typedef int64_t s64;
#define MAX_INODES 1024
#define DIRECT_BLOCKS 12

typedef struct {
    uint32_t mode;
    uint32_t uid;
    uint32_t gid;
    uint64_t size;
    time_t atime;
    time_t mtime;
    time_t ctime;
    uint32_t nlinks;
    uint32_t blocks[DIRECT_BLOCKS];
    bool in_use;
} inode_t;

typedef struct {
    inode_t inodes[MAX_INODES];
    int num_used;
} inode_table_t;

__STUDENT_CODE__

int main() {
    int passed = 0;
    inode_table_t table;

    /* Test 1: Initialize and allocate inode */
    inode_table_init(&table);
    int inum1 = inode_alloc(&table, 0100644);  /* Regular file, rw-r--r-- */
    if (inum1 >= 0 && inum1 < MAX_INODES) {
        printf("Test 1 (alloc inode): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (alloc inode): FAIL\\n");
    }

    /* Test 2: Get inode and verify mode */
    inode_t *inode = inode_get(&table, inum1);
    if (inode != NULL && inode->mode == 0100644 && inode->in_use) {
        printf("Test 2 (get inode): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (get inode): FAIL\\n");
    }

    /* Test 3: Link count operations */
    inode_link(inode);
    inode_link(inode);
    if (inode->nlinks == 3) {  /* Initial 1 + 2 links */
        printf("Test 3 (link count): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (link count): FAIL (nlinks=%d)\\n", inode->nlinks);
    }

    /* Test 4: Unlink and check count */
    int count = inode_unlink(inode);
    if (count == 2) {
        printf("Test 4 (unlink): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (unlink): FAIL\\n");
    }

    /* Test 5: Touch modification time */
    time_t old_mtime = inode->mtime;
    sleep(1);
    inode_touch_mtime(inode);
    if (inode->mtime > old_mtime && inode->ctime >= inode->mtime) {
        printf("Test 5 (touch mtime): PASS\\n");
        passed++;
    } else {
        printf("Test 5 (touch mtime): FAIL\\n");
    }

    /* Test 6: Free inode */
    int ret = inode_free(&table, inum1);
    inode_t *freed = inode_get(&table, inum1);
    if (ret == 0 && (freed == NULL || !freed->in_use)) {
        printf("Test 6 (free inode): PASS\\n");
        passed++;
    } else {
        printf("Test 6 (free inode): FAIL\\n");
    }

    /* Test 7: Invalid inode number */
    if (inode_get(&table, -1) == NULL && inode_get(&table, MAX_INODES) == NULL) {
        printf("Test 7 (invalid inum): PASS\\n");
        passed++;
    } else {
        printf("Test 7 (invalid inum): FAIL\\n");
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

        # Step 1: Run correctness tests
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
