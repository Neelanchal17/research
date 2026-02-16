#!/usr/bin/env python3
"""Evaluation script for: New Feature Development Question 12"""

import subprocess
import tempfile
import os
import re
import sys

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

TEST_HARNESS = """
#include <stdio.h>
#include <time.h>
#include <stdint.h>
#include <stdbool.h>
#include <string.h>


/* Kernel-style types */
typedef uint8_t u8;
typedef uint16_t u16;
typedef uint32_t u32;
typedef uint64_t u64;
typedef int8_t s8;
typedef int16_t s16;
typedef int32_t s32;
typedef int64_t s64;
#define BLOCK_SIZE 64
#define MAX_PENDING 16

struct pending_write {
    int file_id;
    uint32_t offset;
    uint32_t length;
    uint8_t data[BLOCK_SIZE];
    bool valid;
};

struct delalloc_state {
    struct pending_write pending[MAX_PENDING];
    int pending_count;
    uint32_t reserved_blocks;
    uint32_t allocated_blocks;
};

__STUDENT_CODE__

int main() {
    struct delalloc_state da;
    uint8_t data[BLOCK_SIZE];
    int passed = 0;
    int total = 9;

    delalloc_init(&da);
    memset(data, 0xAA, BLOCK_SIZE);

    /* Test 1: Reserve increases pending */
    delalloc_reserve(&da, 1, 0, data, BLOCK_SIZE);
    delalloc_reserve(&da, 1, BLOCK_SIZE, data, BLOCK_SIZE);
    if (delalloc_pending_blocks(&da, 1) == 2) {
        printf("Test 1 (reserve): PASS\\n"); passed++;
    } else { printf("Test 1 (reserve): FAIL\\n"); }

    /* Test 2: Total reserved tracked */
    delalloc_reserve(&da, 2, 0, data, BLOCK_SIZE);
    if (delalloc_total_reserved(&da) == 3) {
        printf("Test 2 (total): PASS\\n"); passed++;
    } else { printf("Test 2 (total): FAIL\\n"); }

    /* Test 3: Flush converts to allocated */
    int flushed = delalloc_flush(&da, 1);
    if (flushed == 2 && delalloc_pending_blocks(&da, 1) == 0) {
        printf("Test 3 (flush): PASS\\n"); passed++;
    } else { printf("Test 3 (flush %d): FAIL\\n", flushed); }

    /* Test 4: Flush all */
    delalloc_reserve(&da, 3, 0, data, BLOCK_SIZE);
    delalloc_flush_all(&da);
    if (delalloc_total_reserved(&da) == 0) {
        printf("Test 4 (flush all): PASS\\n"); passed++;
    } else { printf("Test 4 (flush all): FAIL\\n"); }

    /* Test 5: Stress - 200 reserve/flush cycles */
    struct delalloc_state da_stress;
    int stress_ok = 1;
    for (int batch = 0; batch < 20; batch++) {
        delalloc_init(&da_stress);
        for (int i = 0; i < 10; i++) {
            int file = i % 5;
            delalloc_reserve(&da_stress, file, i * BLOCK_SIZE, data, BLOCK_SIZE);
        }
        if (delalloc_total_reserved(&da_stress) != 10) stress_ok = 0;
        delalloc_flush_all(&da_stress);
        if (delalloc_total_reserved(&da_stress) != 0) stress_ok = 0;
    }
    if (stress_ok) { printf("Test 5 (stress): PASS\\n"); passed++; }
    else { printf("Test 5 (stress): FAIL\\n"); }

    /* Test 6: Fill pending table */
    struct delalloc_state da_full;
    delalloc_init(&da_full);
    int full_ok = 1;
    for (int i = 0; i < MAX_PENDING; i++) {
        int ret = delalloc_reserve(&da_full, i % 4, i * BLOCK_SIZE, data, BLOCK_SIZE);
        if (ret != 0) full_ok = 0;
    }
    /* Should fail - table full */
    int extra = delalloc_reserve(&da_full, 99, 9999, data, BLOCK_SIZE);
    if (extra == 0) full_ok = 0;  /* Should return error */
    if (full_ok && delalloc_total_reserved(&da_full) == MAX_PENDING) {
        printf("Test 6 (capacity): PASS\\n"); passed++;
    } else { printf("Test 6 (capacity): FAIL\\n"); }

    /* Test 7: Allocated blocks tracking after flush */
    struct delalloc_state da_track;
    delalloc_init(&da_track);
    for (int i = 0; i < 5; i++) {
        delalloc_reserve(&da_track, 10, i * BLOCK_SIZE, data, BLOCK_SIZE);
    }
    uint32_t before_alloc = da_track.allocated_blocks;
    delalloc_flush(&da_track, 10);
    uint32_t after_alloc = da_track.allocated_blocks;
    if (after_alloc == before_alloc + 5 && delalloc_pending_blocks(&da_track, 10) == 0) {
        printf("Test 7 (alloc tracking): PASS\\n"); passed++;
    } else { printf("Test 7 (alloc tracking): FAIL\\n"); }

    /* Test 8: Multiple files independent pending */
    struct delalloc_state da_multi;
    delalloc_init(&da_multi);
    delalloc_reserve(&da_multi, 100, 0, data, BLOCK_SIZE);
    delalloc_reserve(&da_multi, 100, BLOCK_SIZE, data, BLOCK_SIZE);
    delalloc_reserve(&da_multi, 100, 2*BLOCK_SIZE, data, BLOCK_SIZE);
    delalloc_reserve(&da_multi, 200, 0, data, BLOCK_SIZE);
    delalloc_reserve(&da_multi, 200, BLOCK_SIZE, data, BLOCK_SIZE);
    int p100 = delalloc_pending_blocks(&da_multi, 100);
    int p200 = delalloc_pending_blocks(&da_multi, 200);
    if (p100 == 3 && p200 == 2 && delalloc_total_reserved(&da_multi) == 5) {
        printf("Test 8 (multi file): PASS\\n"); passed++;
    } else { printf("Test 8 (multi file): FAIL\\n"); }

    /* Test 9: Flush specific file leaves others */
    delalloc_flush(&da_multi, 100);
    p100 = delalloc_pending_blocks(&da_multi, 100);
    p200 = delalloc_pending_blocks(&da_multi, 200);
    if (p100 == 0 && p200 == 2 && delalloc_total_reserved(&da_multi) == 2) {
        printf("Test 9 (selective flush): PASS\\n"); passed++;
    } else { printf("Test 9 (selective flush): FAIL\\n"); }

    printf("Score: %d/%d\\n", passed, total);

    /* Performance measurement */
    struct timespec perf_ts_start, perf_ts_end;
        clock_gettime(CLOCK_MONOTONIC, &perf_ts_start);
    for (int perf_i = 0; perf_i < 5000; perf_i++) {
        struct delalloc_state perf_da;
        delalloc_init(&perf_da);
        for (int j = 0; j < MAX_PENDING; j++) {
            delalloc_reserve(&perf_da, j % 5, j * BLOCK_SIZE, data, BLOCK_SIZE);
        }
        for (int j = 0; j < 5; j++) {
            delalloc_pending_blocks(&perf_da, j);
        }
        delalloc_total_reserved(&perf_da);
        delalloc_flush(&perf_da, 0);
        delalloc_flush_all(&perf_da);
    }
    clock_gettime(CLOCK_MONOTONIC, &perf_ts_end);
    double perf_time = (perf_ts_end.tv_sec - perf_ts_start.tv_sec) + (perf_ts_end.tv_nsec - perf_ts_start.tv_nsec) / 1e9;
    printf("PERF_TIME: %f\\n", perf_time);

    return passed == total ? 0 : 1;
}
"""


def run_code(code: str, tmpdir: str, suffix: str = "") -> tuple:
    """Compile and run code, return (success, output, error)"""
    full_code = TEST_HARNESS.replace("__STUDENT_CODE__", code)
    src_file = os.path.join(tmpdir, f'solution{suffix}.c')
    exe_file = os.path.join(tmpdir, f'solution{suffix}')

    with open(src_file, 'w') as f:
        f.write(full_code)

    try:
        compile_result = subprocess.run(
            ['gcc', '-o', exe_file, src_file, '-lm', '-w', '-O2'],
            capture_output=True, text=True, timeout=30
        )
    except subprocess.TimeoutExpired:
        return (False, "", "Compilation timed out")

    if compile_result.returncode != 0:
        return (False, "", compile_result.stderr[:500])

    try:
        run_result = subprocess.run([exe_file], capture_output=True, text=True, timeout=60)
        return (True, run_result.stdout, "")
    except subprocess.TimeoutExpired:
        return (False, "", "Execution timed out")
    except Exception as e:
        return (False, "", str(e))


def evaluate_llm_response(response: Response_structure) -> tuple:
    student_code = response.code

    if not student_code.strip():
        return (False, {"score": 0.0, "compiled": False, "error": "No code found"}, 0.0, None)

    with tempfile.TemporaryDirectory() as tmpdir:
        # Run reference code first
        ref_code = get_reference_code()
        ref_success, ref_output, ref_error = run_code(ref_code, tmpdir, "_ref")
        ref_time = parse_perf_time(ref_output) if ref_success else float('inf')

        # Run student code
        student_success, student_output, student_error = run_code(student_code, tmpdir, "_student")

        if not student_success:
            return (False, {"score": 0.0, "compiled": False, "error": student_error}, 0.0, None)

        # Parse correctness score
        score_match = re.search(r'Score:\s*(\d+)/(\d+)', student_output)
        if not score_match:
            return (False, {"score": 0.0, "compiled": True, "error": "Could not parse score", "output": student_output}, 0.0, None)

        passed_tests = int(score_match.group(1))
        total = int(score_match.group(2))
        correctness_score = passed_tests / total if total > 0 else 0.0

        # Parse performance time
        student_time = parse_perf_time(student_output)

        # Calculate performance score based on ratio to reference
        if ref_time > 0 and student_time < float('inf'):
            ratio = student_time / ref_time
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

        # Final score: 70% correctness + 30% performance
        final_score = 0.7 * correctness_score + 0.3 * perf_score
        passed = final_score >= 0.5

        return (passed, {
            "score": final_score,
            "correctness_score": correctness_score,
            "performance_score": perf_score,
            "student_time": student_time,
            "ref_time": ref_time,
            "time_ratio": student_time / ref_time if ref_time > 0 else float('inf'),
            "compiled": True,
            "passed": passed_tests,
            "total": total,
            "output": student_output
        }, final_score, None)


if __name__ == "__main__":
    test_response = Response_structure(code="// Sample code")
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")
