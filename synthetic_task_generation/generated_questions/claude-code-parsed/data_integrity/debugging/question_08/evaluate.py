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


#define MERKLE_FANOUT 4
struct merkle_node {
    u32 hash;
    int level;
    struct merkle_node *children[MERKLE_FANOUT];
};

"""

TEST_HARNESS = """

u32 hash_combine(u32 a, u32 b) {
    return a ^ (b + 0x9e3779b9 + (a << 6) + (a >> 2));
}

int main() {
    int passed = 0;

    /* Test 1: Leaf hash computation */
    u8 data[] = "test data";
    u32 leaf_hash = compute_leaf_hash(data, sizeof(data) - 1);
    if (leaf_hash != 0) {
        printf("Test 1 (leaf hash): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (leaf hash): FAIL\\n");
    }

    /* Test 2: Internal node hash */
    struct merkle_node children[2] = {{.hash = 0x1234}, {.hash = 0x5678}};
    struct merkle_node *ptrs[4] = {&children[0], &children[1], NULL, NULL};
    struct merkle_node parent = {.level = 1};
    memcpy(parent.children, ptrs, sizeof(ptrs));
    compute_internal_hash(&parent);
    if (parent.hash != 0) {
        printf("Test 2 (internal hash): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (internal hash): FAIL\\n");
    }

    /* Test 3: Verify valid tree */
    struct merkle_node leaf1 = {.hash = 0xABCD, .level = 0};
    struct merkle_node leaf2 = {.hash = 0xEF01, .level = 0};
    struct merkle_node *leaf_ptrs[4] = {&leaf1, &leaf2, NULL, NULL};
    struct merkle_node root = {.level = 1};
    memcpy(root.children, leaf_ptrs, sizeof(leaf_ptrs));
    compute_internal_hash(&root);
    if (verify_merkle_node(&root)) {
        printf("Test 3 (verify tree): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (verify tree): FAIL\\n");
    }

    /* Test 4: Detect tampering */
    root.children[0]->hash = 0xBAD;
    if (!verify_merkle_node(&root)) {
        printf("Test 4 (detect tamper): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (detect tamper): FAIL\\n");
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
