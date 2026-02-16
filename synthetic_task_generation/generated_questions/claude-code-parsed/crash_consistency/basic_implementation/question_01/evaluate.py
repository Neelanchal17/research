#!/usr/bin/env python3
"""
Evaluation script for: Transaction Log Implementation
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

#define MAX_TRANSACTIONS 64
#define MAX_WRITES_PER_TXN 32
#define MAX_DATA_SIZE 256

typedef enum { TXN_ACTIVE, TXN_COMMITTED, TXN_ABORTED } TxnState;

typedef struct {
    int block_id;
    uint8_t data[MAX_DATA_SIZE];
    size_t data_len;
} WriteRecord;

typedef struct {
    int txn_id;
    TxnState state;
    WriteRecord writes[MAX_WRITES_PER_TXN];
    int write_count;
} Transaction;

typedef struct {
    size_t log_size;
    Transaction transactions[MAX_TRANSACTIONS];
    int txn_count;
    int next_txn_id;
} TransactionLog;

'''

TEST_HARNESS = '''
int main() {
    int passed = 0, total = 5;
    printf("Test 1: Basic transaction begin... ");
    { TransactionLog log; txn_log_init(&log, 4096); if (txn_log_begin(&log) >= 0) { printf("PASS\\n"); passed++; } else printf("FAIL\\n"); }
    printf("Test 2: Log write and commit... ");
    { TransactionLog log; txn_log_init(&log, 4096); int t = txn_log_begin(&log); uint8_t d[] = "test"; if (txn_log_write(&log, t, 0, d, 4) && txn_log_commit(&log, t)) { printf("PASS\\n"); passed++; } else printf("FAIL\\n"); }
    printf("Test 3: Get committed writes... ");
    { TransactionLog log; txn_log_init(&log, 4096); int t = txn_log_begin(&log); uint8_t d[] = "test"; txn_log_write(&log, t, 0, d, 4); txn_log_commit(&log, t); WriteRecord w[10]; if (txn_log_get_committed_writes(&log, t, w, 10) == 1) { printf("PASS\\n"); passed++; } else printf("FAIL\\n"); }
    printf("Test 4: Abort discards writes... ");
    { TransactionLog log; txn_log_init(&log, 4096); int t = txn_log_begin(&log); uint8_t d[] = "abort"; txn_log_write(&log, t, 1, d, 5); txn_log_abort(&log, t); WriteRecord w[10]; if (txn_log_get_committed_writes(&log, t, w, 10) <= 0) { printf("PASS\\n"); passed++; } else printf("FAIL\\n"); }
    printf("Test 5: Multiple writes... ");
    { TransactionLog log; txn_log_init(&log, 4096); int t = txn_log_begin(&log); uint8_t d1[] = "a", d2[] = "b"; txn_log_write(&log, t, 2, d1, 1); txn_log_write(&log, t, 3, d2, 1); txn_log_commit(&log, t); WriteRecord w[10]; if (txn_log_get_committed_writes(&log, t, w, 10) == 2) { printf("PASS\\n"); passed++; } else printf("FAIL\\n"); }
    printf("\\nScore: %d/%d\\n", passed, total);
    return 0;
}
'''

def extract_c_code(response: str) -> str:
    """Extract C code from markdown code blocks or raw text."""
    # Try to find code in ```c ... ``` blocks
    pattern = r'```c\s*(.*?)```'
    matches = re.findall(pattern, response, re.DOTALL)
    if matches:
        return '\n'.join(matches)

    # Try to find code in ``` ... ``` blocks
    pattern = r'```\s*(.*?)```'
    matches = re.findall(pattern, response, re.DOTALL)
    if matches:
        return '\n'.join(matches)

    # Return raw response if no code blocks found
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

    # Combine all code
    full_code = HEADER_CODE + '\n' + student_code + '\n' + TEST_HARNESS

    with tempfile.TemporaryDirectory() as tmpdir:
        src_file = os.path.join(tmpdir, 'solution.c')
        exe_file = os.path.join(tmpdir, 'solution')

        # Write source file
        with open(src_file, 'w') as f:
            f.write(full_code)

        # Compile
        compile_result = subprocess.run(
            ['gcc', '-o', exe_file, src_file, '-lm'],
            capture_output=True,
            text=True,
            timeout=30
        )

        if compile_result.returncode != 0:
            score = 0.0
            return (False, {"score": score, "compiled": False, "error": compile_result.stderr}, score, None)

        # Run
        try:
            run_result = subprocess.run(
                [exe_file],
                capture_output=True,
                text=True,
                timeout=30
            )
            output = run_result.stdout

            # Parse score from output
            score_match = re.search(r'Score:\s*(\d+)/(\d+)', output)
            if score_match:
                passed = int(score_match.group(1))
                total = int(score_match.group(2))
                score = passed / total
                return (score >= 0.5, {"score": score, "passed": passed, "total": total, "compiled": True, "output": output}, score, None)
            else:
                score = 0.0
                return (False, {"score": score, "compiled": True, "error": "Could not parse score from output", "output": output}, score, None)
        except subprocess.TimeoutExpired:
            score = 0.0
            return (False, {"score": score, "compiled": True, "error": "Execution timed out"}, score, None)
        except Exception as e:
            score = 0.0
            return (False, {"score": score, "compiled": True, "error": str(e)}, score, None)


if __name__ == "__main__":
    # Test with a sample implementation
    test_code = '''
void txn_log_init(TransactionLog *log, size_t log_size) {
    log->log_size = log_size;
    log->txn_count = 0;
    log->next_txn_id = 0;
}

int txn_log_begin(TransactionLog *log) {
    if (log->txn_count >= MAX_TRANSACTIONS) return -1;
    int idx = log->txn_count++;
    log->transactions[idx].txn_id = log->next_txn_id++;
    log->transactions[idx].state = TXN_ACTIVE;
    log->transactions[idx].write_count = 0;
    return log->transactions[idx].txn_id;
}

static Transaction* find_txn(TransactionLog *log, int txn_id) {
    for (int i = 0; i < log->txn_count; i++) {
        if (log->transactions[i].txn_id == txn_id) return &log->transactions[i];
    }
    return NULL;
}

bool txn_log_write(TransactionLog *log, int txn_id, int block_id, const uint8_t *data, size_t data_len) {
    Transaction *txn = find_txn(log, txn_id);
    if (!txn || txn->state != TXN_ACTIVE || txn->write_count >= MAX_WRITES_PER_TXN) return false;
    WriteRecord *wr = &txn->writes[txn->write_count++];
    wr->block_id = block_id;
    wr->data_len = data_len < MAX_DATA_SIZE ? data_len : MAX_DATA_SIZE;
    memcpy(wr->data, data, wr->data_len);
    return true;
}

bool txn_log_commit(TransactionLog *log, int txn_id) {
    Transaction *txn = find_txn(log, txn_id);
    if (!txn || txn->state != TXN_ACTIVE) return false;
    txn->state = TXN_COMMITTED;
    return true;
}

bool txn_log_abort(TransactionLog *log, int txn_id) {
    Transaction *txn = find_txn(log, txn_id);
    if (!txn || txn->state != TXN_ACTIVE) return false;
    txn->state = TXN_ABORTED;
    return true;
}

int txn_log_get_committed_writes(TransactionLog *log, int txn_id, WriteRecord *out_writes, int max_writes) {
    Transaction *txn = find_txn(log, txn_id);
    if (!txn || txn->state != TXN_COMMITTED) return -1;
    int count = txn->write_count < max_writes ? txn->write_count : max_writes;
    memcpy(out_writes, txn->writes, count * sizeof(WriteRecord));
    return count;
}
'''
    result = evaluate_llm_response(Response_structure(code=test_code))
    print(f"Test result: {result}")
