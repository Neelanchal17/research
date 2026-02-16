#!/usr/bin/env python3
"""
Evaluation script for: Journal Block Checksum Validation
Compiles and runs the student's C code with the test harness.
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

#define BLOCK_SIZE 4096

typedef struct {
    uint8_t data[BLOCK_SIZE];
    size_t data_len;
    uint32_t stored_checksum;
} JournalBlock;

'''

TEST_HARNESS = '''
int main() {
    int passed = 0, total = 3;
    printf("Test 1: Valid checksum verification... ");
    { JournalBlock b; journal_block_init(&b); uint8_t d[100]; memset(d, 'A', 100); journal_block_set_data(&b, d, 100); journal_block_set_checksum(&b); if (journal_block_verify_checksum(&b)) { printf("PASS\\n"); passed++; } else printf("FAIL\\n"); }
    printf("Test 2: Corruption detection... ");
    { JournalBlock b; journal_block_init(&b); uint8_t d[100]; memset(d, 'B', 100); journal_block_set_data(&b, d, 100); journal_block_set_checksum(&b); journal_block_corrupt_byte(&b, 50); if (!journal_block_verify_checksum(&b)) { printf("PASS\\n"); passed++; } else printf("FAIL\\n"); }
    printf("Test 3: Different data different checksums... ");
    { JournalBlock b; journal_block_init(&b); uint8_t d1[100], d2[100]; memset(d1, 'C', 100); memset(d2, 'D', 100); journal_block_set_data(&b, d1, 100); uint32_t c1 = journal_block_calculate_checksum(&b); journal_block_set_data(&b, d2, 100); uint32_t c2 = journal_block_calculate_checksum(&b); if (c1 != c2) { printf("PASS\\n"); passed++; } else printf("FAIL\\n"); }
    printf("\\nScore: %d/%d\\n", passed, total);
    return 0;
}
'''

def extract_c_code(response: str) -> str:
    """Extract C code from markdown code blocks or raw text."""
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
    """Evaluate the student's C code implementation."""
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
