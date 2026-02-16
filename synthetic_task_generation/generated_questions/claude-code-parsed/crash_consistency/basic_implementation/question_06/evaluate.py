#!/usr/bin/env python3
"""
Evaluation script for: Transaction Batching Implementation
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

#define MAX_BATCH_SIZE 16
#define MAX_BATCHES 32

typedef struct {
    int batch_id;
    int txn_ids[MAX_BATCH_SIZE];
    int txn_count;
    bool committed;
} Batch;

typedef struct {
    int max_batch_size;
    Batch batches[MAX_BATCHES];
    int batch_count;
    int current_batch;
} TransactionBatcher;

'''

TEST_HARNESS = '''
int main() {
    int passed = 0, total = 5;
    printf("Test 1: Same batch... ");
    { TransactionBatcher b; batcher_init(&b, 3, 100); int b1 = batcher_add_transaction(&b, 1, 0, (uint8_t*)"a", 1); int b2 = batcher_add_transaction(&b, 2, 1, (uint8_t*)"b", 1); if (b1 == b2) { printf("PASS\\n"); passed++; } else printf("FAIL\\n"); }
    printf("Test 2: Batch contains both... ");
    { TransactionBatcher b; batcher_init(&b, 3, 100); int bid = batcher_add_transaction(&b, 1, 0, (uint8_t*)"a", 1); batcher_add_transaction(&b, 2, 1, (uint8_t*)"b", 1); Batch batch; batcher_get_batch(&b, bid, &batch); if (batch.txn_count >= 2) { printf("PASS\\n"); passed++; } else printf("FAIL\\n"); }
    printf("Test 3: Batch commit... ");
    { TransactionBatcher b; batcher_init(&b, 3, 100); int bid = batcher_add_transaction(&b, 1, 0, (uint8_t*)"a", 1); if (batcher_commit_batch(&b, bid)) { printf("PASS\\n"); passed++; } else printf("FAIL\\n"); }
    printf("Test 4: Committed flag... ");
    { TransactionBatcher b; batcher_init(&b, 3, 100); int bid = batcher_add_transaction(&b, 1, 0, (uint8_t*)"a", 1); batcher_commit_batch(&b, bid); Batch batch; batcher_get_batch(&b, bid, &batch); if (batch.committed) { printf("PASS\\n"); passed++; } else printf("FAIL\\n"); }
    printf("Test 5: New batch after full... ");
    { TransactionBatcher b; batcher_init(&b, 2, 100); batcher_add_transaction(&b, 1, 0, (uint8_t*)"a", 1); batcher_add_transaction(&b, 2, 1, (uint8_t*)"b", 1); int b3 = batcher_add_transaction(&b, 3, 2, (uint8_t*)"c", 1); if (b3 != 0) { printf("PASS\\n"); passed++; } else printf("FAIL\\n"); }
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
