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

EXPECTED_LINES = """Lines 14-25 (race condition between stat() check and open())"""

MCQ_ANSWER = "B"

TEST_HARNESS = """
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdbool.h>
#include <stdint.h>
#include <sys/stat.h>
#include <fcntl.h>
#include <unistd.h>

#define ALLOWED_UID 1000

static int simulated_uid = 1000;
static int fd_uid = 1000;
static int fd_counter = 100;
static bool race_triggered = false;

/* Mock functions */
int stat(const char *path, struct stat *st) {
    st->st_uid = simulated_uid;
    return 0;
}

int fstat(int fd, struct stat *st) {
    st->st_uid = fd_uid;
    return 0;
}

int open(const char *path, int flags, ...) {
    if (race_triggered) {
        fd_uid = 9999;  /* Simulate file was swapped */
    }
    return fd_counter++;
}

ssize_t write(int fd, const void *buf, size_t count) {
    return count;
}

int close(int fd) {
    return 0;
}

__STUDENT_CODE__

int main() {
    int passed = 0;

    /* Test 1: Normal case - owner can write */
    simulated_uid = 1000;
    fd_uid = 1000;
    race_triggered = false;
    int ret = write_if_owner("/test/file", "data", 4);
    if (ret == 0) {
        printf("Test 1 (owner writes): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (owner writes): FAIL (ret=%d)\\n", ret);
    }

    /* Test 2: Non-owner rejected */
    simulated_uid = 9999;
    fd_uid = 9999;
    ret = write_if_owner("/test/file", "data", 4);
    if (ret == -2) {
        printf("Test 2 (non-owner rejected): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (non-owner rejected): FAIL\\n");
    }

    /* Test 3: Race condition - file swapped after check */
    simulated_uid = 1000;  /* stat sees owner */
    fd_uid = 1000;
    race_triggered = true;  /* File gets swapped */
    ret = write_if_owner("/test/file", "data", 4);
    /* Fixed code should use fstat and detect the swap */
    if (ret == -2) {
        printf("Test 3 (race prevented): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (race prevented): FAIL (ret=%d, vulnerable to race)\\n", ret);
    }

    /* Test 4: fstat used instead of stat */
    race_triggered = false;
    simulated_uid = 1000;
    fd_uid = 1000;
    ret = write_if_owner("/test/file", "data", 4);
    if (ret == 0) {
        printf("Test 4 (fstat path): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (fstat path): FAIL\\n");
    }

    printf("Score: %d/4\\n", passed);
    return passed == 4 ? 0 : 1;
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

