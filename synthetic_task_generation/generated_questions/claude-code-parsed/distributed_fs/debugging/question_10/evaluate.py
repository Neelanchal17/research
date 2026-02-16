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
#include <time.h>

typedef uint8_t u8;
typedef uint16_t u16;
typedef uint32_t u32;
typedef uint64_t u64;
typedef int8_t s8;
typedef int16_t s16;
typedef int32_t s32;
typedef int64_t s64;

typedef struct {
    uint64_t offset;
    uint64_t length;
    char *data;
} write_request_t;

typedef struct {
    uint64_t current_size;
    char *content;
    uint64_t capacity;
} file_t;

int process_write(file_t *file, write_request_t *req) {
    uint64_t offset = req->offset;
    // Handle append mode (UINT64_MAX means append)
    if (offset == UINT64_MAX) {
        offset = file->current_size;
    }

    uint64_t end_offset = offset + req->length;

    // Ensure capacity
    if (end_offset > file->capacity) {
        file->content = realloc(file->content, end_offset);
        file->capacity = end_offset;
    }

    // Write data
    memcpy(file->content + offset, req->data, req->length);

    // Update file size
    if (end_offset > file->current_size) {
        file->current_size = end_offset;
    }

    return 0;
}

// Pre-allocated duplicate cache storage
typedef struct {
    uint64_t xid;
    uint64_t timestamp;
} op_record_t;

typedef struct {
    op_record_t *records;
    int count;
    int capacity;
} duplicate_cache_t;

static op_record_t dup_cache_storage[100];
duplicate_cache_t dup_cache = {.records = dup_cache_storage, .count = 0, .capacity = 100};

"""

TEST_HARNESS = """

int main() {
    int passed = 0;
    char data[] = "hello";

    /* Setup file */
    file_t file;
    file.content = malloc(256);
    file.capacity = 256;
    file.current_size = 0;
    memset(file.content, 0, 256);

    /* Test 1: Normal write */
    write_request_t req1 = {.offset = 0, .length = 5, .data = data};
    int ret = handle_write_rpc(&file, &req1, 1);
    if (ret == 0 && file.current_size == 5 && memcmp(file.content, "hello", 5) == 0) {
        printf("Test 1 (normal write): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (normal write): FAIL\\n");
    }

    /* Test 2: Duplicate detection - same xid should not apply again */
    uint64_t size_before = file.current_size;
    ret = handle_write_rpc(&file, &req1, 1);  // Same xid=1
    if (ret == 0 && file.current_size == size_before) {
        printf("Test 2 (duplicate detect): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (duplicate detect): FAIL (size=%lu)\\n", file.current_size);
    }

    /* Test 3: New xid - should apply */
    write_request_t req3 = {.offset = 5, .length = 5, .data = data};
    ret = handle_write_rpc(&file, &req3, 2);
    if (ret == 0 && file.current_size == 10) {
        printf("Test 3 (new xid write): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (new xid write): FAIL\\n");
    }

    /* Test 4: Append mode with explicit offset conversion */
    write_request_t req4 = {.offset = UINT64_MAX, .length = 5, .data = data};
    size_before = file.current_size;
    ret = handle_write_rpc(&file, &req4, 3);
    if (ret == 0 && file.current_size == size_before + 5) {
        printf("Test 4 (append mode): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (append mode): FAIL\\n");
    }

    free(file.content);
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
