#!/usr/bin/env python3
"""Evaluation script for: New Feature Development Question 09"""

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
#define MAX_BLOCKS 32

struct extent {
    uint32_t logical_start;
    uint32_t physical_block;
    uint32_t length;
    bool valid;
};

struct sparse_file {
    struct extent extents[16];
    int extent_count;
    uint32_t file_size;
    uint32_t blocks_allocated;
};

__STUDENT_CODE__

int main() {
    struct sparse_file sf;
    int passed = 0;
    int total = 9;

    sparse_init(&sf);

    /* Test 1: Write creates extent */
    sparse_write(&sf, 0, 5, 100);  /* Blocks 0-4 at physical 100-104 */
    if (sparse_lookup(&sf, 2) == 102) {
        printf("Test 1 (write extent): PASS\\n"); passed++;
    } else { printf("Test 1 (write extent): FAIL\\n"); }

    /* Test 2: Unwritten blocks are holes */
    sparse_write(&sf, 10, 3, 200);  /* Blocks 10-12, leaving 5-9 as hole */
    if (sparse_is_hole(&sf, 7)) {
        printf("Test 2 (detect hole): PASS\\n"); passed++;
    } else { printf("Test 2 (detect hole): FAIL\\n"); }

    /* Test 3: Punch hole in existing data */
    sparse_punch_hole(&sf, 1, 2);  /* Remove blocks 1-2 */
    if (sparse_is_hole(&sf, 1) && !sparse_is_hole(&sf, 0)) {
        printf("Test 3 (punch hole): PASS\\n"); passed++;
    } else { printf("Test 3 (punch hole): FAIL\\n"); }

    /* Test 4: Allocated count excludes holes */
    uint32_t allocated = sparse_get_allocated(&sf);
    if (allocated < 8) {  /* Should be less than 8 (5+3) due to punch */
        printf("Test 4 (allocated %u): PASS\\n", allocated); passed++;
    } else { printf("Test 4 (allocated %u): FAIL\\n", allocated); }

    /* Test 5: Stress - 200 extent operations with fresh init each batch */
    struct sparse_file sf_stress;
    int stress_ok = 1;
    for (int batch = 0; batch < 20; batch++) {
        sparse_init(&sf_stress);
        for (int i = 0; i < 10; i++) {
            /* Use block * BLOCK_SIZE as offset since impl divides by BLOCK_SIZE */
            sparse_write(&sf_stress, i * BLOCK_SIZE, 1, 1000 + batch * 100 + i);
            int phys = sparse_lookup(&sf_stress, i);
            if (phys != 1000 + batch * 100 + i) stress_ok = 0;
        }
    }
    if (stress_ok) { printf("Test 5 (stress): PASS\\n"); passed++; }
    else { printf("Test 5 (stress): FAIL\\n"); }

    /* Test 6: Large extent */
    struct sparse_file sf_large;
    sparse_init(&sf_large);
    sparse_write(&sf_large, 0, 100, 5000);  /* Large extent */
    int large_ok = 1;
    for (int b = 0; b < 100; b++) {
        if (sparse_lookup(&sf_large, b) != 5000 + b) large_ok = 0;
        if (sparse_is_hole(&sf_large, b)) large_ok = 0;
    }
    if (sparse_is_hole(&sf_large, 100)) {  /* Beyond extent should be hole */
        if (large_ok) { printf("Test 6 (large extent): PASS\\n"); passed++; }
        else { printf("Test 6 (large extent): FAIL\\n"); }
    } else { printf("Test 6 (large extent): FAIL\\n"); }

    /* Test 7: Multiple sequential extents (within extent limit) */
    struct sparse_file sf_multi;
    sparse_init(&sf_multi);
    sparse_write(&sf_multi, 0 * BLOCK_SIZE, 3, 100);     /* Blocks 0-2 */
    sparse_write(&sf_multi, 5 * BLOCK_SIZE, 3, 200);     /* Blocks 5-7 */
    int multi_ok = 1;
    if (sparse_lookup(&sf_multi, 0) != 100) multi_ok = 0;
    if (sparse_lookup(&sf_multi, 1) != 101) multi_ok = 0;
    if (sparse_lookup(&sf_multi, 5) != 200) multi_ok = 0;
    if (!sparse_is_hole(&sf_multi, 3)) multi_ok = 0;  /* Gap should be hole */
    if (multi_ok) { printf("Test 7 (multi extent): PASS\\n"); passed++; }
    else { printf("Test 7 (multi extent): FAIL\\n"); }

    /* Test 8: Punch entire extent */
    struct sparse_file sf_punch_all;
    sparse_init(&sf_punch_all);
    sparse_write(&sf_punch_all, 0, 5, 400);
    uint32_t before = sparse_get_allocated(&sf_punch_all);
    sparse_punch_hole(&sf_punch_all, 0, 5);  /* Punch all blocks */
    uint32_t after = sparse_get_allocated(&sf_punch_all);
    if (after < before && sparse_is_hole(&sf_punch_all, 0) && sparse_is_hole(&sf_punch_all, 4)) {
        printf("Test 8 (punch all): PASS\\n"); passed++;
    } else { printf("Test 8 (punch all): FAIL\\n"); }

    /* Test 9: Verify allocated tracking */
    struct sparse_file sf_track;
    sparse_init(&sf_track);
    sparse_write(&sf_track, 0, 10, 500);  /* 10 blocks */
    sparse_write(&sf_track, 20, 5, 600);   /* 5 more blocks */
    if (sparse_get_allocated(&sf_track) == 15) {
        printf("Test 9 (tracking): PASS\\n"); passed++;
    } else { printf("Test 9 (tracking): FAIL (got %u)\\n", sparse_get_allocated(&sf_track)); }

    printf("Score: %d/%d\\n", passed, total);

    /* Performance measurement */
    struct timespec perf_ts_start, perf_ts_end;
        clock_gettime(CLOCK_MONOTONIC, &perf_ts_start);
    for (int perf_i = 0; perf_i < 5000; perf_i++) {
        struct sparse_file perf_sf;
        sparse_init(&perf_sf);
        for (int j = 0; j < 10; j++) {
            sparse_write(&perf_sf, j * BLOCK_SIZE, 1, 1000 + perf_i * 100 + j);
        }
        for (int j = 0; j < 10; j++) {
            sparse_lookup(&perf_sf, j);
            sparse_is_hole(&perf_sf, j);
        }
        sparse_punch_hole(&perf_sf, 2, 3);
        sparse_get_allocated(&perf_sf);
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
