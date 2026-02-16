#!/usr/bin/env python3
"""Evaluation script for: File Descriptor Leak Bug"""
import subprocess
import tempfile
import re
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from output_structure import Response_structure

HEADER_CODE = '''
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <fcntl.h>
#include <unistd.h>
#include <sys/stat.h>
#include <errno.h>

int open_count = 0;
int close_count = 0;

/* Instrumented open/close to track FD leaks */
int tracked_open(const char *path, int flags, ...) {
    open_count++;
    return open(path, flags, 0644);
}

int tracked_close(int fd) {
    close_count++;
    return close(fd);
}

#define open tracked_open
#define close tracked_close
'''

TEST_HARNESS = '''
int main() {
    int passed = 0, total = 3;
    char src_path[] = "/tmp/test_src_XXXXXX";
    char dst_path[] = "/tmp/test_dst_XXXXXX";

    printf("Test 1: Successful copy closes FDs... ");
    {
        int fd = mkstemp(src_path);
        write(fd, "test", 4);
        tracked_close(fd);
        open_count = 0; close_count = 0;
        int ret = copy_file(src_path, dst_path);
        if (ret == 0 && open_count == close_count) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL (opens=%d, closes=%d)\\n", open_count, close_count);
        unlink(dst_path);
        unlink(src_path);
    }

    printf("Test 2: Error path cleans up... ");
    {
        open_count = 0; close_count = 0;
        int ret = copy_file("/nonexistent/src", dst_path);
        if (ret < 0 && open_count == close_count) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL (leak detected)\\n");
    }

    printf("Test 3: Dst open fail cleans src_fd... ");
    {
        int fd = mkstemp(src_path);
        write(fd, "test", 4);
        tracked_close(fd);
        open_count = 0; close_count = 0;
        int ret = copy_file(src_path, "/readonly/dst");
        /* Should have same opens as closes */
        if (open_count == close_count) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL (src_fd leaked)\\n");
        unlink(src_path);
    }

    printf("\\nScore: %d/%d\\n", passed, total);
    return 0;
}
'''


MCQ_ANSWER = "B"

def extract_c_code(response: str) -> str:
    pattern = r'```c\\s*(.*?)```'
    matches = re.findall(pattern, response, re.DOTALL)
    if matches:
        return '\\n'.join(matches)
    pattern = r'```\\s*(.*?)```'
    matches = re.findall(pattern, response, re.DOTALL)
    if matches:
        return '\\n'.join(matches)
    return response

def check_mcq_answer(response: str) -> bool:
    return bool(re.search(r'\\b' + MCQ_ANSWER + r'\\b', response.upper()))

def evaluate_llm_response(response: Response_structure):
    response_str = f"{response.answer}\\n{response.code}"
    results = {"mcq_correct": check_mcq_answer(response_str)}

    student_code = extract_c_code(response_str)
    if not student_code.strip():
        _score = 0.5 if results["mcq_correct"] else 0.0
        return (_score >= 0.5, {"score": _score, "compiled": False}, _score, None)

    full_code = HEADER_CODE + '\\n' + student_code + '\\n' + TEST_HARNESS

    with tempfile.TemporaryDirectory() as tmpdir:
        src_file = os.path.join(tmpdir, 'solution.c')
        exe_file = os.path.join(tmpdir, 'solution')

        with open(src_file, 'w') as f:
            f.write(full_code)

        compile_result = subprocess.run(
            ['gcc', '-o', exe_file, src_file],
            capture_output=True, text=True, timeout=30
        )

        if compile_result.returncode != 0:
            _score = 0.5 if results["mcq_correct"] else 0.0
            return (_score >= 0.5, {"score": _score, "compiled": False,
                    "error": compile_result.stderr}, _score, None)

        try:
            run_result = subprocess.run([exe_file], capture_output=True, text=True, timeout=30)
            output = run_result.stdout
            score_match = re.search(r'Score:\\s*(\\d+)/(\\d+)', output)
            if score_match:
                code_passed = int(score_match.group(1))
                code_total = int(score_match.group(2))
                code_score = code_passed / code_total
                final_score = (0.5 if results["mcq_correct"] else 0.0) + (0.5 * code_score)
                return (final_score >= 0.5, {"score": final_score,
                        "code_passed": code_passed, "code_total": code_total,
                        "compiled": True, "output": output}, final_score, None)
        except subprocess.TimeoutExpired:
            _score = 0.5 if results["mcq_correct"] else 0.0
            return (_score >= 0.5, {"score": _score, "error": "Timeout"}, _score, None)

    return (False, {"score": 0.0}, 0.0, None)