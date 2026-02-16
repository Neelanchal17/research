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
#define BLOCKS_PER_TRACK 32
#define SECTORS_PER_BLOCK 8
#define ROTOR_ADVANCE 2

struct track_allocator {
    uint32_t track_bitmap;
    int next_optimal;
    int free_count;
};

__STUDENT_CODE__

int main() {
    struct track_allocator ta;
    int passed = 0;

    track_init(&ta);

    /* Test 1: Initial state */
    if (ta.free_count == BLOCKS_PER_TRACK && ta.track_bitmap == 0) {
        printf("Test 1 (init): PASS\\n"); passed++;
    } else { printf("Test 1 (init): FAIL\\n"); }

    /* Test 2: Sequential alloc accounts for rotation */
    int b1 = track_alloc_sequential(&ta);
    int b2 = track_alloc_sequential(&ta);
    int expected = track_optimal_next(b1);
    if (b2 == expected || (b2 - b1 + BLOCKS_PER_TRACK) % BLOCKS_PER_TRACK > 0) {
        printf("Test 2 (rotation skip): PASS\\n"); passed++;
    } else { printf("Test 2 (rotation skip): FAIL\\n"); }

    /* Test 3: Optimal next calculation */
    int next = track_optimal_next(5);
    /* After reading block 5, disk rotates, optimal is not 6 */
    if (next != 6) {
        printf("Test 3 (optimal calc): PASS\\n"); passed++;
    } else { printf("Test 3 (optimal calc): FAIL\\n"); }

    /* Test 4: Fallback when optimal taken */
    track_init(&ta);
    track_alloc_sequential(&ta);  /* Take block 0 */
    int optimal = track_optimal_next(0);
    ta.track_bitmap |= (1 << optimal);  /* Mark optimal as used */
    ta.free_count--;
    int fallback = track_alloc_sequential(&ta);
    if (fallback != optimal && fallback >= 0) {
        printf("Test 4 (fallback): PASS\\n"); passed++;
    } else { printf("Test 4 (fallback): FAIL\\n"); }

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
