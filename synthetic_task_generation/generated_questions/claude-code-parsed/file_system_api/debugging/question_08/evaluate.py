#!/usr/bin/env python3
"""
Evaluation script for debugging question 08: Size Truncation Bug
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
#include <stdint.h>
#include <stdbool.h>

#define BLOCK_SIZE 4096

/* Student-defined struct and functions */
__STUDENT_CODE__

int main() {
    int passed = 0;

    /* Test 1: Small file - should work even with buggy code */
    file_info_t info1;
    update_file_size(&info1, 8192);  /* 8KB = 2 blocks */
    if (get_file_blocks(&info1) == 2) {
        printf("Test 1 (small file): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (small file): FAIL (blocks=%d)\\n", (int)get_file_blocks(&info1));
    }

    /* Test 2: File exactly at 32-bit boundary */
    file_info_t info2;
    uint64_t size2 = 4294967296ULL;  /* 4GB exactly */
    update_file_size(&info2, size2);
    int64_t expected2 = (size2 + BLOCK_SIZE - 1) / BLOCK_SIZE;
    int64_t actual2 = get_file_blocks(&info2);
    if (actual2 == expected2) {
        printf("Test 2 (4GB file): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (4GB file): FAIL (expected=%lld, got=%lld)\\n", (long long)expected2, (long long)actual2);
    }

    /* Test 3: Large file (5GB) */
    file_info_t info3;
    uint64_t size3 = 5368709120ULL;  /* 5GB */
    update_file_size(&info3, size3);
    int64_t expected3 = (size3 + BLOCK_SIZE - 1) / BLOCK_SIZE;
    int64_t actual3 = get_file_blocks(&info3);
    if (actual3 == expected3) {
        printf("Test 3 (5GB file): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (5GB file): FAIL (expected=%lld, got=%lld)\\n", (long long)expected3, (long long)actual3);
    }

    /* Test 4: Very large file (1TB) */
    file_info_t info4;
    uint64_t size4 = 1099511627776ULL;  /* 1TB */
    update_file_size(&info4, size4);
    int64_t expected4 = (size4 + BLOCK_SIZE - 1) / BLOCK_SIZE;
    int64_t actual4 = get_file_blocks(&info4);
    if (actual4 == expected4) {
        printf("Test 4 (1TB file): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (1TB file): FAIL (expected=%lld, got=%lld)\\n", (long long)expected4, (long long)actual4);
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
        code='''typedef struct file_info {
    int64_t size;
    int64_t block_count;
} file_info_t;

int64_t get_file_blocks(file_info_t *info) {
    int64_t blocks = (info->size + BLOCK_SIZE - 1) / BLOCK_SIZE;
    return blocks;
}

void update_file_size(file_info_t *info, uint64_t new_size) {
    info->size = new_size;
    info->block_count = get_file_blocks(info);
}'''
    )
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")
