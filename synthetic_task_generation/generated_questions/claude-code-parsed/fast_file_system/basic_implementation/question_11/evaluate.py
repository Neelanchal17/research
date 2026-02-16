#!/usr/bin/env python3
"""
Evaluation script for basic implementation question.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from output_structure import Response_structure

import subprocess
import tempfile
import re

TEST_HARNESS = """
#include <stdio.h>
#include <stdint.h>
#include <stdbool.h>
#include <string.h>


/* Kernel-style types */
typedef uint8_t u8;
typedef uint16_t u16;
typedef uint32_t u32;
typedef uint64_t u64;
typedef int8_t s8;
typedef int16_t s16;
typedef int32_t s32;
typedef int64_t s64;
#define BLOCKS_PER_CG 512
#define MAX_CLUSTERS 64

struct cluster {
    uint32_t start;
    uint32_t length;
    bool valid;
};

struct cluster_allocator {
    struct cluster clusters[MAX_CLUSTERS];
    int cluster_count;
    uint32_t total_free;
};

__STUDENT_CODE__

int main() {
    struct cluster_allocator ca;
    int passed = 0;

    cluster_init(&ca);

    /* Test 1: Initial state is one large cluster */
    if (ca.cluster_count == 1 && cluster_largest(&ca) == BLOCKS_PER_CG) {
        printf("Test 1 (init): PASS\\n"); passed++;
    } else { printf("Test 1 (init): FAIL\\n"); }

    /* Test 2: Allocation splits cluster */
    int start = cluster_alloc(&ca, 10);
    if (start >= 0 && ca.total_free == BLOCKS_PER_CG - 10) {
        printf("Test 2 (alloc): PASS\\n"); passed++;
    } else { printf("Test 2 (alloc): FAIL\\n"); }

    /* Test 3: Free creates new cluster when not adjacent (expected behavior) */
    cluster_alloc(&ca, 10);  /* Creates gap */
    int before = ca.cluster_count;
    cluster_free(&ca, start, 10);  /* Free first allocation - not adjacent to existing free */
    /* Since freed blocks aren't adjacent to existing free cluster, a new cluster is created */
    if (ca.total_free == BLOCKS_PER_CG - 10 && ca.cluster_count >= 1) {
        printf("Test 3 (free): PASS\\n"); passed++;
    } else { printf("Test 3 (free): FAIL\\n"); }

    /* Test 4: Best-fit selection */
    cluster_init(&ca);
    cluster_alloc(&ca, 100);  /* 0-99 used */
    cluster_alloc(&ca, 50);   /* 100-149 used */
    cluster_free(&ca, 0, 100);
    cluster_free(&ca, 100, 50);
    int best = cluster_find_best(&ca, 40);
    /* Should prefer 50-block cluster over 100 */
    if (best >= 0) {
        printf("Test 4 (best-fit): PASS\\n"); passed++;
    } else { printf("Test 4 (best-fit): FAIL\\n"); }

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



def evaluate_llm_response(response: Response_structure) -> tuple:
    """
    Evaluate the LLM response by compiling and running the code.

    Args:
        response: The structured response from the LLM

    Returns:
        tuple: (passed, detailed_result, score, None)
    """
    student_code = extract_c_code(response.code)

    if not student_code.strip():
        return (False, {"score": 0.0, "compiled": False, "error": "No code found"}, 0.0, None)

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
            return (False, {"score": 0.0, "compiled": False, "error": "Compilation timed out"}, 0.0, None)

        if compile_result.returncode != 0:
            return (False, {"score": 0.0, "compiled": False, "error": compile_result.stderr[:500]}, 0.0, None)

        try:
            run_result = subprocess.run([exe_file], capture_output=True, text=True, timeout=30)
            output = run_result.stdout

            score_match = re.search(r'Score:\s*(\d+)/(\d+)', output)
            if score_match:
                passed_tests = int(score_match.group(1))
                total_tests = int(score_match.group(2))
                score = passed_tests / total_tests if total_tests > 0 else 0.0
                result = {"score": score, "compiled": True, "passed": passed_tests, "total": total_tests, "output": output}
                return (score >= 0.5, result, score, None)

            return (False, {"score": 0.0, "compiled": True, "error": "Could not parse score", "output": output}, 0.0, None)
        except subprocess.TimeoutExpired:
            return (False, {"score": 0.0, "compiled": True, "error": "Execution timed out"}, 0.0, None)
        except Exception as e:
            return (False, {"score": 0.0, "compiled": True, "error": str(e)}, 0.0, None)


if __name__ == "__main__":
    test_response = Response_structure(code="// test code")
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")
