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
#include <pthread.h>

typedef uint8_t u8;
typedef uint16_t u16;
typedef uint32_t u32;
typedef uint64_t u64;
typedef int8_t s8;
typedef int16_t s16;
typedef int32_t s32;
typedef int64_t s64;

typedef struct {
    uint64_t handle_id;
    uint32_t generation;
    char *path;
    bool valid;
    int refcount;  // Reference count for safe invalidation
} file_handle_t;

typedef struct {
    file_handle_t *handle;
    int operation;
    bool completed;
} pending_op_t;

typedef struct {
    file_handle_t **handles;
    int num_handles;
    int capacity;
    pending_op_t *pending_ops;
    int num_pending;
    pthread_mutex_t lock;
} handle_manager_t;

"""

TEST_HARNESS = """

file_handle_t *create_test_handle(uint64_t id, const char *path) {
    file_handle_t *h = malloc(sizeof(file_handle_t));
    h->handle_id = id;
    h->generation = 1;
    h->path = strdup(path);
    h->valid = true;
    h->refcount = 0;
    return h;
}

int main() {
    int passed = 0;

    /* Setup handle manager */
    file_handle_t *handles_array[10];
    handle_manager_t mgr;
    pthread_mutex_init(&mgr.lock, NULL);
    mgr.handles = handles_array;
    mgr.num_handles = 0;
    mgr.capacity = 10;

    /* Test 1: Do operation on valid handle */
    file_handle_t *h1 = create_test_handle(100, "/file1.txt");
    mgr.handles[mgr.num_handles++] = h1;
    pending_op_t op1 = {.handle = h1, .operation = 1, .completed = false};

    int ret = do_file_operation(&mgr, &op1);
    if (ret == 0) {
        printf("Test 1 (valid handle op): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (valid handle op): FAIL\\n");
    }

    /* Test 2: Invalidate handle */
    file_handle_t *h2 = create_test_handle(200, "/file2.txt");
    mgr.handles[mgr.num_handles++] = h2;
    int count_before = mgr.num_handles;
    invalidate_handle(&mgr, 200);
    if (mgr.num_handles == count_before - 1) {
        printf("Test 2 (invalidate): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (invalidate): FAIL\\n");
    }

    /* Test 3: Operation on invalidated handle returns error */
    file_handle_t *h3 = create_test_handle(300, "/file3.txt");
    mgr.handles[mgr.num_handles++] = h3;
    h3->valid = false;  // Mark as invalid
    pending_op_t op3 = {.handle = h3, .operation = 1, .completed = false};
    ret = do_file_operation(&mgr, &op3);
    if (ret < 0) {
        printf("Test 3 (invalid handle op): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (invalid handle op): FAIL\\n");
    }

    /* Test 4: Handle with refcount not freed during invalidation */
    file_handle_t *h4 = create_test_handle(400, "/file4.txt");
    mgr.handles[mgr.num_handles++] = h4;
    h4->refcount = 1;  // Simulate in-use
    invalidate_handle(&mgr, 400);
    // h4 should still be accessible (not freed) because refcount > 0
    // The fix should not free it
    // We check that valid is false but memory wasn't freed by checking we didn't crash
    if (!h4->valid && h4->refcount == 1) {
        printf("Test 4 (refcount protect): PASS\\n");
        passed++;
        h4->refcount--;
        free(h4->path);
        free(h4);
    } else {
        printf("Test 4 (refcount protect): FAIL\\n");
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
                ['gcc', '-o', exe_file, src_file, '-lm', '-lpthread', '-w'],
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
