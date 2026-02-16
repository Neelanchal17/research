#!/usr/bin/env python3
"""
Evaluation script for: FSCK Bitmap Checker Implementation
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from output_structure import Response_structure

import subprocess
import tempfile
import re

HEADER_CODE = '''
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdbool.h>
#include <stdint.h>

#define MAX_BLOCKS 1024
#define MAX_INODES 256

typedef struct {
    int total_blocks;
    bool bitmap[MAX_BLOCKS];
    int block_usage[MAX_BLOCKS];
    int leak_count;
    int orphan_count;
    int dup_count;
} BitmapChecker;

'''

TEST_HARNESS = '''
int main() {
    int passed = 0, total = 4;
    printf("Test 1: Space leak detection... ");
    { BitmapChecker bc; bitmap_checker_init(&bc, 10); bitmap_checker_set_bitmap(&bc, 0, false); bitmap_checker_mark_in_use(&bc, 0, 1); bitmap_checker_check(&bc); if (bc.leak_count > 0) { printf("PASS\\n"); passed++; } else printf("FAIL\\n"); }
    printf("Test 2: Orphan allocation detection... ");
    { BitmapChecker bc; bitmap_checker_init(&bc, 10); bitmap_checker_set_bitmap(&bc, 0, true); bitmap_checker_check(&bc); if (bc.orphan_count > 0) { printf("PASS\\n"); passed++; } else printf("FAIL\\n"); }
    printf("Test 3: Duplicate reference detection... ");
    { BitmapChecker bc; bitmap_checker_init(&bc, 10); bitmap_checker_set_bitmap(&bc, 0, true); bitmap_checker_mark_in_use(&bc, 0, 1); bitmap_checker_mark_in_use(&bc, 0, 2); bitmap_checker_check(&bc); if (bc.dup_count > 0) { printf("PASS\\n"); passed++; } else printf("FAIL\\n"); }
    printf("Test 4: Consistent state... ");
    { BitmapChecker bc; bitmap_checker_init(&bc, 10); bitmap_checker_set_bitmap(&bc, 0, true); bitmap_checker_set_bitmap(&bc, 1, false); bitmap_checker_mark_in_use(&bc, 0, 1); if (bitmap_checker_check(&bc)) { printf("PASS\\n"); passed++; } else printf("FAIL\\n"); }
    printf("\\nScore: %d/%d\\n", passed, total);
    return 0;
}
'''

def extract_c_code(response: str) -> str:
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
    response_str = response.code
    student_code = extract_c_code(response_str)
    full_code = HEADER_CODE + '\n' + student_code + '\n' + TEST_HARNESS

    with tempfile.TemporaryDirectory() as tmpdir:
        src_file = os.path.join(tmpdir, 'solution.c')
        exe_file = os.path.join(tmpdir, 'solution')

        with open(src_file, 'w') as f:
            f.write(full_code)

        compile_result = subprocess.run(
            ['gcc', '-o', exe_file, src_file, '-lm'],
            capture_output=True, text=True, timeout=30
        )

        if compile_result.returncode != 0:
            score = 0.0
            return (False, {"score": score, "compiled": False, "error": compile_result.stderr}, score, None)

        try:
            run_result = subprocess.run([exe_file], capture_output=True, text=True, timeout=30)
            output = run_result.stdout
            score_match = re.search(r'Score:\s*(\d+)/(\d+)', output)
            if score_match:
                passed = int(score_match.group(1))
                total = int(score_match.group(2))
                score = passed / total
                return (score >= 0.5, {"score": score, "passed": passed, "total": total, "compiled": True, "output": output}, score, None)
            score = 0.0
            return (False, {"score": score, "compiled": True, "error": "Could not parse score", "output": output}, score, None)
        except subprocess.TimeoutExpired:
            score = 0.0
            return (False, {"score": score, "compiled": True, "error": "Execution timed out"}, score, None)
        except Exception as e:
            score = 0.0
            return (False, {"score": score, "compiled": True, "error": str(e)}, score, None)


if __name__ == "__main__":
    test_response = Response_structure(code="")
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")
