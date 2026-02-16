#!/usr/bin/env python3
"""
Evaluation script for: Circular Log Buffer Implementation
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

#define MAX_ENTRY_SIZE 256

typedef struct {
    uint8_t data[MAX_ENTRY_SIZE];
    size_t data_len;
    bool checkpointed;
} LogEntry;

typedef struct {
    int capacity;
    LogEntry *entries;
    int head, tail, count;
} CircularLog;

'''

TEST_HARNESS = '''
int main() {
    int passed = 0, total = 6;
    printf("Test 1: Basic append and read... ");
    { CircularLog log; circular_log_init(&log, 4); int p = circular_log_append(&log, (uint8_t*)"e1", 2); uint8_t buf[256]; size_t len; if (p >= 0 && circular_log_read(&log, p, buf, &len)) { printf("PASS\\n"); passed++; } else printf("FAIL\\n"); circular_log_destroy(&log); }
    printf("Test 2: Second entry... ");
    { CircularLog log; circular_log_init(&log, 4); circular_log_append(&log, (uint8_t*)"a", 1); int p = circular_log_append(&log, (uint8_t*)"b", 1); if (p >= 0) { printf("PASS\\n"); passed++; } else printf("FAIL\\n"); circular_log_destroy(&log); }
    printf("Test 3: Space tracking... ");
    { CircularLog log; circular_log_init(&log, 4); circular_log_append(&log, (uint8_t*)"a", 1); circular_log_append(&log, (uint8_t*)"b", 1); if (circular_log_space_available(&log) == 2) { printf("PASS\\n"); passed++; } else printf("FAIL\\n"); circular_log_destroy(&log); }
    printf("Test 4: Checkpoint frees space... ");
    { CircularLog log; circular_log_init(&log, 4); int p = circular_log_append(&log, (uint8_t*)"a", 1); circular_log_append(&log, (uint8_t*)"b", 1); circular_log_checkpoint(&log, p); if (circular_log_get_active_count(&log) == 1) { printf("PASS\\n"); passed++; } else printf("FAIL\\n"); circular_log_destroy(&log); }
    printf("Test 5: Full detection... ");
    { CircularLog log; circular_log_init(&log, 2); circular_log_append(&log, (uint8_t*)"a", 1); circular_log_append(&log, (uint8_t*)"b", 1); if (circular_log_is_full(&log)) { printf("PASS\\n"); passed++; } else printf("FAIL\\n"); circular_log_destroy(&log); }
    printf("Test 6: Wrap around... ");
    { CircularLog log; circular_log_init(&log, 2); int p = circular_log_append(&log, (uint8_t*)"x", 1); circular_log_append(&log, (uint8_t*)"y", 1); circular_log_checkpoint(&log, p+1); if (circular_log_append(&log, (uint8_t*)"w", 1) >= 0) { printf("PASS\\n"); passed++; } else printf("FAIL\\n"); circular_log_destroy(&log); }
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
