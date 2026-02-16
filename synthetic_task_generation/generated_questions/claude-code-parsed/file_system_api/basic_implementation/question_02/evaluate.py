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
#include <sys/types.h>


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
#define MAX_FILE_SIZE (BLOCK_SIZE * 16)

typedef struct {
    uint8_t data[MAX_FILE_SIZE];
    size_t size;
    size_t offset;
    int flags;
} file_handle_t;

__STUDENT_CODE__

int main() {
    int passed = 0;
    file_handle_t fh;
    char buf[256];

    /* Test 1: Write to empty file */
    file_init(&fh, 2);  /* O_RDWR */
    ssize_t written = file_write(&fh, "Hello, World!", 13);
    if (written == 13 && fh.size == 13 && file_tell(&fh) == 13) {
        printf("Test 1 (basic write): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (basic write): FAIL\\n");
    }

    /* Test 2: Seek and read */
    file_seek(&fh, 0, 0);  /* SEEK_SET */
    ssize_t rd = file_read(&fh, buf, 13);
    buf[13] = '\0';
    if (rd == 13 && strcmp(buf, "Hello, World!") == 0) {
        printf("Test 2 (seek and read): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (seek and read): FAIL\\n");
    }

    /* Test 3: Partial read */
    file_seek(&fh, 7, 0);
    rd = file_read(&fh, buf, 100);
    buf[rd] = '\0';
    if (rd == 6 && strcmp(buf, "World!") == 0) {
        printf("Test 3 (partial read): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (partial read): FAIL (rd=%zd, buf=%s)\\n", rd, buf);
    }

    /* Test 4: SEEK_CUR */
    file_seek(&fh, 0, 0);
    file_seek(&fh, 5, 1);  /* SEEK_CUR */
    if (file_tell(&fh) == 5) {
        printf("Test 4 (SEEK_CUR): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (SEEK_CUR): FAIL\\n");
    }

    /* Test 5: SEEK_END */
    off_t pos = file_seek(&fh, -3, 2);  /* SEEK_END */
    if (pos == 10) {
        printf("Test 5 (SEEK_END): PASS\\n");
        passed++;
    } else {
        printf("Test 5 (SEEK_END): FAIL (pos=%ld)\\n", (long)pos);
    }

    /* Test 6: Overwrite in middle */
    file_seek(&fh, 7, 0);
    file_write(&fh, "C!", 2);
    file_seek(&fh, 0, 0);
    file_read(&fh, buf, 20);
    buf[13] = '\0';
    if (strcmp(buf, "Hello, C!rld!") == 0) {
        printf("Test 6 (overwrite middle): PASS\\n");
        passed++;
    } else {
        printf("Test 6 (overwrite middle): FAIL (buf=%s)\\n", buf);
    }

    /* Test 7: Read-only file write fails */
    file_init(&fh, 0);  /* O_RDONLY */
    written = file_write(&fh, "test", 4);
    if (written  < 0) {
        printf("Test 7 (read-only write): PASS\\n");
        passed++;
    } else {
        printf("Test 7 (read-only write): FAIL\\n");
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
