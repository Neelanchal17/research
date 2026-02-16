#!/usr/bin/env python3
"""
Evaluation script for: Recovery Replay Order Bug
"""

import subprocess
import tempfile
import re

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from output_structure import Response_structure


HEADER_CODE = '''
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdbool.h>

#define MAX_TXNS 32
#define MAX_WRITES 64

struct write_op {
    int block_id;
    int value;
};

struct transaction {
    int txn_id;
    struct write_op writes[MAX_WRITES];
    int write_count;
    bool committed;
};

struct recovery_state {
    struct transaction txns[MAX_TXNS];
    int txn_count;
    int blocks[256];
};
'''

TEST_HARNESS = '''
int main() {
    int passed = 0, total = 3;

    printf("Test 1: Forward replay order... ");
    {
        struct recovery_state rs;
        recovery_init(&rs);
        recovery_add_txn(&rs, 1, true);
        recovery_add_write(&rs, 1, 0, 10);
        recovery_add_txn(&rs, 2, true);
        recovery_add_write(&rs, 2, 0, 20);
        recovery_replay(&rs);
        if (recovery_get_block(&rs, 0) == 20) { printf("PASS\\n"); passed++; }
        else printf("FAIL (expected 20, got %d)\\n", recovery_get_block(&rs, 0));
    }

    printf("Test 2: Only committed replayed... ");
    {
        struct recovery_state rs;
        recovery_init(&rs);
        recovery_add_txn(&rs, 1, true);
        recovery_add_write(&rs, 1, 0, 10);
        recovery_add_txn(&rs, 2, false);
        recovery_add_write(&rs, 2, 0, 99);
        recovery_replay(&rs);
        if (recovery_get_block(&rs, 0) == 10) { printf("PASS\\n"); passed++; }
        else printf("FAIL\\n");
    }

    printf("Test 3: Multiple blocks... ");
    {
        struct recovery_state rs;
        recovery_init(&rs);
        recovery_add_txn(&rs, 1, true);
        recovery_add_write(&rs, 1, 0, 1);
        recovery_add_write(&rs, 1, 1, 2);
        recovery_replay(&rs);
        if (recovery_get_block(&rs, 0) == 1 && recovery_get_block(&rs, 1) == 2) { printf("PASS\\n"); passed++; }
        else printf("FAIL\\n");
    }

    printf("\\nScore: %d/%d\\n", passed, total);
    return 0;
}
'''

MCQ_ANSWER = "B"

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


def check_mcq_answer(response: str) -> float:
    """Check if MCQ answer is correct."""
    response_upper = response.strip().upper()
    if response_upper.startswith('B') or response_upper == 'B':
        return 0.3
    return 0.0

def evaluate_llm_response(response: Response_structure) -> tuple:
    
    results = {"mcq_correct": False, "code_score": 0.0}

    results["mcq_correct"] = check_mcq_answer(response.answer)

    student_code = extract_c_code(response.code)
    if not student_code.strip():
        _score = 0.5 if results["mcq_correct"] else 0.0
        _passed = _score >= 0.5
        return (_passed, {"score": 0.5 if results["mcq_correct"] else 0.0, "mcq_correct": results["mcq_correct"], "compiled": False, "error": "No code found"}, _score, None)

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
            _score = 0.5 if results["mcq_correct"] else 0.0
            _passed = _score >= 0.5
            return (_passed, {"score": 0.5 if results["mcq_correct"] else 0.0, "mcq_correct": results["mcq_correct"], "compiled": False, "error": compile_result.stderr}, _score, None)

        try:
            run_result = subprocess.run([exe_file], capture_output=True, text=True, timeout=30)
            output = run_result.stdout
            score_match = re.search(r'Score:\s*(\d+)/(\d+)', output)
            if score_match:
                passed = int(score_match.group(1))
                total = int(score_match.group(2))
                code_score = passed / total
                final_score = (0.5 if results["mcq_correct"] else 0.0) + (0.5 * code_score)
                _score = final_score
                _passed = _score >= 0.5
                return (_passed, {"score": final_score, "mcq_correct": results["mcq_correct"], "code_passed": passed, "code_total": total, "compiled": True, "output": output}, _score, None)
            _score = 0.5 if results["mcq_correct"] else 0.0
            _passed = _score >= 0.5
            return (_passed, {"score": 0.5 if results["mcq_correct"] else 0.0, "mcq_correct": results["mcq_correct"], "compiled": True, "error": "Could not parse score", "output": output}, _score, None)
        except subprocess.TimeoutExpired:
            _score = 0.5 if results["mcq_correct"] else 0.0
            _passed = _score >= 0.5
            return (_passed, {"score": 0.5 if results["mcq_correct"] else 0.0, "mcq_correct": results["mcq_correct"], "compiled": True, "error": "Execution timed out"}, _score, None)
        except Exception as e:
            _score = 0.5 if results["mcq_correct"] else 0.0
            _passed = _score >= 0.5
            return (_passed, {"score": 0.5 if results["mcq_correct"] else 0.0, "mcq_correct": results["mcq_correct"], "compiled": True, "error": str(e)}, _score, None)


if __name__ == "__main__":
    test_response = "B"
    result = evaluate(test_response)
    print(f"Test result: {result}")
