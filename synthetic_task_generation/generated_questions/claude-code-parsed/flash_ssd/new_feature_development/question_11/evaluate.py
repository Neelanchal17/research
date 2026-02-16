#!/usr/bin/env python3
"""
Evaluation script for: Flash SSD New Feature - Question 11
Compiles and runs the student's C code with the test harness.
"""

import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from output_structure import Response_structure

import subprocess
import tempfile
import os
import re

HEADER_CODE = '''
#include <stdio.h>
#include <stdint.h>
#include <stdbool.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>

typedef struct {
    int txn_id;
    int *pages;
    char **data;
    int page_count;
    bool committed;
    bool aborted;
} Transaction;

typedef struct {
    Transaction *transactions;
    char **committed_data;
    int max_atomic_size;
    int num_pages;
    int next_txn_id;
    int max_txns;
} AtomicWriteSupport;
'''

TEST_HARNESS = '''
int main() {
    AtomicWriteSupport aws;
    int passed = 0;

    // Test 1: atomic commit
    aws_init(&aws, 16, 100);
    int txn = aws_begin_txn(&aws);
    aws_add_page(&aws, txn, 0, "A");
    aws_add_page(&aws, txn, 1, "B");
    aws_commit(&aws, txn);

    char *d0 = aws_read(&aws, 0);
    char *d1 = aws_read(&aws, 1);

    if (d0 && d1 && strcmp(d0, "A") == 0 && strcmp(d1, "B") == 0) {
        printf("Test 1 (atomic commit): PASS\\n"); passed++;
    } else {
        printf("Test 1 (atomic commit): FAIL\\n");
    }
    aws_destroy(&aws);

    // Test 2: abort rollback
    aws_init(&aws, 16, 100);
    txn = aws_begin_txn(&aws);
    aws_add_page(&aws, txn, 0, "X");
    aws_abort(&aws, txn);

    if (aws_read(&aws, 0) == NULL) {
        printf("Test 2 (abort rollback): PASS\\n"); passed++;
    } else {
        printf("Test 2 (abort rollback): FAIL\\n");
    }
    aws_destroy(&aws);

    // Test 3: transaction limit
    aws_init(&aws, 4, 100);
    txn = aws_begin_txn(&aws);
    bool ok = true;
    for (int i = 0; i < 5; i++) {
        char data[8];
        snprintf(data, sizeof(data), "d%d", i);
        if (!aws_add_page(&aws, txn, i, data)) ok = false;
    }

    if (!ok) {
        printf("Test 3 (transaction limit): PASS\\n"); passed++;
    } else {
        printf("Test 3 (transaction limit): FAIL\\n");
    }
    aws_destroy(&aws);

    // Test 4: Boundary condition - page boundaries
    aws_init(&aws, 16, 100);
    txn = aws_begin_txn(&aws);
    bool first_page = aws_add_page(&aws, txn, 0, "first");
    bool last_page = aws_add_page(&aws, txn, 99, "last");
    bool invalid_page = aws_add_page(&aws, txn, -1, "invalid");
    bool invalid_page2 = aws_add_page(&aws, txn, 100, "invalid2");
    if (first_page && last_page && !invalid_page && !invalid_page2) {
        printf("Test 4 (page boundaries): PASS\\n"); passed++;
    } else {
        printf("Test 4 (page boundaries): FAIL\\n");
    }
    aws_destroy(&aws);

    // Test 5: Error handling - invalid transaction operations
    aws_init(&aws, 16, 100);
    bool add_invalid = aws_add_page(&aws, -1, 0, "data");
    bool add_invalid2 = aws_add_page(&aws, 999, 0, "data");
    bool commit_invalid = aws_commit(&aws, -1);
    bool abort_invalid = aws_abort(&aws, -1);
    if (!add_invalid && !add_invalid2 && !commit_invalid && !abort_invalid) {
        printf("Test 5 (invalid txn handling): PASS\\n"); passed++;
    } else {
        printf("Test 5 (invalid txn handling): FAIL\\n");
    }
    aws_destroy(&aws);

    // Test 6: Stress test - multiple concurrent transactions
    aws_init(&aws, 8, 100);
    int txn1 = aws_begin_txn(&aws);
    int txn2 = aws_begin_txn(&aws);
    int txn3 = aws_begin_txn(&aws);

    aws_add_page(&aws, txn1, 0, "txn1_p0");
    aws_add_page(&aws, txn2, 1, "txn2_p1");
    aws_add_page(&aws, txn3, 2, "txn3_p2");

    aws_commit(&aws, txn1);
    aws_abort(&aws, txn2);
    aws_commit(&aws, txn3);

    char *r0 = aws_read(&aws, 0);
    char *r1 = aws_read(&aws, 1);
    char *r2 = aws_read(&aws, 2);

    bool stress_ok = (r0 && strcmp(r0, "txn1_p0") == 0) &&
                     (r1 == NULL) &&
                     (r2 && strcmp(r2, "txn3_p2") == 0);
    if (stress_ok) {
        printf("Test 6 (concurrent transactions): PASS\\n"); passed++;
    } else {
        printf("Test 6 (concurrent transactions): FAIL\\n");
    }
    aws_destroy(&aws);

    // Test 7: High load - 50 sequential transactions, each with 8 pages
    aws_init(&aws, 8, 1000);
    bool high_txn_ok = true;
    int successful_txns = 0;
    for (int t = 0; t < 50; t++) {
        int txn = aws_begin_txn(&aws);
        if (txn < 0) {
            continue;  // Transaction slot limit reached
        }
        bool txn_ok = true;
        for (int p = 0; p < 8; p++) {
            char data[64];
            sprintf(data, "txn%d_page%d_data", t, p);
            int page_id = (t * 8 + p) % 1000;
            if (!aws_add_page(&aws, txn, page_id, data)) {
                txn_ok = false;
                break;
            }
        }
        if (txn_ok) {
            aws_commit(&aws, txn);
            successful_txns++;
        } else {
            aws_abort(&aws, txn);
        }
    }
    // Verify some pages have correct data
    char *check1 = aws_read(&aws, 0);  // First page
    if (successful_txns > 30 && check1 != NULL) {
        printf("Test 7 (50 transaction stress): PASS\\n"); passed++;
    } else {
        printf("Test 7 (50 transaction stress): FAIL (txns=%d)\\n", successful_txns);
    }
    aws_destroy(&aws);

    // Test 8: Transaction isolation - overlapping page writes
    aws_init(&aws, 16, 100);
    int iso_txn1 = aws_begin_txn(&aws);
    int iso_txn2 = aws_begin_txn(&aws);

    // Both transactions write to different pages
    aws_add_page(&aws, iso_txn1, 0, "txn1_p0");
    aws_add_page(&aws, iso_txn1, 1, "txn1_p1");
    aws_add_page(&aws, iso_txn2, 2, "txn2_p2");
    aws_add_page(&aws, iso_txn2, 3, "txn2_p3");

    // Commit txn1, abort txn2
    aws_commit(&aws, iso_txn1);
    aws_abort(&aws, iso_txn2);

    // txn1's pages should be committed, txn2's should not exist
    char *iso_r0 = aws_read(&aws, 0);
    char *iso_r1 = aws_read(&aws, 1);
    char *iso_r2 = aws_read(&aws, 2);
    char *iso_r3 = aws_read(&aws, 3);

    bool iso_ok = (iso_r0 && strcmp(iso_r0, "txn1_p0") == 0) &&
                  (iso_r1 && strcmp(iso_r1, "txn1_p1") == 0) &&
                  (iso_r2 == NULL) && (iso_r3 == NULL);
    if (iso_ok) {
        printf("Test 8 (transaction isolation): PASS\\n"); passed++;
    } else {
        printf("Test 8 (transaction isolation): FAIL\\n");
    }
    aws_destroy(&aws);

    // Test 9: Atomic size limit stress - fill to max atomic size
    aws_init(&aws, 64, 500);  // Max 64 pages per transaction
    int big_txn = aws_begin_txn(&aws);
    bool size_limit_ok = true;
    // Add exactly 64 pages
    for (int i = 0; i < 64; i++) {
        char data[32];
        sprintf(data, "big_txn_page_%d", i);
        if (!aws_add_page(&aws, big_txn, i, data)) {
            size_limit_ok = false;
            break;
        }
    }
    // 65th should fail
    bool overflow_fails = !aws_add_page(&aws, big_txn, 64, "overflow");
    aws_commit(&aws, big_txn);
    // Verify all 64 pages committed
    bool all_committed = true;
    for (int i = 0; i < 64; i++) {
        char expected[32];
        sprintf(expected, "big_txn_page_%d", i);
        char *r = aws_read(&aws, i);
        if (!r || strcmp(r, expected) != 0) {
            all_committed = false;
            break;
        }
    }
    if (size_limit_ok && overflow_fails && all_committed) {
        printf("Test 9 (atomic size limit): PASS\\n"); passed++;
    } else {
        printf("Test 9 (atomic size limit): FAIL\\n");
    }
    aws_destroy(&aws);

    printf("Score: %d/9\\n", passed);

    // Performance test
    struct timespec perf_ts_start, perf_ts_end;
        clock_gettime(CLOCK_MONOTONIC, &perf_ts_start);
    for (int iter = 0; iter < 5000; iter++) {
        AtomicWriteSupport perf_aws;
        aws_init(&perf_aws, 8, 100);
        int txn = aws_begin_txn(&perf_aws);
        for (int i = 0; i < 8; i++) {
            aws_add_page(&perf_aws, txn, i, "data");
        }
        aws_commit(&perf_aws, txn);
        for (int i = 0; i < 8; i++) {
            aws_read(&perf_aws, i);
        }
        int txn2 = aws_begin_txn(&perf_aws);
        aws_add_page(&perf_aws, txn2, 0, "abort");
        aws_abort(&perf_aws, txn2);
        aws_destroy(&perf_aws);
    }
    clock_gettime(CLOCK_MONOTONIC, &perf_ts_end);
    double perf_time = (perf_ts_end.tv_sec - perf_ts_start.tv_sec) + (perf_ts_end.tv_nsec - perf_ts_start.tv_nsec) / 1e9;
    printf("PERF_TIME: %f\\n", perf_time);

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
    student_code = extract_c_code(response.code)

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
            _result = {
                "score": 0.0,
                "compiled": False,
                "error": compile_result.stderr
            }
            _score = _result.get("score", 0.0)
            _passed = _score >= 0.7
            return (_passed, _result, _score, None)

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
                _result = {
                    "score": passed / total,
                    "passed": passed,
                    "total": total,
                    "compiled": True,
                    "output": output
                }
                _score = _result.get("score", 0.0)
                _passed = _score >= 0.7
                return (_passed, _result, _score, None)
            else:
                _result = {
                    "score": 0.0,
                    "compiled": True,
                    "error": "Could not parse score from output",
                    "output": output
                }
                _score = _result.get("score", 0.0)
                _passed = _score >= 0.7
                return (_passed, _result, _score, None)
        except subprocess.TimeoutExpired:
            _result = {
                "score": 0.0,
                "compiled": True,
                "error": "Execution timed out"
            }
            _score = _result.get("score", 0.0)
            _passed = _score >= 0.7
            return (_passed, _result, _score, None)
        except Exception as e:
            _result = {
                "score": 0.0,
                "compiled": True,
                "error": str(e)
            }
            _score = _result.get("score", 0.0)
            _passed = _score >= 0.7
            return (_passed, _result, _score, None)


if __name__ == "__main__":
    # Test with a sample implementation
    test_code = '''
    // Sample implementation placeholder
    '''
    result = evaluate(test_code)
    print(f"Test result: {result}")
