#!/usr/bin/env python3
"""
Evaluation script for: struct journal Commit Ordering Bug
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

struct journal {
int log_head;
    int log_start;
};

struct transaction {
void *begin_block;
    void *blocks[64];
    int num_blocks;
    void *end_block;
    int *final_addrs;
};

int write_order[100];
int write_count = 0;
int barrier_positions[10];
int barrier_count = 0;

void write_block(int addr, void *data) { write_order[write_count++] = addr; }
void wait_for_completion(void) { barrier_positions[barrier_count++] = write_count; }
'''

TEST_HARNESS = '''
int main() {
    int passed = 0, total = 3;

    printf("Test 1: Barrier before TxE write... ");
    {
        write_count = 0; barrier_count = 0;
        struct journal j = {0, 0};
        struct transaction txn = {0};
        txn.num_blocks = 2;
        int addrs[] = {100, 101};
        txn.final_addrs = addrs;
        journal_commit_transaction(&j, &txn);
        bool has_barrier = false;
        for (int i = 0; i < barrier_count; i++) {
            if (barrier_positions[i] == 3) has_barrier = true;
        }
        if (has_barrier) { printf("PASS\\n"); passed++; }
        else printf("FAIL (no barrier before TxE)\\n");
    }

    printf("Test 2: Barrier before checkpoint... ");
    {
        write_count = 0; barrier_count = 0;
        struct journal j = {0, 0};
        struct transaction txn = {0};
        txn.num_blocks = 2;
        int addrs[] = {100, 101};
        txn.final_addrs = addrs;
        journal_commit_transaction(&j, &txn);
        bool has_barrier = false;
        for (int i = 0; i < barrier_count; i++) {
            if (barrier_positions[i] == 4) has_barrier = true;
        }
        if (has_barrier || barrier_count >= 2) { printf("PASS\\n"); passed++; }
        else printf("FAIL (no barrier before checkpoint)\\n");
    }

    printf("Test 3: Correct write sequence... ");
    {
        write_count = 0; barrier_count = 0;
        struct journal j = {0, 0};
        struct transaction txn = {0};
        txn.num_blocks = 1;
        int addrs[] = {100};
        txn.final_addrs = addrs;
        journal_commit_transaction(&j, &txn);
        if (write_count >= 4) { printf("PASS\\n"); passed++; }
        else printf("FAIL (expected at least 4 writes)\\n");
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

    # Check MCQ answer from answer field
    results["mcq_correct"] = check_mcq_answer(response.answer)

    # Check code implementation from code field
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
                # Combined score: MCQ worth 0.5, code worth 0.5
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
    test_response = Response_structure(
        answer="B",
        code='''
void journal_commit_transaction(struct journal *j, struct transaction *txn) {
    write_block(j->log_head, txn->begin_block);
    for (int i = 0; i < txn->num_blocks; i++) {
        write_block(j->log_head + 1 + i, txn->blocks[i]);
    }
    wait_for_completion();
    write_block(j->log_head + 1 + txn->num_blocks, txn->end_block);
    wait_for_completion();
    for (int i = 0; i < txn->num_blocks; i++) {
        write_block(txn->final_addrs[i], txn->blocks[i]);
    }
}
'''
    )
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")
