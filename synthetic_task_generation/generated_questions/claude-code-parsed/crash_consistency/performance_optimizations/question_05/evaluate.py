#!/usr/bin/env python3
"""
Evaluation script for: Journal Compaction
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
    uint64_t lsn;           // Log sequence number
    uint64_t block_id;
    uint8_t data[BLOCK_SIZE];
    bool obsolete;          // Superseded by newer write
} JournalEntry;

typedef struct {
    JournalEntry entries[MAX_ENTRIES];
    int entry_count;
    uint64_t next_lsn;
    uint64_t space_used;
    uint64_t space_reclaimed;
} CompactingJournal;

void cj_init(CompactingJournal *cj);
uint64_t cj_append(CompactingJournal *cj, uint64_t block_id, const uint8_t *data);  // Returns LSN
void cj_mark_obsolete(CompactingJournal *cj, uint64_t block_id);  // Mark old versions obsolete
int cj_compact(CompactingJournal *cj);  // Remove obsolete entries, return count removed
void cj_destroy(CompactingJournal *cj);

// Test harness internal function - not required from student implementation
void cj_get_stats(CompactingJournal *cj, uint64_t *used, uint64_t *reclaimed, int *active_entries) {
    *used = cj->space_used;
    *reclaimed = cj->space_reclaimed;
    *active_entries = cj->entry_count;
}
'''

TEST_HARNESS = '''
int main() {
    int passed = 0, total = 5;

    printf("Test 1: Initialize compacting journal... ");
    {
        CompactingJournal cj;
        cj_init(&cj);
        if (cj.entry_count == 0 && cj.next_lsn == 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
        cj_destroy(&cj);
    }

    printf("Test 2: Append entries... ");
    {
        CompactingJournal cj;
        cj_init(&cj);
        uint8_t data[BLOCK_SIZE] = {0};
        uint64_t lsn1 = cj_append(&cj, 0, data);
        uint64_t lsn2 = cj_append(&cj, 1, data);
        if (lsn2 > lsn1 && cj.entry_count == 2) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
        cj_destroy(&cj);
    }

    printf("Test 3: Mark obsolete on overwrite... ");
    {
        CompactingJournal cj;
        cj_init(&cj);
        uint8_t data[BLOCK_SIZE] = {0};
        cj_append(&cj, 0, data);  // First write to block 0
        cj_mark_obsolete(&cj, 0);  // Mark old version obsolete
        cj_append(&cj, 0, data);  // New write to block 0
        // First entry should be marked obsolete
        if (cj.entries[0].obsolete == true) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
        cj_destroy(&cj);
    }

    printf("Test 4: Compact removes obsolete entries... ");
    {
        CompactingJournal cj;
        cj_init(&cj);
        uint8_t data[BLOCK_SIZE] = {0};
        cj_append(&cj, 0, data);
        cj_mark_obsolete(&cj, 0);
        cj_append(&cj, 0, data);
        int before = cj.entry_count;
        int removed = cj_compact(&cj);
        if (removed == 1 && cj.entry_count == before - 1) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
        cj_destroy(&cj);
    }

    printf("Test 5: Space reclamation stats... ");
    {
        CompactingJournal cj;
        cj_init(&cj);
        uint8_t data[BLOCK_SIZE] = {0};
        cj_append(&cj, 0, data);
        cj_mark_obsolete(&cj, 0);
        cj_append(&cj, 0, data);
        cj_compact(&cj);
        uint64_t used, reclaimed;
        int active;
        cj_get_stats(&cj, &used, &reclaimed, &active);
        if (reclaimed > 0 && active == 1) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
        cj_destroy(&cj);
    }

    printf("\\nScore: %d/%d\\n", passed, total);

    // Performance test
    {
        struct timespec perf_ts_start, perf_ts_end;
        clock_gettime(CLOCK_MONOTONIC, &perf_ts_start);
        for (int iter = 0; iter < 20000; iter++) {
            CompactingJournal cj;
            cj_init(&cj);
            uint8_t data[BLOCK_SIZE] = {0};
            cj_append(&cj, 0, data);
            cj_mark_obsolete(&cj, 0);
            cj_append(&cj, 0, data);
            cj_compact(&cj);
            cj_destroy(&cj);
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
