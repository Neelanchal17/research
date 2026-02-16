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

EXPECTED_LINES = """Lines 21 and 24 (should limit to_read to count-1 to leave room for null terminator)"""

MCQ_ANSWER = "B"

TEST_HARNESS = """
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdbool.h>
#include <stdint.h>
#include <sys/types.h>

#define BUFFER_SIZE 256

struct file {
uint8_t data[1024];
    size_t size;
    size_t pos;
};

__STUDENT_CODE__

int main() {
    int passed = 0;
    struct file f;
    char buffer[10];
    char guard[10];

    /* Setup file with test data */
    memset(&f, 0, sizeof(f));
    strcpy((char*)f.data, "Hello World!");
    f.size = 12;
    f.pos = 0;

    /* Test 1: Read into exact-size buffer (should not overflow) */
    memset(buffer, 'X', sizeof(buffer));
    memset(guard, 'G', sizeof(guard));
    ssize_t ret = file_read_string(&f, buffer, 10);
    /* Buffer[9] should be '\0', not overflow */
    if (ret == 9 && buffer[9] == '\0' && strlen(buffer) == 9) {
        printf("Test 1 (exact size buffer): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (exact size buffer): FAIL (ret=%zd, len=%zu)\\n", ret, strlen(buffer));
    }

    /* Test 2: Read remaining data */
    f.pos = 0;
    char buf2[20];
    ret = file_read_string(&f, buf2, 20);
    if (ret == 12 && strcmp(buf2, "Hello World!") == 0) {
        printf("Test 2 (read all): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (read all): FAIL\\n");
    }

    /* Test 3: Read at EOF */
    f.pos = f.size;
    ret = file_read_string(&f, buffer, 10);
    if (ret == 0 && buffer[0] == '\0') {
        printf("Test 3 (EOF read): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (EOF read): FAIL\\n");
    }

    /* Test 4: Read with small buffer */
    f.pos = 0;
    char small[5];
    ret = file_read_string(&f, small, 5);
    if (ret == 4 && small[4] == '\0' && strcmp(small, "Hell") == 0) {
        printf("Test 4 (small buffer): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (small buffer): FAIL (ret=%zd, str=%s)\\n", ret, small);
    }

    /* Test 5: Zero-size buffer */
    ret = file_read_string(&f, buffer, 0);
    if (ret == 0) {
        printf("Test 5 (zero size): PASS\\n");
        passed++;
    } else {
        printf("Test 5 (zero size): FAIL\\n");
    }

    printf("Score: %d/5\\n", passed);
    return passed == 5 ? 0 : 1;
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

