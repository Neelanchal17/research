#!/usr/bin/env python3
"""
Evaluation script for: Recovery Manager Implementation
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

#define MAX_LOG_RECORDS 256
#define MAX_DATA_SIZE 256

typedef enum { REC_BEGIN, REC_WRITE, REC_COMMIT, REC_ABORT } RecordType;

typedef struct {
    RecordType type;
    int txn_id;
    int block_id;
    uint8_t data[MAX_DATA_SIZE];
    size_t data_len;
} LogRecord;

typedef struct {
    int block_id;
    uint8_t data[MAX_DATA_SIZE];
    size_t data_len;
} ReplayWrite;

typedef struct {
    LogRecord records[MAX_LOG_RECORDS];
    int record_count;
    int committed_txns[64];
    int committed_count;
    int aborted_txns[64];
    int aborted_count;
} RecoveryManager;

'''

TEST_HARNESS = '''
int main() {
    int passed = 0, total = 5;
    printf("Test 1: Committed transaction replayed... ");
    { RecoveryManager rm; recovery_init(&rm); recovery_add_record(&rm, REC_BEGIN, 1, 0, NULL, 0); recovery_add_record(&rm, REC_WRITE, 1, 0, (uint8_t*)"c", 1); recovery_add_record(&rm, REC_COMMIT, 1, 0, NULL, 0); ReplayWrite w[10]; if (recovery_recover(&rm, w, 10) == 1) { printf("PASS\\n"); passed++; } else printf("FAIL\\n"); }
    printf("Test 2: Committed txn in set... ");
    { RecoveryManager rm; recovery_init(&rm); recovery_add_record(&rm, REC_BEGIN, 1, 0, NULL, 0); recovery_add_record(&rm, REC_COMMIT, 1, 0, NULL, 0); recovery_recover(&rm, NULL, 0); if (recovery_is_committed(&rm, 1)) { printf("PASS\\n"); passed++; } else printf("FAIL\\n"); }
    printf("Test 3: Aborted not replayed... ");
    { RecoveryManager rm; recovery_init(&rm); recovery_add_record(&rm, REC_BEGIN, 2, 0, NULL, 0); recovery_add_record(&rm, REC_WRITE, 2, 1, (uint8_t*)"a", 1); recovery_add_record(&rm, REC_ABORT, 2, 0, NULL, 0); if (recovery_recover(&rm, NULL, 0) == 0) { printf("PASS\\n"); passed++; } else printf("FAIL\\n"); }
    printf("Test 4: Aborted in set... ");
    { RecoveryManager rm; recovery_init(&rm); recovery_add_record(&rm, REC_BEGIN, 2, 0, NULL, 0); recovery_add_record(&rm, REC_ABORT, 2, 0, NULL, 0); recovery_recover(&rm, NULL, 0); if (recovery_is_aborted(&rm, 2)) { printf("PASS\\n"); passed++; } else printf("FAIL\\n"); }
    printf("Test 5: Uncommitted not replayed... ");
    { RecoveryManager rm; recovery_init(&rm); recovery_add_record(&rm, REC_BEGIN, 3, 0, NULL, 0); recovery_add_record(&rm, REC_WRITE, 3, 2, (uint8_t*)"u", 1); if (recovery_recover(&rm, NULL, 0) == 0) { printf("PASS\\n"); passed++; } else printf("FAIL\\n"); }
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
