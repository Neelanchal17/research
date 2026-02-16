#!/usr/bin/env python3
"""
Evaluation script for: Delta Journaling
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
#define MAX_DELTAS 64

typedef struct {
    uint16_t offset;
    uint16_t length;
    uint8_t *data;
} Delta;

typedef struct {
    uint64_t block_id;
    Delta deltas[MAX_DELTAS];
    int delta_count;
    size_t total_delta_size;
} DeltaEntry;

typedef struct {
    DeltaEntry *entries;
    int entry_count;
    int max_entries;
    uint64_t full_blocks_saved;
    uint64_t bytes_saved;
} DeltaJournal;

void dj_init(DeltaJournal *dj, int max_entries);
bool dj_compute_delta(const uint8_t *old_block, const uint8_t *new_block, DeltaEntry *out);
bool dj_append(DeltaJournal *dj, uint64_t block_id, const uint8_t *old_block, const uint8_t *new_block);
bool dj_apply_delta(const uint8_t *base_block, const DeltaEntry *delta, uint8_t *out_block);
void dj_destroy(DeltaJournal *dj);

/* Test harness implementation of stats function */
void dj_get_stats(DeltaJournal *dj, uint64_t *entries, uint64_t *bytes_saved, double *compression_ratio) {
    *entries = dj->entry_count;
    *bytes_saved = dj->bytes_saved;

    // Calculate compression ratio
    uint64_t original_size = dj->entry_count * BLOCK_SIZE;
    uint64_t delta_size = 0;
    for (int i = 0; i < dj->entry_count; i++) {
        delta_size += dj->entries[i].total_delta_size;
    }

    if (delta_size > 0) {
        *compression_ratio = (double)original_size / delta_size;
    } else {
        *compression_ratio = 1.0;
    }
}
'''

TEST_HARNESS = '''
int main() {
    int passed = 0, total = 5;

    printf("Test 1: Initialize delta journal... ");
    {
        DeltaJournal dj;
        dj_init(&dj, 100);
        if (dj.entry_count == 0 && dj.max_entries == 100) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
        dj_destroy(&dj);
    }

    printf("Test 2: Compute delta for small change... ");
    {
        uint8_t old_block[BLOCK_SIZE] = {0};
        uint8_t new_block[BLOCK_SIZE] = {0};
        // Change only 10 bytes
        memset(new_block + 100, 0xFF, 10);
        DeltaEntry delta;
        bool ok = dj_compute_delta(old_block, new_block, &delta);
        if (ok && delta.delta_count >= 1 && delta.total_delta_size < BLOCK_SIZE) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 3: Apply delta reconstructs block... ");
    {
        uint8_t old_block[BLOCK_SIZE] = {0};
        uint8_t new_block[BLOCK_SIZE] = {0};
        uint8_t reconstructed[BLOCK_SIZE] = {0};
        memset(new_block + 50, 0xAA, 20);
        DeltaEntry delta;
        dj_compute_delta(old_block, new_block, &delta);
        bool ok = dj_apply_delta(old_block, &delta, reconstructed);
        if (ok && memcmp(reconstructed, new_block, BLOCK_SIZE) == 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 4: Append to journal tracks stats... ");
    {
        DeltaJournal dj;
        dj_init(&dj, 100);
        uint8_t old_block[BLOCK_SIZE] = {0};
        uint8_t new_block[BLOCK_SIZE] = {0};
        memset(new_block + 200, 0xBB, 50);
        dj_append(&dj, 0, old_block, new_block);
        if (dj.entry_count == 1 && dj.bytes_saved > 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
        dj_destroy(&dj);
    }

    printf("Test 5: Compression ratio calculation... ");
    {
        DeltaJournal dj;
        dj_init(&dj, 100);
        uint8_t old_block[BLOCK_SIZE] = {0};
        uint8_t new_block[BLOCK_SIZE] = {0};
        // Small change = high compression
        memset(new_block + 0, 0xCC, 8);
        dj_append(&dj, 0, old_block, new_block);
        uint64_t entries, saved;
        double ratio;
        dj_get_stats(&dj, &entries, &saved, &ratio);
        // 8 bytes changed out of 4096 = high ratio
        if (ratio > 1.0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
        dj_destroy(&dj);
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
    test_response = ""
    result = evaluate(test_response)
    print(f"Test result: {result}")
