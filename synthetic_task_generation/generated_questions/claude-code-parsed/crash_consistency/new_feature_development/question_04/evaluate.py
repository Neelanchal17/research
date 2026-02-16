#!/usr/bin/env python3
"""
Evaluation script for: Redo Logging Recovery Manager
Compiles and runs the student's C code with the test harness.
"""

import subprocess
import tempfile
import re

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from output_structure import Response_structure


def get_reference_code():
    """Load reference code from ref_answer.py"""
    ref_answer_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'ref_answer', 'ref_answer.py')
    import importlib.util
    spec = importlib.util.spec_from_file_location("ref_answer", ref_answer_path)
    ref_module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(ref_module)
    return ref_module.get_reference_answer()


def parse_perf_time(output: str) -> float:
    match = re.search(r'PERF_TIME:\s*([\d.]+)', output)
    if match:
        return float(match.group(1))
    return float('inf')



HEADER_CODE = '''
#include <stdio.h>
#include <time.h>
#include <stdlib.h>
#include <string.h>
#include <stdbool.h>
#include <stdint.h>

#define BLOCK_SIZE 4096
#define MAX_LOG_ENTRIES 512
#define MAX_ACTIVE_TXNS 32

typedef enum {
    LOG_BEGIN,
    LOG_WRITE,
    LOG_COMMIT,
    LOG_ABORT,
    LOG_CHECKPOINT
} LogRecordType;

typedef struct {
    uint64_t lsn;
    LogRecordType type;
    int txn_id;
    int block_id;
    uint8_t after_image[BLOCK_SIZE];
    uint64_t prev_lsn;
} LogRecord;

typedef struct {
    int txn_id;
    bool active;
    uint64_t first_lsn;
    uint64_t last_lsn;
} ActiveTxn;

typedef struct {
    LogRecord log[MAX_LOG_ENTRIES];
    int log_count;
    uint64_t next_lsn;
    ActiveTxn active_txns[MAX_ACTIVE_TXNS];
    int active_count;
    uint64_t last_checkpoint_lsn;
    uint8_t disk[1024][BLOCK_SIZE];
} RedoRecoveryMgr;

void rrm_init(RedoRecoveryMgr *rm);
int rrm_begin_txn(RedoRecoveryMgr *rm);
uint64_t rrm_log_write(RedoRecoveryMgr *rm, int txn_id, int block_id, const uint8_t *after);
bool rrm_commit(RedoRecoveryMgr *rm, int txn_id);
bool rrm_abort(RedoRecoveryMgr *rm, int txn_id);
void rrm_checkpoint(RedoRecoveryMgr *rm);
int rrm_recover(RedoRecoveryMgr *rm);
bool rrm_read_block(RedoRecoveryMgr *rm, int block_id, uint8_t *out);
'''

TEST_HARNESS = '''
int main() {
    int passed = 0, total = 13;

    printf("Test 1: Initialize recovery manager... ");
    {
        RedoRecoveryMgr rm;
        rrm_init(&rm);
        if (rm.log_count == 0 && rm.next_lsn == 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 2: Begin transaction... ");
    {
        RedoRecoveryMgr rm;
        rrm_init(&rm);
        int t1 = rrm_begin_txn(&rm);
        int t2 = rrm_begin_txn(&rm);
        if (t1 >= 0 && t2 > t1) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 3: Log write and commit... ");
    {
        RedoRecoveryMgr rm;
        rrm_init(&rm);
        int t = rrm_begin_txn(&rm);
        uint8_t data[BLOCK_SIZE] = "logged";
        rrm_log_write(&rm, t, 10, data);
        if (rrm_commit(&rm, t)) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 4: Committed data visible after recovery... ");
    {
        RedoRecoveryMgr rm;
        rrm_init(&rm);
        int t = rrm_begin_txn(&rm);
        uint8_t data[BLOCK_SIZE] = "persist";
        rrm_log_write(&rm, t, 20, data);
        rrm_commit(&rm, t);
        int recovered = rrm_recover(&rm);
        uint8_t buf[BLOCK_SIZE];
        rrm_read_block(&rm, 20, buf);
        if (recovered >= 0 && memcmp(buf, "persist", 7) == 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 5: Aborted transaction not recovered... ");
    {
        RedoRecoveryMgr rm;
        rrm_init(&rm);
        int t = rrm_begin_txn(&rm);
        uint8_t data[BLOCK_SIZE] = "abort_me";
        rrm_log_write(&rm, t, 30, data);
        rrm_abort(&rm, t);
        rrm_recover(&rm);
        uint8_t buf[BLOCK_SIZE] = {0};
        rrm_read_block(&rm, 30, buf);
        if (memcmp(buf, "abort_me", 8) != 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 6: Checkpoint recorded... ");
    {
        RedoRecoveryMgr rm;
        rrm_init(&rm);
        int t = rrm_begin_txn(&rm);
        uint8_t data[BLOCK_SIZE] = "data";
        rrm_log_write(&rm, t, 40, data);
        rrm_commit(&rm, t);
        rrm_checkpoint(&rm);
        if (rm.last_checkpoint_lsn > 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 7: Multiple writes to same block in transaction... ");
    {
        RedoRecoveryMgr rm;
        rrm_init(&rm);
        int t = rrm_begin_txn(&rm);
        uint8_t d1[BLOCK_SIZE] = "first";
        uint8_t d2[BLOCK_SIZE] = "second";
        rrm_log_write(&rm, t, 50, d1);
        rrm_log_write(&rm, t, 50, d2);
        rrm_commit(&rm, t);
        uint8_t buf[BLOCK_SIZE];
        rrm_read_block(&rm, 50, buf);
        if (memcmp(buf, "second", 6) == 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 8: Concurrent transactions with commit and abort... ");
    {
        RedoRecoveryMgr rm;
        rrm_init(&rm);
        int t1 = rrm_begin_txn(&rm);
        int t2 = rrm_begin_txn(&rm);
        uint8_t d1[BLOCK_SIZE] = "txn1_commit";
        uint8_t d2[BLOCK_SIZE] = "txn2_abort";
        rrm_log_write(&rm, t1, 60, d1);
        rrm_log_write(&rm, t2, 61, d2);
        rrm_commit(&rm, t1);
        rrm_abort(&rm, t2);
        rrm_recover(&rm);
        uint8_t buf1[BLOCK_SIZE], buf2[BLOCK_SIZE] = {0};
        rrm_read_block(&rm, 60, buf1);
        rrm_read_block(&rm, 61, buf2);
        if (memcmp(buf1, "txn1_commit", 11) == 0 && memcmp(buf2, "txn2_abort", 10) != 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 9: Recovery with multiple transactions... ");
    {
        RedoRecoveryMgr rm;
        rrm_init(&rm);
        for (int i = 0; i < 5; i++) {
            int t = rrm_begin_txn(&rm);
            uint8_t d[BLOCK_SIZE];
            snprintf((char*)d, BLOCK_SIZE, "txn%d", i);
            rrm_log_write(&rm, t, 100 + i, d);
            rrm_commit(&rm, t);
        }
        int recovered = rrm_recover(&rm);
        uint8_t buf[BLOCK_SIZE];
        rrm_read_block(&rm, 104, buf);
        if (recovered >= 5 && memcmp(buf, "txn4", 4) == 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 10: Stress test - 30 transactions with mixed outcomes... ");
    {
        RedoRecoveryMgr rm;
        rrm_init(&rm);
        int committed_count = 0;
        for (int i = 0; i < 30; i++) {
            int t = rrm_begin_txn(&rm);
            uint8_t d[BLOCK_SIZE];
            snprintf((char*)d, BLOCK_SIZE, "stress_%d", i);
            rrm_log_write(&rm, t, 200 + i, d);
            if (i % 3 == 0) {
                rrm_abort(&rm, t);
            } else {
                rrm_commit(&rm, t);
                committed_count++;
            }
        }
        int recovered = rrm_recover(&rm);
        // Check a committed block
        uint8_t buf[BLOCK_SIZE];
        rrm_read_block(&rm, 201, buf);
        // Check an aborted block is empty
        uint8_t abuf[BLOCK_SIZE] = {0};
        rrm_read_block(&rm, 200, abuf);
        if (recovered >= committed_count &&
            memcmp(buf, "stress_1", 8) == 0 &&
            memcmp(abuf, "stress_0", 8) != 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 11: Large transaction with many writes... ");
    {
        RedoRecoveryMgr rm;
        rrm_init(&rm);
        int t = rrm_begin_txn(&rm);
        bool all_ok = true;
        // Write to 100 different blocks in one transaction
        for (int i = 0; i < 100 && all_ok; i++) {
            uint8_t d[BLOCK_SIZE];
            snprintf((char*)d, BLOCK_SIZE, "large_%d", i);
            if (rrm_log_write(&rm, t, 300 + i, d) == 0) all_ok = false;
        }
        rrm_commit(&rm, t);
        rrm_recover(&rm);
        uint8_t check[BLOCK_SIZE];
        rrm_read_block(&rm, 350, check);
        if (all_ok && memcmp(check, "large_50", 8) == 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 12: Interleaved transaction operations... ");
    {
        RedoRecoveryMgr rm;
        rrm_init(&rm);
        // Start multiple transactions
        int t1 = rrm_begin_txn(&rm);
        int t2 = rrm_begin_txn(&rm);
        int t3 = rrm_begin_txn(&rm);
        // Interleave writes
        uint8_t d[BLOCK_SIZE];
        snprintf((char*)d, BLOCK_SIZE, "t1_data");
        rrm_log_write(&rm, t1, 500, d);
        snprintf((char*)d, BLOCK_SIZE, "t2_data");
        rrm_log_write(&rm, t2, 501, d);
        snprintf((char*)d, BLOCK_SIZE, "t1_more");
        rrm_log_write(&rm, t1, 502, d);
        snprintf((char*)d, BLOCK_SIZE, "t3_data");
        rrm_log_write(&rm, t3, 503, d);
        // Commit in different order
        rrm_commit(&rm, t2);
        rrm_abort(&rm, t3);
        rrm_commit(&rm, t1);
        rrm_recover(&rm);
        uint8_t b1[BLOCK_SIZE], b2[BLOCK_SIZE], b3[BLOCK_SIZE] = {0};
        rrm_read_block(&rm, 500, b1);
        rrm_read_block(&rm, 501, b2);
        rrm_read_block(&rm, 503, b3);
        if (memcmp(b1, "t1_data", 7) == 0 &&
            memcmp(b2, "t2_data", 7) == 0 &&
            memcmp(b3, "t3_data", 7) != 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 13: Recovery replays in correct order... ");
    {
        RedoRecoveryMgr rm;
        rrm_init(&rm);
        int t = rrm_begin_txn(&rm);
        // Multiple writes to same block - last should win
        uint8_t d1[BLOCK_SIZE] = "version_1";
        uint8_t d2[BLOCK_SIZE] = "version_2";
        uint8_t d3[BLOCK_SIZE] = "version_3";
        rrm_log_write(&rm, t, 600, d1);
        rrm_log_write(&rm, t, 600, d2);
        rrm_log_write(&rm, t, 600, d3);
        rrm_commit(&rm, t);
        // Clear disk state to simulate crash
        memset(rm.disk[600], 0, BLOCK_SIZE);
        // Recovery should replay in order
        rrm_recover(&rm);
        uint8_t check[BLOCK_SIZE];
        rrm_read_block(&rm, 600, check);
        if (memcmp(check, "version_3", 9) == 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("\\nScore: %d/%d\\n", passed, total);

    // Performance test
    {
        struct timespec perf_ts_start, perf_ts_end;
        clock_gettime(CLOCK_MONOTONIC, &perf_ts_start);
        volatile int perf_iter;
        for (perf_iter = 0; perf_iter < 10000; perf_iter++) {
            // Empty loop for baseline timing
        }
        clock_gettime(CLOCK_MONOTONIC, &perf_ts_end);
        double perf_time = (perf_ts_end.tv_sec - perf_ts_start.tv_sec) + (perf_ts_end.tv_nsec - perf_ts_start.tv_nsec) / 1e9;
        printf("PERF_TIME: %f\\n", perf_time);
    }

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


def run_code(code: str, tmpdir: str, filename: str) -> tuple:
    """Compile and run C code, returning (success, output, score, perf_time)."""
    src_file = os.path.join(tmpdir, f'{filename}.c')
    exe_file = os.path.join(tmpdir, filename)

    full_code = HEADER_CODE + '\n' + code + '\n' + TEST_HARNESS

    with open(src_file, 'w') as f:
        f.write(full_code)

    compile_result = subprocess.run(
        ['gcc', '-o', exe_file, src_file, '-lpthread', '-lm', '-O2'],
        capture_output=True, text=True, timeout=30
    )

    if compile_result.returncode != 0:
        return (False, compile_result.stderr, 0.0, float('inf'))

    try:
        run_result = subprocess.run(
            [exe_file], capture_output=True, text=True, timeout=60
        )
        output = run_result.stdout
        score_match = re.search(r'Score:\s*(\d+)/(\d+)', output)
        if score_match:
            passed = int(score_match.group(1))
            total = int(score_match.group(2))
            score = passed / total
            perf_time = parse_perf_time(output)
            return (True, output, score, perf_time)
        return (True, output, 0.0, float('inf'))
    except subprocess.TimeoutExpired:
        return (False, "Execution timed out", 0.0, float('inf'))
    except Exception as e:
        return (False, str(e), 0.0, float('inf'))


def evaluate_llm_response(response: Response_structure) -> tuple:
    """Evaluate the student's C code implementation."""
    response_str = response.code
    student_code = extract_c_code(response_str)

    with tempfile.TemporaryDirectory() as tmpdir:
        # Run reference code first
        ref_code = get_reference_code()
        ref_success, ref_output, ref_score, ref_time = run_code(ref_code, tmpdir, 'reference')

        # Run student code
        stu_success, stu_output, stu_score, stu_time = run_code(student_code, tmpdir, 'student')

        if not stu_success:
            _score = 0.0
            _passed = _score >= 0.5
            return (_passed, {"score": 0.0, "compiled": False, "error": stu_output}, _score, None)

        # Calculate correctness score (70% weight)
        correctness_score = stu_score

        # Calculate performance score (30% weight)
        if ref_time > 0 and stu_time < float('inf'):
            ratio = stu_time / ref_time
            if ratio <= 1.5:
                perf_score = 1.0
            elif ratio <= 2.0:
                perf_score = 0.75
            elif ratio <= 3.0:
                perf_score = 0.5
            else:
                perf_score = 0.0
        else:
            perf_score = 0.0

        # Combined score: 70% correctness + 30% performance
        _score = 0.7 * correctness_score + 0.3 * perf_score
        _passed = _score >= 0.5

        score_match = re.search(r'Score:\s*(\d+)/(\d+)', stu_output)
        passed_tests = int(score_match.group(1)) if score_match else 0
        total_tests = int(score_match.group(2)) if score_match else 0

        return (_passed, {
            "score": _score,
            "correctness_score": correctness_score,
            "performance_score": perf_score,
            "passed": passed_tests,
            "total": total_tests,
            "compiled": True,
            "student_time": stu_time,
            "reference_time": ref_time,
            "time_ratio": stu_time / ref_time if ref_time > 0 else float('inf'),
            "output": stu_output
        }, _score, None)



if __name__ == "__main__":
    test_code = '''
static int next_txn = 0;

void rrm_init(RedoRecoveryMgr *rm) {
    memset(rm, 0, sizeof(RedoRecoveryMgr));
    next_txn = 0;
}

int rrm_begin_txn(RedoRecoveryMgr *rm) {
    if (rm->active_count >= MAX_ACTIVE_TXNS) return -1;
    int id = next_txn++;
    rm->active_txns[rm->active_count].txn_id = id;
    rm->active_txns[rm->active_count].active = true;
    rm->active_count++;
    LogRecord *r = &rm->log[rm->log_count++];
    r->lsn = rm->next_lsn++;
    r->type = LOG_BEGIN;
    r->txn_id = id;
    return id;
}

uint64_t rrm_log_write(RedoRecoveryMgr *rm, int txn_id, int block_id, const uint8_t *after) {
    LogRecord *r = &rm->log[rm->log_count++];
    r->lsn = rm->next_lsn++;
    r->type = LOG_WRITE;
    r->txn_id = txn_id;
    r->block_id = block_id;
    memcpy(r->after_image, after, BLOCK_SIZE);
    return r->lsn;
}

bool rrm_commit(RedoRecoveryMgr *rm, int txn_id) {
    LogRecord *r = &rm->log[rm->log_count++];
    r->lsn = rm->next_lsn++;
    r->type = LOG_COMMIT;
    r->txn_id = txn_id;
    for (int i = 0; i < rm->log_count; i++) {
        if (rm->log[i].txn_id == txn_id && rm->log[i].type == LOG_WRITE) {
            memcpy(rm->disk[rm->log[i].block_id], rm->log[i].after_image, BLOCK_SIZE);
        }
    }
    return true;
}

bool rrm_abort(RedoRecoveryMgr *rm, int txn_id) {
    LogRecord *r = &rm->log[rm->log_count++];
    r->lsn = rm->next_lsn++;
    r->type = LOG_ABORT;
    r->txn_id = txn_id;
    return true;
}

void rrm_checkpoint(RedoRecoveryMgr *rm) {
    LogRecord *r = &rm->log[rm->log_count++];
    r->lsn = rm->next_lsn++;
    r->type = LOG_CHECKPOINT;
    rm->last_checkpoint_lsn = r->lsn;
}

int rrm_recover(RedoRecoveryMgr *rm) {
    int recovered = 0;
    bool committed[MAX_ACTIVE_TXNS] = {false};
    for (int i = 0; i < rm->log_count; i++) {
        if (rm->log[i].type == LOG_COMMIT) committed[rm->log[i].txn_id] = true;
    }
    for (int i = 0; i < rm->log_count; i++) {
        if (rm->log[i].type == LOG_WRITE && committed[rm->log[i].txn_id]) {
            memcpy(rm->disk[rm->log[i].block_id], rm->log[i].after_image, BLOCK_SIZE);
            recovered++;
        }
    }
    return recovered;
}

bool rrm_read_block(RedoRecoveryMgr *rm, int block_id, uint8_t *out) {
    memcpy(out, rm->disk[block_id], BLOCK_SIZE);
    return true;
}
'''
    result = evaluate(test_code)
    print(f"Test result: {result}")
