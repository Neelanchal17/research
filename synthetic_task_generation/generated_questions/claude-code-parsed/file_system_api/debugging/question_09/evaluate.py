#!/usr/bin/env python3
"""
Evaluation script for debugging question 09: Missing Null Terminator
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
#include <unistd.h>

#define MAX_NAME 255

/* Mock read - returns data without null terminator */
static char mock_data[256];
static int mock_len = 0;
static int read_called = 0;

ssize_t mock_read(int fd, void *buf, size_t count) {
    read_called++;
    if (mock_len == 0) return 0;  /* EOF */
    int to_read = mock_len < count ? mock_len : count;
    memcpy(buf, mock_data, to_read);
    mock_len = 0;  /* Only one read */
    return to_read;
}

void set_mock_data(const char *data, int len) {
    memcpy(mock_data, data, len);
    mock_len = len;
    read_called = 0;
}

#define read(fd, buf, count) mock_read(fd, buf, count)

__STUDENT_CODE__

#undef read

int main() {
    int passed = 0;
    char name[MAX_NAME + 1];

    /* Test 1: Normal string without newline - must be null terminated */
    set_mock_data("testfile", 8);  /* No null, no newline */
    memset(name, 'X', sizeof(name));
    int ret = read_filename(3, name, MAX_NAME);
    if (ret > 0 && name[ret] == '\\0' && strcmp(name, "testfile") == 0) {
        printf("Test 1 (no newline): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (no newline): FAIL (ret=%d, null_at_ret=%d, name='%s')\\n", ret, name[ret] == '\\0', name);
    }

    /* Test 2: String with newline - must be null terminated after removing newline */
    set_mock_data("myfile\\n", 7);  /* Has newline */
    memset(name, 'X', sizeof(name));
    ret = read_filename(3, name, MAX_NAME);
    if (ret > 0 && strcmp(name, "myfile") == 0) {
        printf("Test 2 (with newline): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (with newline): FAIL\\n");
    }

    /* Test 3: Empty read - returns 0 */
    set_mock_data("", 0);
    memset(name, 'X', sizeof(name));
    ret = read_filename(3, name, MAX_NAME);
    if (ret == 0 && name[0] == '\\0') {
        printf("Test 3 (empty): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (empty): FAIL\\n");
    }

    /* Test 4: Max length read - must leave room for null */
    char long_name[MAX_NAME];
    memset(long_name, 'A', MAX_NAME - 1);
    long_name[MAX_NAME - 1] = '\\0';
    set_mock_data(long_name, MAX_NAME - 1);
    memset(name, 'X', sizeof(name));
    ret = read_filename(3, name, MAX_NAME);
    /* Should read up to MAX_NAME-1 to leave room for null */
    if (ret > 0 && strlen(name) < MAX_NAME && name[strlen(name)] == '\\0') {
        printf("Test 4 (max length): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (max length): FAIL\\n");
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
    line_score = check_mcq_answer(response.answer)

    student_code = extract_c_code(response.code)
    if not student_code.strip():
        score = line_score
        return (score >= 0.5, {"score": score, "line_score": line_score, "compiled": False, "error": "No code found"}, score, None)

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
            score = line_score
            return (score >= 0.5, {"score": score, "line_score": line_score, "compiled": False, "error": "Compilation timed out"}, score, None)

        if compile_result.returncode != 0:
            score = line_score + 0.2
            return (score >= 0.5, {"score": score, "line_score": line_score, "compiled": False, "error": compile_result.stderr[:500]}, score, None)

        try:
            run_result = subprocess.run([exe_file], capture_output=True, text=True, timeout=30)
            output = run_result.stdout

            score_match = re.search(r'Score:\s*(\d+)/(\d+)', output)
            if score_match:
                tests_passed = int(score_match.group(1))
                total = int(score_match.group(2))
                code_score = 0.2 + 0.5 * (tests_passed / total) if total > 0 else 0.2
                score = line_score + code_score
                return (score >= 0.5, {"score": score, "line_score": line_score, "compiled": True, "passed": tests_passed, "total": total, "output": output}, score, None)

            score = line_score + 0.2
            return (score >= 0.5, {"score": score, "line_score": line_score, "compiled": True, "error": "Could not parse score", "output": output}, score, None)
        except subprocess.TimeoutExpired:
            score = line_score + 0.2
            return (score >= 0.5, {"score": score, "line_score": line_score, "compiled": True, "error": "Execution timed out"}, score, None)
        except Exception as e:
            score = line_score + 0.2
            return (score >= 0.5, {"score": score, "line_score": line_score, "compiled": True, "error": str(e)}, score, None)


if __name__ == "__main__":
    test_response = Response_structure(
        answer="B",
        code='''int read_filename(int fd, char *name, size_t max_len) {
    if (max_len == 0) return -1;

    ssize_t n = read(fd, name, max_len - 1);  /* Leave room for null */

    if (n < 0) {
        return -1;
    }

    if (n == 0) {
        name[0] = '\\0';
        return 0;
    }

    /* Remove trailing newline if present */
    if (name[n-1] == '\\n') {
        name[n-1] = '\\0';
    } else {
        name[n] = '\\0';  /* Add null terminator */
    }

    return n;
}'''
    )
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")
