#!/usr/bin/env python3
"""
Evaluation script - transformed for test_eval_unified.py
Correctness testing only (no performance testing).

Scoring breakdown:
- MCQ (30%): Multiple choice answer correctness
- Code Correctness (70%): Functional tests passing
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from output_structure import Response_structure

import re
import subprocess
import tempfile

MCQ_ANSWER = "B"

TEST_HARNESS = """
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdbool.h>

/* Mock fd tracking */
static int fd_states[256];  /* 0=never opened, 1=open, 2=closed */
static int next_fd = 100;
static int double_close_count = 0;

int mock_open(const char *path, int flags) {
    int fd = next_fd++;
    fd_states[fd] = 1;  /* Mark as open */
    return fd;
}

int mock_close(int fd) {
    if (fd < 0 || fd >= 256) return -1;
    if (fd_states[fd] == 2) {
        double_close_count++;  /* Detected double close */
        return -1;
    }
    if (fd_states[fd] == 1) {
        fd_states[fd] = 2;  /* Mark as closed */
        return 0;
    }
    return -1;
}

static char mock_buf[256] = "Xtest data for processing";
static int read_count = 0;

ssize_t mock_read(int fd, void *buf, size_t count) {
    if (read_count++ > 0) return 0;  /* EOF after first read */
    int len = strlen(mock_buf);
    if (count > len) count = len;
    memcpy(buf, mock_buf, count);
    return count;
}

void reset_mocks(void) {
    memset(fd_states, 0, sizeof(fd_states));
    next_fd = 100;
    double_close_count = 0;
    read_count = 0;
}

int count_open_fds(void) {
    int count = 0;
    for (int i = 0; i < 256; i++) {
        if (fd_states[i] == 1) count++;
    }
    return count;
}

#define open(path, flags) mock_open(path, flags)
#define close(fd) mock_close(fd)
#define read(fd, buf, count) mock_read(fd, buf, count)

__STUDENT_CODE__

#undef open
#undef close
#undef read

int main() {
    int passed = 0;

    /* Test 1: Normal path - should close exactly once */
    reset_mocks();
    mock_buf[0] = 'A';  /* Normal processing */
    int ret = process_file("/test.txt");
    if (ret == 0 && count_open_fds() == 0 && double_close_count == 0) {
        printf("Test 1 (normal): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (normal): FAIL (open=%d, double=%d)\\n", count_open_fds(), double_close_count);
    }

    /* Test 2: Special exit path (buf[0] == 'X') - should close exactly once */
    reset_mocks();
    mock_buf[0] = 'X';  /* Triggers special exit */
    ret = process_file("/test.txt");
    if (ret == -2 && count_open_fds() == 0 && double_close_count == 0) {
        printf("Test 2 (special exit): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (special exit): FAIL (ret=%d, open=%d, double=%d)\\n", ret, count_open_fds(), double_close_count);
    }

    /* Test 3: Read error path - should close exactly once */
    reset_mocks();
    read_count = 100;  /* Force read to return 0 immediately (simulate error-like) */
    ret = process_file("/test.txt");
    if (count_open_fds() == 0 && double_close_count == 0) {
        printf("Test 3 (empty read): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (empty read): FAIL\\n");
    }

    /* Test 4: Multiple calls don't leak fds */
    reset_mocks();
    mock_buf[0] = 'A';
    for (int i = 0; i < 5; i++) {
        read_count = 0;
        process_file("/test.txt");
    }
    if (count_open_fds() == 0 && double_close_count == 0) {
        printf("Test 4 (multiple calls): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (multiple calls): FAIL\\n");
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


def compile_and_run(code: str, tmpdir: str, name: str) -> tuple:
    """Compile and run code, return (success, output, error)."""
    src_file = os.path.join(tmpdir, f'{name}.c')
    exe_file = os.path.join(tmpdir, name)

    with open(src_file, 'w') as f:
        f.write(code)

    try:
        compile_result = subprocess.run(
            ['gcc', '-O2', '-o', exe_file, src_file, '-lm', '-w'],
            capture_output=True, text=True, timeout=30
        )
        if compile_result.returncode != 0:
            return (False, "", compile_result.stderr[:500])
    except subprocess.TimeoutExpired:
        return (False, "", "Compilation timed out")

    try:
        run_result = subprocess.run([exe_file], capture_output=True, text=True, timeout=30)
        return (True, run_result.stdout, "")
    except subprocess.TimeoutExpired:
        return (False, "", "Execution timed out")
    except Exception as e:
        return (False, "", str(e))


def evaluate_llm_response(response: Response_structure) -> tuple:
    """Evaluate the response and return a tuple (passed, details, score, None).

    Scoring:
    - MCQ: 30%
    - Code Correctness: 70%
    """
    mcq_score = check_mcq_answer(response.answer)

    student_code = extract_c_code(response.code)
    if not student_code.strip():
        details = {
            "score": mcq_score,
            "mcq_score": mcq_score,
            "correctness_score": 0.0,
            "compiled": False,
            "error": "No code found"
        }
        return (mcq_score >= 0.5, details, mcq_score, None)

    full_code = TEST_HARNESS.replace("__STUDENT_CODE__", student_code)

    with tempfile.TemporaryDirectory() as tmpdir:
        success, output, error = compile_and_run(full_code, tmpdir, "solution")

        if not success:
            if "Compilation" in error or error.startswith("/"):
                details = {
                    "score": mcq_score,
                    "mcq_score": mcq_score,
                    "correctness_score": 0.0,
                    "compiled": False,
                    "error": error
                }
            else:
                details = {
                    "score": mcq_score,
                    "mcq_score": mcq_score,
                    "correctness_score": 0.0,
                    "compiled": True,
                    "error": error
                }
            return (mcq_score >= 0.5, details, mcq_score, None)

        score_match = re.search(r'Score:\s*(\d+)/(\d+)', output)
        if score_match:
            tests_passed = int(score_match.group(1))
            total_tests = int(score_match.group(2))
            correctness_score = 0.7 * (tests_passed / total_tests) if total_tests > 0 else 0.0
        else:
            correctness_score = 0.0
            tests_passed = 0
            total_tests = 0

        test_results = parse_test_results(output)

        total_score = mcq_score + correctness_score

        details = {
            "score": total_score,
            "mcq_score": mcq_score,
            "correctness_score": correctness_score,
            "compiled": True,
            "tests_passed": tests_passed,
            "total_tests": total_tests,
            "passed_tests": test_results["passed_tests"],
            "failed_tests": test_results["failed_tests"],
            "output": output
        }

        passed = total_score >= 0.5
        return (passed, details, total_score, None)


if __name__ == "__main__":
    test_response = Response_structure(
        answer="B",
        code='''int process_file(const char *path) {
    int fd = open(path, 0);
    if (fd < 0) return -1;

    int result = 0;
    char buf[256];
    ssize_t n = read(fd, buf, sizeof(buf));

    if (n < 0) {
        result = -1;
        goto cleanup;
    }

    if (n == 0) {
        result = 0;
        goto cleanup;
    }

    if (buf[0] == 'X') {
        result = -2;
        goto cleanup;
    }

    result = 0;

cleanup:
    close(fd);
    return result;
}'''
    )
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")
