#!/usr/bin/env python3
"""
Evaluation script for: Group Commit Optimization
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
#include <stdlib.h>
#include <string.h>
#include <stdbool.h>
#include <stdint.h>
#include <time.h>
#include <pthread.h>

#define MAX_GROUP_SIZE 32
#define MAX_WRITES_PER_TXN 16
#define BLOCK_SIZE 4096

typedef struct {
    int block_id;
    uint8_t data[BLOCK_SIZE];
    size_t data_len;
} WriteOp;

typedef struct {
    int txn_id;
    WriteOp writes[MAX_WRITES_PER_TXN];
    int write_count;
    bool committed;
    double commit_latency_ms;
} Transaction;

typedef struct {
    int max_group_size;
    double max_wait_ms;
    Transaction* pending_txns[MAX_GROUP_SIZE];
    int pending_count;
    int next_txn_id;
    int total_syncs;
    int total_txns;
    double total_latency_ms;
    pthread_mutex_t lock;
    pthread_cond_t group_ready;
} GroupCommitJournal;

void gc_journal_init(GroupCommitJournal *j, int max_group_size, double max_wait_ms);
int gc_journal_begin(GroupCommitJournal *j);
bool gc_journal_add_write(GroupCommitJournal *j, int txn_id, int block_id, const uint8_t *data, size_t len);
double gc_journal_commit(GroupCommitJournal *j, int txn_id);
void gc_journal_destroy(GroupCommitJournal *j);

/* Harness-internal function to compute stats from journal state */
static void harness_get_stats(GroupCommitJournal *j, double *avg_group_size, int *syncs_saved, double *avg_latency) {
    pthread_mutex_lock(&j->lock);
    *avg_group_size = j->total_syncs > 0 ? (double)j->total_txns / j->total_syncs : 1.0;
    *syncs_saved = j->total_txns > j->total_syncs ? j->total_txns - j->total_syncs : 0;
    *avg_latency = j->total_txns > 0 ? j->total_latency_ms / j->total_txns : 0.0;
    pthread_mutex_unlock(&j->lock);
}
'''

TEST_HARNESS = '''
int main() {
    int passed = 0, total = 5;

    printf("Test 1: Initialize group commit journal... ");
    {
        GroupCommitJournal j;
        gc_journal_init(&j, 10, 5.0);
        if (j.max_group_size == 10 && j.pending_count == 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
        gc_journal_destroy(&j);
    }

    printf("Test 2: Begin and commit single transaction... ");
    {
        GroupCommitJournal j;
        gc_journal_init(&j, 10, 5.0);
        int t = gc_journal_begin(&j);
        uint8_t data[] = "test";
        gc_journal_add_write(&j, t, 0, data, 4);
        double latency = gc_journal_commit(&j, t);
        if (t >= 0 && latency >= 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
        gc_journal_destroy(&j);
    }

    printf("Test 3: Multiple transactions batch together... ");
    {
        GroupCommitJournal j;
        gc_journal_init(&j, 5, 100.0);
        for (int i = 0; i < 5; i++) {
            int t = gc_journal_begin(&j);
            uint8_t data[] = "data";
            gc_journal_add_write(&j, t, i, data, 4);
            gc_journal_commit(&j, t);
        }
        double avg_group, avg_lat;
        int saved;
        harness_get_stats(&j, &avg_group, &saved, &avg_lat);
        if (avg_group >= 1.0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
        gc_journal_destroy(&j);
    }

    printf("Test 4: Syncs saved tracking... ");
    {
        GroupCommitJournal j;
        gc_journal_init(&j, 10, 5.0);
        for (int i = 0; i < 10; i++) {
            int t = gc_journal_begin(&j);
            uint8_t data[] = "x";
            gc_journal_add_write(&j, t, i, data, 1);
            gc_journal_commit(&j, t);
        }
        double avg_group, avg_lat;
        int saved;
        harness_get_stats(&j, &avg_group, &saved, &avg_lat);
        if (saved >= 0 && j.total_syncs <= 10) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
        gc_journal_destroy(&j);
    }

    printf("Test 5: Latency tracking... ");
    {
        GroupCommitJournal j;
        gc_journal_init(&j, 5, 2.0);
        for (int i = 0; i < 3; i++) {
            int t = gc_journal_begin(&j);
            uint8_t data[] = "test";
            gc_journal_add_write(&j, t, i, data, 4);
            gc_journal_commit(&j, t);
        }
        double avg_group, avg_lat;
        int saved;
        harness_get_stats(&j, &avg_group, &saved, &avg_lat);
        if (avg_lat >= 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
        gc_journal_destroy(&j);
    }

    printf("\\nScore: %d/%d\\n", passed, total);

    // Performance test
    {
        struct timespec perf_ts_start, perf_ts_end;
        clock_gettime(CLOCK_MONOTONIC, &perf_ts_start);
        for (int iter = 0; iter < 10000; iter++) {
            GroupCommitJournal j;
            gc_journal_init(&j, 10, 5.0);
            int t = gc_journal_begin(&j);
            uint8_t data[] = "perf_test";
            gc_journal_add_write(&j, t, 0, data, 9);
            gc_journal_commit(&j, t);
            gc_journal_destroy(&j);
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
    test_response = ""
    result = evaluate(test_response)
    print(f"Test result: {result}")
