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

EXPECTED_LINES = """Lines 12 (no path validation), 21 (incomplete check doesn't handle all traversal cases)"""

MCQ_ANSWER = "B"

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
#define MAX_PATH 256
#define BASE_DIR "/var/data"

/* Mock realpath for testing */
char* realpath(const char *path, char *resolved_path) {
    /* Simulate resolution - just copy for testing */
    if (strstr(path, "..") != NULL) {
        /* Simulate escaping */
        strcpy(resolved_path, "/etc/passwd");
    } else {
        strcpy(resolved_path, path);
    }
    return resolved_path;
}

__STUDENT_CODE__

int main() {
    int passed = 0;
    char full_path[MAX_PATH];

    /* Test 1: Normal filename accepted */
    int ret = open_user_file("document.txt", full_path, sizeof(full_path));
    if (ret == 0 && strstr(full_path, "document.txt") != NULL) {
        printf("Test 1 (normal file): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (normal file): FAIL\\n");
    }

    /* Test 2: Reject parent directory traversal */
    ret = open_user_file("../etc/passwd", full_path, sizeof(full_path));
    if (ret  < 0) {
        printf("Test 2 (parent traversal): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (parent traversal): FAIL\\n");
    }

    /* Test 3: Reject absolute path */
    ret = open_user_file("/etc/passwd", full_path, sizeof(full_path));
    if (ret  < 0) {
        printf("Test 3 (absolute path): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (absolute path): FAIL\\n");
    }

    /* Test 4: Reject hidden files */
    ret = open_user_file(".secret", full_path, sizeof(full_path));
    if (ret  < 0) {
        printf("Test 4 (hidden file): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (hidden file): FAIL\\n");
    }

    /* Test 5: Reject path with slashes */
    ret = open_user_file("subdir/file.txt", full_path, sizeof(full_path));
    if (ret  < 0) {
        printf("Test 5 (subdir path): PASS\\n");
        passed++;
    } else {
        printf("Test 5 (subdir path): FAIL\\n");
    }

    /* Test 6: Reject empty filename */
    ret = open_user_file("", full_path, sizeof(full_path));
    if (ret  < 0) {
        printf("Test 6 (empty name): PASS\\n");
        passed++;
    } else {
        printf("Test 6 (empty name): FAIL\\n");
    }

    printf("Score: %d/6\\n", passed);
    return passed == 6 ? 0 : 1;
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



def check_mcq_answer(response: str) -> float:
    """Check if MCQ answer is correct."""
    response_upper = response.strip().upper()
    if response_upper.startswith('B') or response_upper == 'B':
        return 0.3
    return 0.0

def evaluate_llm_response(response: Response_structure) -> tuple:
    """Evaluate the response and return a tuple (passed, details, score, None)."""
    response_str = response.answer + "\\n" + response.code

    # Check line identification (worth 30%)
    line_score = check_mcq_answer(response.answer)

    # Check code fix with test harness (worth 70%)
    student_code = extract_c_code(response.code)
    if not student_code.strip():
        details = {"score": line_score, "line_score": line_score, "compiled": False, "error": "No code found"}

        score = details["score"]

        passed = score >= 0.5

        return (passed, details, score, None)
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
            details = {"score": line_score, "line_score": line_score, "compiled": False, "error": "Compilation timed out"}

            score = details["score"]

            passed = score >= 0.5

            return (passed, details, score, None)
        if compile_result.returncode != 0:
            details = {"score": line_score + 0.2, "line_score": line_score, "compiled": False, "error": compile_result.stderr[:500]}

            score = details["score"]

            passed = score >= 0.5

            return (passed, details, score, None)
        try:
            run_result = subprocess.run([exe_file], capture_output=True, text=True, timeout=30)
            output = run_result.stdout

            score_match = re.search(r'Score:\s*(\d+)/(\d+)', output)
            if score_match:
                passed = int(score_match.group(1))
                total = int(score_match.group(2))
                code_score = 0.2 + 0.5 * (passed / total) if total > 0 else 0.2
                details = {
                    "score": line_score + code_score,
                    "line_score": line_score,
                    "compiled": True,
                    "passed": passed,
                    "total": total,
                    "output": output
                }

                score = details["score"]

                passed = score >= 0.5

                return (passed, details, score, None)
            details = {"score": line_score + 0.2, "line_score": line_score, "compiled": True, "error": "Could not parse score", "output": output}

            score = details["score"]

            passed = score >= 0.5

            return (passed, details, score, None)
        except subprocess.TimeoutExpired:
            details = {"score": line_score + 0.2, "line_score": line_score, "compiled": True, "error": "Execution timed out"}

            score = details["score"]

            passed = score >= 0.5

            return (passed, details, score, None)
        except Exception as e:
            details = {"score": line_score + 0.2, "line_score": line_score, "compiled": True, "error": str(e)}

            score = details["score"]

            passed = score >= 0.5

            return (passed, details, score, None)


if __name__ == "__main__":
    test_response = Response_structure(
        answer="Lines 17, 26, 31",
        code='''int copy_file(const char *src, const char *dst) {
    char buffer[BUFFER_SIZE];
    int src_fd = open(src, O_RDONLY);
    if (src_fd < 0) return -1;
    
    int dst_fd = open(dst, O_WRONLY | O_CREAT | O_TRUNC, 0644);
    if (dst_fd < 0) {
        close(src_fd);  /* Fixed: close src_fd on error */
        return -1;
    }
    
    ssize_t bytes;
    while ((bytes = read(src_fd, buffer, BUFFER_SIZE)) > 0) {
        if (write(dst_fd, buffer, bytes) != bytes) {
            close(src_fd);  /* Fixed: close both on error */
            close(dst_fd);
            return -1;
        }
    }
    
    close(src_fd);
    close(dst_fd);
    return 0;
}'''
    )
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")

