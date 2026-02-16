#!/usr/bin/env python3
"""
Evaluation script for: Crash Injection Tester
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

#define MAX_BLOCKS 256
#define BLOCK_SIZE 256

typedef enum { OP_WRITE, OP_SYNC, OP_READ } OpType;

typedef struct {
    uint8_t blocks[MAX_BLOCKS][BLOCK_SIZE];
    bool valid[MAX_BLOCKS];
} MockStorage;

typedef struct {
    MockStorage *storage;
    OpType crash_op;
    int crash_count;
    int op_counters[3];
    bool crashed;
    uint8_t pending[MAX_BLOCKS][BLOCK_SIZE];
    bool has_pending[MAX_BLOCKS];
} CrashInjector;

'''

TEST_HARNESS = '''
int main() {
    int passed = 0, total = 4;
    printf("Test 1: Crash after N writes... ");
    { MockStorage s = {0}; CrashInjector ci; crash_injector_init(&ci, &s); crash_injector_set_crash_point(&ci, OP_WRITE, 2); crash_injector_write(&ci, 0, (uint8_t*)"a"); crash_injector_write(&ci, 1, (uint8_t*)"b"); if (crash_injector_has_crashed(&ci)) { printf("PASS\\n"); passed++; } else printf("FAIL\\n"); }
    printf("Test 2: Check persisted... ");
    { MockStorage s = {0}; CrashInjector ci; crash_injector_init(&ci, &s); crash_injector_set_crash_point(&ci, OP_WRITE, 3); uint8_t d[BLOCK_SIZE] = "a"; crash_injector_write(&ci, 0, d); crash_injector_sync(&ci); uint8_t buf[BLOCK_SIZE]; if (crash_injector_get_persisted(&ci, 0, buf) && buf[0] == 'a') { printf("PASS\\n"); passed++; } else printf("FAIL\\n"); }
    printf("Test 3: Reset... ");
    { MockStorage s = {0}; CrashInjector ci; crash_injector_init(&ci, &s); crash_injector_set_crash_point(&ci, OP_WRITE, 1); crash_injector_write(&ci, 0, (uint8_t*)"x"); crash_injector_reset(&ci); if (!crash_injector_has_crashed(&ci)) { printf("PASS\\n"); passed++; } else printf("FAIL\\n"); }
    printf("Test 4: Crash on sync... ");
    { MockStorage s = {0}; CrashInjector ci; crash_injector_init(&ci, &s); crash_injector_set_crash_point(&ci, OP_SYNC, 1); crash_injector_write(&ci, 0, (uint8_t*)"t"); crash_injector_sync(&ci); if (crash_injector_has_crashed(&ci)) { printf("PASS\\n"); passed++; } else printf("FAIL\\n"); }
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
