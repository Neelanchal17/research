#!/usr/bin/env python3
"""
Evaluation script for debugging question 11: Block Allocation Off-by-One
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
#include <stdint.h>

#define NUM_BLOCKS 1024

typedef struct block_alloc {
    uint8_t bitmap[NUM_BLOCKS / 8];
    int free_count;
} block_alloc_t;

/* Student code */
__STUDENT_CODE__

int main() {
    int passed = 0;
    block_alloc_t alloc;

    /* Test 1: Basic allocation and free */
    alloc_init(&alloc);
    int b1 = alloc_block(&alloc);
    int b2 = alloc_block(&alloc);
    if (b1 >= 0 && b2 >= 0 && b1 != b2 && alloc.free_count == NUM_BLOCKS - 2) {
        printf("Test 1 (basic alloc): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (basic alloc): FAIL\\n");
    }

    /* Test 2: Free block with bounds check - negative block */
    alloc_init(&alloc);
    int initial_free = alloc.free_count;
    free_block(&alloc, -1);  /* Should be rejected */
    if (alloc.free_count == initial_free) {
        printf("Test 2 (negative block): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (negative block): FAIL\\n");
    }

    /* Test 3: Free block with bounds check - block >= NUM_BLOCKS */
    alloc_init(&alloc);
    initial_free = alloc.free_count;
    free_block(&alloc, NUM_BLOCKS);  /* Should be rejected */
    free_block(&alloc, NUM_BLOCKS + 100);  /* Should be rejected */
    if (alloc.free_count == initial_free) {
        printf("Test 3 (out of bounds): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (out of bounds): FAIL\\n");
    }

    /* Test 4: Free already-free block should not increase count */
    alloc_init(&alloc);
    int b = alloc_block(&alloc);  /* Allocate one */
    initial_free = alloc.free_count;
    free_block(&alloc, b);  /* Free it */
    if (alloc.free_count == initial_free + 1) {
        int after_first_free = alloc.free_count;
        free_block(&alloc, b);  /* Double free - should not increase count */
        if (alloc.free_count == after_first_free) {
            printf("Test 4 (double free): PASS\\n");
            passed++;
        } else {
            printf("Test 4 (double free): FAIL (count increased on double free)\\n");
        }
    } else {
        printf("Test 4 (double free): FAIL (first free failed)\\n");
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
        code='''void alloc_init(block_alloc_t *a) {
    memset(a->bitmap, 0, sizeof(a->bitmap));
    a->free_count = NUM_BLOCKS;
}

int alloc_block(block_alloc_t *a) {
    for (int i = 0; i < NUM_BLOCKS; i++) {
        int byte = i / 8;
        int bit = i % 8;
        if ((a->bitmap[byte] & (1 << bit)) == 0) {
            a->bitmap[byte] |= (1 << bit);
            a->free_count--;
            return i;
        }
    }
    return -1;
}

void free_block(block_alloc_t *a, int block) {
    /* Bounds check */
    if (block < 0 || block >= NUM_BLOCKS) {
        return;
    }
    int byte = block / 8;
    int bit = block % 8;
    /* Check if block is actually allocated before freeing */
    if ((a->bitmap[byte] & (1 << bit)) != 0) {
        a->bitmap[byte] &= ~(1 << bit);
        a->free_count++;
    }
}'''
    )
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")
