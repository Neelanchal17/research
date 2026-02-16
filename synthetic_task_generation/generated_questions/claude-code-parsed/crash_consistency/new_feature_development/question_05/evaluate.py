#!/usr/bin/env python3
"""
Evaluation script for: Write-Ahead Log with Truncation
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

#define MAX_ENTRIES 1024
#define BLOCK_SIZE 4096

typedef struct {
    uint64_t lsn;
    int block_id;
    uint8_t data[BLOCK_SIZE];
    bool persistent;
} WALEntry;

typedef struct {
    WALEntry entries[MAX_ENTRIES];
    int entry_count;
    uint64_t next_lsn;
    uint64_t truncate_lsn;
    uint64_t flush_lsn;
    int truncated_count;
} WriteAheadLog;

void wal_init(WriteAheadLog *wal);
uint64_t wal_append(WriteAheadLog *wal, int block_id, const uint8_t *data);
bool wal_flush(WriteAheadLog *wal, uint64_t up_to_lsn);
void wal_mark_safe(WriteAheadLog *wal, uint64_t lsn);
int wal_truncate(WriteAheadLog *wal);
bool wal_replay(WriteAheadLog *wal, uint64_t from_lsn, void (*callback)(int, const uint8_t*));
void wal_get_stats(WriteAheadLog *wal, uint64_t *current_lsn, uint64_t *flush_lsn, int *active);
'''

TEST_HARNESS = '''
static int replay_count = 0;
static int last_block_id = -1;

void replay_callback(int block_id, const uint8_t *data) {
    replay_count++;
    last_block_id = block_id;
}

int main() {
    int passed = 0, total = 13;

    printf("Test 1: Initialize WAL... ");
    {
        WriteAheadLog wal;
        wal_init(&wal);
        if (wal.entry_count == 0 && wal.next_lsn == 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 2: Append entries... ");
    {
        WriteAheadLog wal;
        wal_init(&wal);
        uint8_t data[BLOCK_SIZE] = {0};
        uint64_t lsn1 = wal_append(&wal, 0, data);
        uint64_t lsn2 = wal_append(&wal, 1, data);
        if (lsn2 > lsn1 && wal.entry_count == 2) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 3: Flush updates flush_lsn... ");
    {
        WriteAheadLog wal;
        wal_init(&wal);
        uint8_t data[BLOCK_SIZE] = {0};
        uint64_t lsn = wal_append(&wal, 0, data);
        wal_flush(&wal, lsn);
        if (wal.flush_lsn >= lsn) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 4: Truncate removes safe entries... ");
    {
        WriteAheadLog wal;
        wal_init(&wal);
        uint8_t data[BLOCK_SIZE] = {0};
        uint64_t lsn1 = wal_append(&wal, 0, data);
        wal_append(&wal, 1, data);
        wal_mark_safe(&wal, lsn1);
        int removed = wal_truncate(&wal);
        if (removed >= 1) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 5: Replay from LSN... ");
    {
        WriteAheadLog wal;
        wal_init(&wal);
        uint8_t data[BLOCK_SIZE] = {0};
        uint64_t lsn1 = wal_append(&wal, 10, data);
        wal_append(&wal, 20, data);
        wal_append(&wal, 30, data);
        replay_count = 0;
        wal_replay(&wal, lsn1, replay_callback);
        if (replay_count >= 2) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 6: Stats tracking... ");
    {
        WriteAheadLog wal;
        wal_init(&wal);
        uint8_t data[BLOCK_SIZE] = {0};
        wal_append(&wal, 0, data);
        wal_append(&wal, 1, data);
        uint64_t current, flush;
        int active;
        wal_get_stats(&wal, &current, &flush, &active);
        if (active == 2 && current > 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 7: Multiple truncates reduce entry count... ");
    {
        WriteAheadLog wal;
        wal_init(&wal);
        uint8_t data[BLOCK_SIZE] = {0};
        for (int i = 0; i < 10; i++) {
            wal_append(&wal, i, data);
        }
        wal_mark_safe(&wal, 4);
        int r1 = wal_truncate(&wal);
        wal_mark_safe(&wal, 7);
        int r2 = wal_truncate(&wal);
        if (r1 >= 5 && r2 >= 3 && wal.entry_count <= 2) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 8: Replay after truncation... ");
    {
        WriteAheadLog wal;
        wal_init(&wal);
        uint8_t data[BLOCK_SIZE] = {0};
        uint64_t lsn1 = wal_append(&wal, 100, data);
        uint64_t lsn2 = wal_append(&wal, 200, data);
        uint64_t lsn3 = wal_append(&wal, 300, data);
        wal_mark_safe(&wal, lsn1);
        wal_truncate(&wal);
        replay_count = 0;
        wal_replay(&wal, lsn2, replay_callback);
        if (replay_count == 2) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 9: Flush marks entries persistent... ");
    {
        WriteAheadLog wal;
        wal_init(&wal);
        uint8_t data[BLOCK_SIZE] = {0};
        uint64_t lsn1 = wal_append(&wal, 0, data);
        uint64_t lsn2 = wal_append(&wal, 1, data);
        wal_flush(&wal, lsn1);
        int persistent_count = 0;
        for (int i = 0; i < wal.entry_count; i++) {
            if (wal.entries[i].persistent) persistent_count++;
        }
        if (persistent_count >= 1 && wal.flush_lsn == lsn1) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 10: Stress test - 200 appends with periodic truncation... ");
    {
        WriteAheadLog wal;
        wal_init(&wal);
        uint8_t data[BLOCK_SIZE] = {0};
        int append_count = 0;
        uint64_t last_lsn = 0;
        for (int i = 0; i < 200; i++) {
            // LSN 0 is valid for first entry
            uint64_t lsn = wal_append(&wal, i % 100, data);
            if (i == 0 || lsn > 0) {
                append_count++;
                last_lsn = lsn;
            }
            // Periodically truncate to avoid overflow
            if (i % 100 == 99 && last_lsn > 50) {
                wal_flush(&wal, last_lsn);
                wal_mark_safe(&wal, last_lsn - 50);
                wal_truncate(&wal);
            }
        }
        // Verify stats are reasonable
        uint64_t curr, flush;
        int active;
        wal_get_stats(&wal, &curr, &flush, &active);
        // Check operations completed and state is reasonable
        if (append_count == 200 && active <= 100 && curr >= 200) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 11: Replay preserves order... ");
    {
        WriteAheadLog wal;
        wal_init(&wal);
        // Append entries with specific block IDs
        for (int i = 0; i < 50; i++) {
            uint8_t data[BLOCK_SIZE];
            snprintf((char*)data, BLOCK_SIZE, "entry_%d", i);
            wal_append(&wal, i * 10, data);  // block_id = i * 10
        }
        // Replay and check order (LSN starts at 0)
        replay_count = 0;
        last_block_id = -1;
        wal_replay(&wal, 0, replay_callback);
        // Should have replayed all 50 entries
        if (replay_count == 50 && last_block_id == 490) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 12: Truncation cycles with more appends... ");
    {
        WriteAheadLog wal;
        wal_init(&wal);
        uint8_t data[BLOCK_SIZE] = {0};
        // First batch
        for (int i = 0; i < 30; i++) wal_append(&wal, i, data);
        wal_flush(&wal, wal.next_lsn - 1);
        wal_mark_safe(&wal, 20);
        int removed1 = wal_truncate(&wal);
        // Second batch
        for (int i = 0; i < 30; i++) wal_append(&wal, 100 + i, data);
        wal_flush(&wal, wal.next_lsn - 1);
        wal_mark_safe(&wal, 40);
        int removed2 = wal_truncate(&wal);
        // Third batch
        for (int i = 0; i < 30; i++) wal_append(&wal, 200 + i, data);
        // Verify state
        uint64_t curr, flush;
        int active;
        wal_get_stats(&wal, &curr, &flush, &active);
        if (removed1 > 0 && removed2 > 0 && active > 0 && curr >= 90) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 13: Partial flush and replay... ");
    {
        WriteAheadLog wal;
        wal_init(&wal);
        uint8_t data[BLOCK_SIZE] = {0};
        // Append 20 entries
        uint64_t lsn_5 = 0, lsn_15 = 0;
        for (int i = 0; i < 20; i++) {
            uint64_t lsn = wal_append(&wal, i, data);
            if (i == 5) lsn_5 = lsn;
            if (i == 15) lsn_15 = lsn;
        }
        // Flush only up to entry 10
        wal_flush(&wal, lsn_5 + 5);
        // Mark safe and truncate
        wal_mark_safe(&wal, lsn_5);
        wal_truncate(&wal);
        // Replay from a middle point
        replay_count = 0;
        wal_replay(&wal, lsn_5 + 1, replay_callback);
        // Should replay remaining entries
        if (replay_count >= 10) {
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
void wal_init(WriteAheadLog *wal) {
    memset(wal, 0, sizeof(WriteAheadLog));
}

uint64_t wal_append(WriteAheadLog *wal, int block_id, const uint8_t *data) {
    if (wal->entry_count >= MAX_ENTRIES) return 0;
    WALEntry *e = &wal->entries[wal->entry_count++];
    e->lsn = wal->next_lsn++;
    e->block_id = block_id;
    memcpy(e->data, data, BLOCK_SIZE);
    e->persistent = false;
    return e->lsn;
}

bool wal_flush(WriteAheadLog *wal, uint64_t up_to_lsn) {
    for (int i = 0; i < wal->entry_count; i++) {
        if (wal->entries[i].lsn <= up_to_lsn) {
            wal->entries[i].persistent = true;
        }
    }
    wal->flush_lsn = up_to_lsn;
    return true;
}

void wal_mark_safe(WriteAheadLog *wal, uint64_t lsn) {
    wal->truncate_lsn = lsn;
}

int wal_truncate(WriteAheadLog *wal) {
    int removed = 0;
    int new_count = 0;
    for (int i = 0; i < wal->entry_count; i++) {
        if (wal->entries[i].lsn > wal->truncate_lsn) {
            wal->entries[new_count++] = wal->entries[i];
        } else {
            removed++;
        }
    }
    wal->entry_count = new_count;
    wal->truncated_count += removed;
    return removed;
}

bool wal_replay(WriteAheadLog *wal, uint64_t from_lsn, void (*callback)(int, const uint8_t*)) {
    for (int i = 0; i < wal->entry_count; i++) {
        if (wal->entries[i].lsn >= from_lsn) {
            callback(wal->entries[i].block_id, wal->entries[i].data);
        }
    }
    return true;
}

void wal_get_stats(WriteAheadLog *wal, uint64_t *current_lsn, uint64_t *flush_lsn, int *active) {
    *current_lsn = wal->next_lsn;
    *flush_lsn = wal->flush_lsn;
    *active = wal->entry_count;
}
'''
    result = evaluate(test_code)
    print(f"Test result: {result}")
