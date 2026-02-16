#!/usr/bin/env python3
"""
Evaluation script for: Journaled File System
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
#define MAX_JOURNAL_ENTRIES 128
#define MAX_BLOCKS 256

typedef enum {
    TXN_ACTIVE,
    TXN_COMMITTED,
    TXN_CHECKPOINTED,
    TXN_ABORTED
} TxnState;

typedef struct {
    uint64_t lsn;
    int txn_id;
    int block_id;
    uint8_t old_data[BLOCK_SIZE];
    uint8_t new_data[BLOCK_SIZE];
    TxnState state;
} JournalEntry;

typedef struct {
    JournalEntry entries[MAX_JOURNAL_ENTRIES];
    int entry_count;
    uint64_t next_lsn;
    uint8_t disk[MAX_BLOCKS][BLOCK_SIZE];
    int next_txn_id;
} JournaledFS;

void jfs_init(JournaledFS *jfs);
int jfs_begin_txn(JournaledFS *jfs);
bool jfs_write(JournaledFS *jfs, int txn_id, int block_id, const uint8_t *data);
bool jfs_commit(JournaledFS *jfs, int txn_id);
bool jfs_abort(JournaledFS *jfs, int txn_id);
int jfs_checkpoint(JournaledFS *jfs);
int jfs_recover(JournaledFS *jfs);
bool jfs_read_block(JournaledFS *jfs, int block_id, uint8_t *out);
'''

TEST_HARNESS = '''
int main() {
    int passed = 0, total = 13;

    printf("Test 1: Initialize journaled filesystem... ");
    {
        JournaledFS jfs;
        jfs_init(&jfs);
        if (jfs.entry_count == 0 && jfs.next_lsn == 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 2: Begin transaction... ");
    {
        JournaledFS jfs;
        jfs_init(&jfs);
        int t1 = jfs_begin_txn(&jfs);
        int t2 = jfs_begin_txn(&jfs);
        if (t1 >= 0 && t2 > t1) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 3: Write and commit transaction... ");
    {
        JournaledFS jfs;
        jfs_init(&jfs);
        int txn = jfs_begin_txn(&jfs);
        uint8_t data[BLOCK_SIZE] = "hello";
        jfs_write(&jfs, txn, 0, data);
        if (jfs_commit(&jfs, txn)) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 4: Read after commit... ");
    {
        JournaledFS jfs;
        jfs_init(&jfs);
        int txn = jfs_begin_txn(&jfs);
        uint8_t data[BLOCK_SIZE] = "world";
        jfs_write(&jfs, txn, 5, data);
        jfs_commit(&jfs, txn);
        uint8_t read_buf[BLOCK_SIZE];
        jfs_read_block(&jfs, 5, read_buf);
        if (memcmp(read_buf, "world", 5) == 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 5: Abort discards changes... ");
    {
        JournaledFS jfs;
        jfs_init(&jfs);
        int txn = jfs_begin_txn(&jfs);
        uint8_t data[BLOCK_SIZE] = "aborted";
        jfs_write(&jfs, txn, 10, data);
        jfs_abort(&jfs, txn);
        uint8_t read_buf[BLOCK_SIZE] = {0};
        jfs_read_block(&jfs, 10, read_buf);
        if (memcmp(read_buf, "aborted", 7) != 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 6: Recovery replays committed... ");
    {
        JournaledFS jfs;
        jfs_init(&jfs);
        int txn = jfs_begin_txn(&jfs);
        uint8_t data[BLOCK_SIZE] = "recover";
        jfs_write(&jfs, txn, 15, data);
        jfs_commit(&jfs, txn);
        int recovered = jfs_recover(&jfs);
        if (recovered >= 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 7: Boundary block IDs (first and last)... ");
    {
        JournaledFS jfs;
        jfs_init(&jfs);
        int txn = jfs_begin_txn(&jfs);
        uint8_t data0[BLOCK_SIZE] = "first_block";
        uint8_t data_last[BLOCK_SIZE] = "last_block";
        bool w1 = jfs_write(&jfs, txn, 0, data0);
        bool w2 = jfs_write(&jfs, txn, MAX_BLOCKS - 1, data_last);
        jfs_commit(&jfs, txn);
        uint8_t read0[BLOCK_SIZE], read_last[BLOCK_SIZE];
        jfs_read_block(&jfs, 0, read0);
        jfs_read_block(&jfs, MAX_BLOCKS - 1, read_last);
        if (w1 && w2 && memcmp(read0, "first_block", 11) == 0 && memcmp(read_last, "last_block", 10) == 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 8: Multiple writes to same block in transaction... ");
    {
        JournaledFS jfs;
        jfs_init(&jfs);
        int txn = jfs_begin_txn(&jfs);
        uint8_t data1[BLOCK_SIZE] = "version1";
        uint8_t data2[BLOCK_SIZE] = "version2";
        jfs_write(&jfs, txn, 20, data1);
        jfs_write(&jfs, txn, 20, data2);
        jfs_commit(&jfs, txn);
        uint8_t read_buf[BLOCK_SIZE];
        jfs_read_block(&jfs, 20, read_buf);
        if (memcmp(read_buf, "version2", 8) == 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 9: Concurrent transactions isolation... ");
    {
        JournaledFS jfs;
        jfs_init(&jfs);
        int txn1 = jfs_begin_txn(&jfs);
        int txn2 = jfs_begin_txn(&jfs);
        uint8_t data1[BLOCK_SIZE] = "txn1_data";
        uint8_t data2[BLOCK_SIZE] = "txn2_data";
        jfs_write(&jfs, txn1, 30, data1);
        jfs_write(&jfs, txn2, 31, data2);
        jfs_commit(&jfs, txn1);
        jfs_abort(&jfs, txn2);
        uint8_t read30[BLOCK_SIZE], read31[BLOCK_SIZE] = {0};
        jfs_read_block(&jfs, 30, read30);
        jfs_read_block(&jfs, 31, read31);
        if (memcmp(read30, "txn1_data", 9) == 0 && memcmp(read31, "txn2_data", 9) != 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 10: Stress test - 100 sequential transactions... ");
    {
        JournaledFS jfs;
        jfs_init(&jfs);
        bool all_ok = true;
        for (int i = 0; i < 100 && all_ok; i++) {
            int txn = jfs_begin_txn(&jfs);
            if (txn < 0) { all_ok = false; break; }
            uint8_t data[BLOCK_SIZE];
            snprintf((char*)data, BLOCK_SIZE, "txn_%d_data", i);
            if (!jfs_write(&jfs, txn, i % MAX_BLOCKS, data)) { all_ok = false; break; }
            if (!jfs_commit(&jfs, txn)) { all_ok = false; break; }
        }
        // Verify last written block
        uint8_t verify[BLOCK_SIZE];
        jfs_read_block(&jfs, 99 % MAX_BLOCKS, verify);
        if (all_ok && memcmp(verify, "txn_99_data", 11) == 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 11: Interleaved commit/abort pattern... ");
    {
        JournaledFS jfs;
        jfs_init(&jfs);
        // Create 20 transactions, commit even ones, abort odd ones
        int txns[20];
        for (int i = 0; i < 20; i++) {
            txns[i] = jfs_begin_txn(&jfs);
            uint8_t data[BLOCK_SIZE];
            snprintf((char*)data, BLOCK_SIZE, "interleaved_%d", i);
            jfs_write(&jfs, txns[i], 50 + i, data);
        }
        // Interleaved commit/abort
        for (int i = 0; i < 20; i++) {
            if (i % 2 == 0) jfs_commit(&jfs, txns[i]);
            else jfs_abort(&jfs, txns[i]);
        }
        // Verify: even blocks should have data, odd blocks should be empty
        bool correct = true;
        for (int i = 0; i < 20; i++) {
            uint8_t buf[BLOCK_SIZE] = {0};
            jfs_read_block(&jfs, 50 + i, buf);
            char expected[32];
            snprintf(expected, 32, "interleaved_%d", i);
            if (i % 2 == 0) {
                if (memcmp(buf, expected, strlen(expected)) != 0) correct = false;
            } else {
                if (memcmp(buf, expected, strlen(expected)) == 0) correct = false;
            }
        }
        if (correct) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 12: Recovery after multiple partial transactions... ");
    {
        JournaledFS jfs;
        jfs_init(&jfs);
        // Create mix of committed and active transactions
        int t1 = jfs_begin_txn(&jfs);
        int t2 = jfs_begin_txn(&jfs);
        int t3 = jfs_begin_txn(&jfs);
        uint8_t d1[BLOCK_SIZE] = "committed_data";
        uint8_t d2[BLOCK_SIZE] = "active_data";
        uint8_t d3[BLOCK_SIZE] = "also_committed";
        jfs_write(&jfs, t1, 80, d1);
        jfs_write(&jfs, t2, 81, d2);
        jfs_write(&jfs, t3, 82, d3);
        jfs_commit(&jfs, t1);
        // t2 remains active (simulating crash)
        jfs_commit(&jfs, t3);
        // Recovery should replay t1 and t3
        int recovered = jfs_recover(&jfs);
        uint8_t r1[BLOCK_SIZE], r2[BLOCK_SIZE] = {0}, r3[BLOCK_SIZE];
        jfs_read_block(&jfs, 80, r1);
        jfs_read_block(&jfs, 81, r2);
        jfs_read_block(&jfs, 82, r3);
        if (recovered >= 2 &&
            memcmp(r1, "committed_data", 14) == 0 &&
            memcmp(r3, "also_committed", 14) == 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 13: Large transaction with max journal entries... ");
    {
        JournaledFS jfs;
        jfs_init(&jfs);
        int txn = jfs_begin_txn(&jfs);
        bool all_writes = true;
        // Write to many blocks in single transaction (up to journal limit)
        int write_count = MAX_JOURNAL_ENTRIES - 10; // Leave some room
        if (write_count > MAX_BLOCKS) write_count = MAX_BLOCKS;
        for (int i = 0; i < write_count && all_writes; i++) {
            uint8_t data[BLOCK_SIZE];
            snprintf((char*)data, BLOCK_SIZE, "bulk_%d", i);
            if (!jfs_write(&jfs, txn, i, data)) all_writes = false;
        }
        jfs_commit(&jfs, txn);
        // Verify random samples
        uint8_t check[BLOCK_SIZE];
        jfs_read_block(&jfs, 0, check);
        bool first_ok = (memcmp(check, "bulk_0", 6) == 0);
        jfs_read_block(&jfs, write_count/2, check);
        char expected[32];
        snprintf(expected, 32, "bulk_%d", write_count/2);
        bool mid_ok = (memcmp(check, expected, strlen(expected)) == 0);
        if (all_writes && first_ok && mid_ok) {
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
void jfs_init(JournaledFS *jfs) {
    memset(jfs, 0, sizeof(JournaledFS));
}

int jfs_begin_txn(JournaledFS *jfs) {
    return jfs->next_txn_id++;
}

bool jfs_write(JournaledFS *jfs, int txn_id, int block_id, const uint8_t *data) {
    if (jfs->entry_count >= MAX_JOURNAL_ENTRIES) return false;
    JournalEntry *e = &jfs->entries[jfs->entry_count++];
    e->lsn = jfs->next_lsn++;
    e->txn_id = txn_id;
    e->block_id = block_id;
    e->state = TXN_ACTIVE;
    memcpy(e->old_data, jfs->disk[block_id], BLOCK_SIZE);
    memcpy(e->new_data, data, BLOCK_SIZE);
    return true;
}

bool jfs_commit(JournaledFS *jfs, int txn_id) {
    for (int i = 0; i < jfs->entry_count; i++) {
        if (jfs->entries[i].txn_id == txn_id && jfs->entries[i].state == TXN_ACTIVE) {
            jfs->entries[i].state = TXN_COMMITTED;
            memcpy(jfs->disk[jfs->entries[i].block_id], jfs->entries[i].new_data, BLOCK_SIZE);
        }
    }
    return true;
}

bool jfs_abort(JournaledFS *jfs, int txn_id) {
    for (int i = 0; i < jfs->entry_count; i++) {
        if (jfs->entries[i].txn_id == txn_id) {
            jfs->entries[i].state = TXN_ABORTED;
        }
    }
    return true;
}

int jfs_checkpoint(JournaledFS *jfs) {
    int checkpointed = 0;
    for (int i = 0; i < jfs->entry_count; i++) {
        if (jfs->entries[i].state == TXN_COMMITTED) {
            jfs->entries[i].state = TXN_CHECKPOINTED;
            checkpointed++;
        }
    }
    return checkpointed;
}

int jfs_recover(JournaledFS *jfs) {
    int recovered = 0;
    for (int i = 0; i < jfs->entry_count; i++) {
        if (jfs->entries[i].state == TXN_COMMITTED) {
            memcpy(jfs->disk[jfs->entries[i].block_id], jfs->entries[i].new_data, BLOCK_SIZE);
            recovered++;
        }
    }
    return recovered;
}

bool jfs_read_block(JournaledFS *jfs, int block_id, uint8_t *out) {
    memcpy(out, jfs->disk[block_id], BLOCK_SIZE);
    return true;
}
'''
    result = evaluate(test_code)
    print(f"Test result: {result}")
