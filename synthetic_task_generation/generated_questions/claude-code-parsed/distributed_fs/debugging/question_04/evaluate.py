#!/usr/bin/env python3
"""
Evaluation script for debugging question.
Compiles and runs student code with test harness.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from output_structure import Response_structure

import subprocess
import tempfile
import re

MCQ_ANSWER = "B"

HEADER_CODE = """
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
#include <stdbool.h>

typedef uint8_t u8;
typedef uint16_t u16;
typedef uint32_t u32;
typedef uint64_t u64;
typedef int8_t s8;
typedef int16_t s16;
typedef int32_t s32;
typedef int64_t s64;


#define BLOCK_SIZE 64

typedef struct {
    uint64_t file_size;
    uint64_t position;
} file_handle_t;

static char simulated_file[256];
static size_t simulated_file_size = 0;

int rpc_read(uint64_t offset, char *buf, size_t count) {
    if (offset >= simulated_file_size) return 0;
    size_t to_read = count;
    if (offset + to_read > simulated_file_size) {
        to_read = simulated_file_size - offset;
    }
    memcpy(buf, simulated_file + offset, to_read);
    return to_read;
}

void setup_file(const char *data, size_t size) {
    memcpy(simulated_file, data, size);
    simulated_file_size = size;
}

typedef struct {
    char data[BLOCK_SIZE];
    size_t valid_bytes;
} read_buffer_t;

"""

TEST_HARNESS = """

int main() {
    int passed = 0;
    char user_buf[256];

    /* Setup simulated file */
    setup_file("Hello World! This is test data for reading.", 44);

    /* Test 1: Read from start */
    file_handle_t fh1 = {.file_size = 44, .position = 0};
    memset(user_buf, 0, sizeof(user_buf));
    int bytes = read_file(&fh1, user_buf, 5);
    if (bytes == 5 && strncmp(user_buf, "Hello", 5) == 0) {
        printf("Test 1 (read start): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (read start): FAIL (got %d bytes)\\n", bytes);
    }

    /* Test 2: Position updated correctly */
    if (fh1.position == 5) {
        printf("Test 2 (position update): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (position update): FAIL (pos=%lu)\\n", fh1.position);
    }

    /* Test 3: Continue reading */
    memset(user_buf, 0, sizeof(user_buf));
    bytes = read_file(&fh1, user_buf, 6);
    if (bytes == 6 && strncmp(user_buf, " World", 6) == 0) {
        printf("Test 3 (continue read): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (continue read): FAIL\\n");
    }

    /* Test 4: Read to end */
    file_handle_t fh2 = {.file_size = 44, .position = 40};
    memset(user_buf, 0, sizeof(user_buf));
    bytes = read_file(&fh2, user_buf, 10);
    if (bytes == 4) {
        printf("Test 4 (read to end): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (read to end): FAIL (got %d)\\n", bytes);
    }

    printf("Score: %d/4\\n", passed);
    return 0;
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
    """Evaluate the debugging response."""
    results = {"mcq_correct": False, "code_compiled": False}

    # Check MCQ answer (30%)
    mcq_score = check_mcq_answer(response.answer)
    results["mcq_correct"] = mcq_score > 0

    # Check code fix (70%)
    student_code = extract_c_code(response.code)
    if not student_code.strip():
        final_score = mcq_score
        return (final_score >= 0.5, {"score": final_score, **results}, final_score, None)

    full_code = HEADER_CODE + '\n' + student_code + '\n' + TEST_HARNESS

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
            final_score = mcq_score
            return (final_score >= 0.5, {"score": final_score, "error": "Compilation timed out", **results}, final_score, None)

        if compile_result.returncode != 0:
            final_score = mcq_score
            return (final_score >= 0.5, {"score": final_score, "error": compile_result.stderr[:500], **results}, final_score, None)

        results["code_compiled"] = True

        try:
            run_result = subprocess.run([exe_file], capture_output=True, text=True, timeout=30)
            output = run_result.stdout

            score_match = re.search(r'Score:\s*(\d+)/(\d+)', output)
            if score_match:
                passed = int(score_match.group(1))
                total = int(score_match.group(2))
                code_score = (passed / total) * 0.7 if total > 0 else 0.0
                final_score = mcq_score + code_score
                results["tests_passed"] = passed
                results["tests_total"] = total
                results["output"] = output
                return (final_score >= 0.5, {"score": final_score, **results}, final_score, None)

            final_score = mcq_score
            return (final_score >= 0.5, {"score": final_score, "error": "Could not parse score", "output": output, **results}, final_score, None)
        except subprocess.TimeoutExpired:
            final_score = mcq_score
            return (final_score >= 0.5, {"score": final_score, "error": "Execution timed out", **results}, final_score, None)
        except Exception as e:
            final_score = mcq_score
            return (final_score >= 0.5, {"score": final_score, "error": str(e), **results}, final_score, None)


if __name__ == "__main__":
    test_response = Response_structure(answer="B", code="// test")
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")
