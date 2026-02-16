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
#include <time.h>


/* Kernel-style types */
typedef uint8_t u8;
typedef uint16_t u16;
typedef uint32_t u32;
typedef uint64_t u64;
typedef int8_t s8;
typedef int16_t s16;
typedef int32_t s32;
typedef int64_t s64;
#define S_IFREG  0100000
#define S_IFDIR  0040000
#define S_IFLNK  0120000
#define S_IFBLK  0060000
#define S_IFCHR  0020000

typedef struct {
    uint64_t st_dev;
    uint64_t st_ino;
    uint32_t st_mode;
    uint32_t st_nlink;
    uint32_t st_uid;
    uint32_t st_gid;
    uint64_t st_rdev;
    int64_t st_size;
    int64_t st_blksize;
    int64_t st_blocks;
    time_t st_atime;
    time_t st_mtime;
    time_t st_ctime;
} file_stat_t;

__STUDENT_CODE__

int main() {
    int passed = 0;
    file_stat_t st;

    /* Test 1: Initialize stat */
    stat_init(&st);
    if (st.st_nlink == 1 && st.st_blksize == 4096) {
        printf("Test 1 (stat init): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (stat init): FAIL\\n");
    }

    /* Test 2: Regular file detection */
    st.st_mode = S_IFREG | 0644;
    if (S_ISREG(st.st_mode) && !S_ISDIR(st.st_mode) && !S_ISLNK(st.st_mode)) {
        printf("Test 2 (regular file): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (regular file): FAIL\\n");
    }

    /* Test 3: Directory detection */
    st.st_mode = S_IFDIR | 0755;
    if (S_ISDIR(st.st_mode) && !S_ISREG(st.st_mode)) {
        printf("Test 3 (directory): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (directory): FAIL\\n");
    }

    /* Test 4: Symbolic link detection */
    st.st_mode = S_IFLNK | 0777;
    if (S_ISLNK(st.st_mode)) {
        printf("Test 4 (symlink): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (symlink): FAIL\\n");
    }

    /* Test 5: Permission extraction */
    st.st_mode = S_IFREG | 0755;
    if (S_IPERMS(st.st_mode) == 0755) {
        printf("Test 5 (permissions): PASS\\n");
        passed++;
    } else {
        printf("Test 5 (permissions): FAIL (got: %o)\\n", S_IPERMS(st.st_mode));
    }

    /* Test 6: File type extraction */
    if (S_IFMT(S_IFREG | 0644) == S_IFREG && S_IFMT(S_IFDIR | 0755) == S_IFDIR) {
        printf("Test 6 (file type): PASS\\n");
        passed++;
    } else {
        printf("Test 6 (file type): FAIL\\n");
    }

    /* Test 7: Block calculation */
    if (size_to_blocks(0) == 0 && size_to_blocks(512) == 1 &&
        size_to_blocks(513) == 2 && size_to_blocks(1024) == 2) {
        printf("Test 7 (block calculation): PASS\\n");
        passed++;
    } else {
        printf("Test 7 (block calculation): FAIL\\n");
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
