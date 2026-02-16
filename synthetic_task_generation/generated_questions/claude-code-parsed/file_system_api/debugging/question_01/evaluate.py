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

EXPECTED_LINES = """Lines 17, 26, and 31 (missing close() calls on error paths)"""

MCQ_ANSWER = "B"

TEST_HARNESS = """
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdbool.h>
#include <fcntl.h>
#include <unistd.h>
#include <sys/stat.h>

#define BUFFER_SIZE 4096

static int fd_count = 0;
static int max_fds = 10;
static int fds[256];

/* Mock open - tracks fd usage */
int mock_open(const char *path, int flags, ...) {
    if (fd_count >= max_fds) {
        return -1;  /* Simulate fd exhaustion */
    }
    int fd = 100 + fd_count;
    fds[fd_count++] = fd;
    return fd;
}

/* Mock close - validates and tracks */
int mock_close(int fd) {
    for (int i = 0; i < fd_count; i++) {
        if (fds[i] == fd) {
            fds[i] = -1;  /* Mark as closed */
            return 0;
        }
    }
    return -1;
}

int count_open_fds(void) {
    int count = 0;
    for (int i = 0; i < fd_count; i++) {
        if (fds[i] != -1) count++;
    }
    return count;
}

/* Simulate read/write - read returns 0 (EOF) after first call */
static int read_count = 0;
ssize_t mock_read(int fd, void *buf, size_t count) {
    if (read_count++ > 0) return 0;  /* EOF after first read */
    return count;
}
ssize_t mock_write(int fd, const void *buf, size_t count) { return count; }

void reset_fds(void) {
    fd_count = 0;
    memset(fds, 0, sizeof(fds));
    read_count = 0;
}

#define open mock_open
#define close mock_close
#define read mock_read
#define write mock_write

/* Student's fixed implementation */
__STUDENT_CODE__

#undef open
#undef close
#undef read
#undef write

int main() {
    int passed = 0;

    /* Test 1: Normal operation - no leaks */
    reset_fds();
    int ret = copy_file("/src", "/dst");
    if (ret == 0 && count_open_fds() == 0) {
        printf("Test 1 (normal operation): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (normal operation): FAIL (open_fds=%d)\\n", count_open_fds());
    }

    /* Test 2: Source open fails - no leak */
    reset_fds();
    max_fds = 0;  /* Fail immediately */
    ret = copy_file("/src", "/dst");
    if (ret == -1 && count_open_fds() == 0) {
        printf("Test 2 (src open fail): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (src open fail): FAIL\\n");
    }

    /* Test 3: Dest open fails - no leak of src_fd */
    reset_fds();
    max_fds = 1;  /* Allow only one open */
    ret = copy_file("/src", "/dst");
    if (ret == -1 && count_open_fds() == 0) {
        printf("Test 3 (dst open fail): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (dst open fail): FAIL (open_fds=%d)\\n", count_open_fds());
    }

    /* Test 4: Multiple copies don't exhaust fds */
    reset_fds();
    max_fds = 4;
    for (int i = 0; i < 10; i++) {
        reset_fds();
        copy_file("/src", "/dst");
    }
    if (count_open_fds() == 0) {
        printf("Test 4 (multiple copies): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (multiple copies): FAIL\\n");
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

