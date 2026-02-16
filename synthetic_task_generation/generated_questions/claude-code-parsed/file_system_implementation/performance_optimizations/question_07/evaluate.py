#!/usr/bin/env python3
"""Evaluation script for: Performance Optimizations Question 07"""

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
#include <stdint.h>
#include <stdbool.h>
#include <string.h>
#include <time.h>


/* Kernel-style types */
typedef uint8_t u8;
typedef uint16_t u16;
typedef uint32_t u32;
typedef uint64_t u64;
typedef int8_t s8;
typedef int16_t s16;
typedef int32_t s32;
typedef int64_t s64;
#define CACHE_SIZE 32
#define MAX_CHILDREN 8

struct inode_entry {
    uint32_t inum;
    uint32_t parent;
    uint32_t children[MAX_CHILDREN];
    int child_count;
    bool valid;
    bool prefetched;
};

struct prefetch_cache {
    struct inode_entry entries[CACHE_SIZE];
    int hits;
    int misses;
    int prefetch_count;
};

__STUDENT_CODE__

int main() {
    struct prefetch_cache pc;
    int passed = 0;

    prefetch_init(&pc);

    /* Test 1: Load with prefetch triggers child loading */
    uint32_t children[] = {10, 11, 12, 13};
    prefetch_load(&pc, 1, 0, children, 4);
    struct inode_entry *e = prefetch_get(&pc, 10);
    if (e && e->prefetched) {
        printf("Test 1 (child prefetch): PASS\\n"); passed++;
    } else { printf("Test 1 (child prefetch): FAIL\\n"); }

    /* Test 2: Prefetched access counts as hit */
    pc.hits = 0;
    pc.misses = 0;
    prefetch_access(&pc, 11);
    if (pc.hits == 1 && pc.misses == 0) {
        printf("Test 2 (hit count): PASS\\n"); passed++;
    } else { printf("Test 2 (hit count): FAIL\\n"); }

    /* Test 3: Non-prefetched access counts as miss */
    prefetch_access(&pc, 99);
    if (pc.misses == 1) {
        printf("Test 3 (miss count): PASS\\n"); passed++;
    } else { printf("Test 3 (miss count): FAIL\\n"); }

    /* Test 4: Hit rate calculation */
    prefetch_init(&pc);
    uint32_t c1[] = {20, 21, 22};
    prefetch_load(&pc, 2, 0, c1, 3);
    prefetch_access(&pc, 20);
    prefetch_access(&pc, 21);
    prefetch_access(&pc, 22);
    prefetch_access(&pc, 99);  /* Miss */
    float hit_rate = (float)pc.hits / (pc.hits + pc.misses);
    if (hit_rate >= 0.75) {
        printf("Test 4 (hit rate %.2f): PASS\\n", hit_rate); passed++;
    } else { printf("Test 4 (hit rate %.2f): FAIL\\n", hit_rate); }

    printf("Score: %d/4\\n", passed);

    /* Performance measurement */
    struct timespec perf_ts_start, perf_ts_end;
        clock_gettime(CLOCK_MONOTONIC, &perf_ts_start);
    for (int perf_i = 0; perf_i < 20000; perf_i++) {
        prefetch_init(&pc);
        uint32_t ch[MAX_CHILDREN];
        for (int j = 0; j < 10; j++) {
            for (int k = 0; k < MAX_CHILDREN; k++) ch[k] = j * 10 + k;
            prefetch_load(&pc, j, 0, ch, MAX_CHILDREN);
            for (int k = 0; k < MAX_CHILDREN; k++) {
                prefetch_access(&pc, j * 10 + k);
            }
        }
    }
    clock_gettime(CLOCK_MONOTONIC, &perf_ts_end);
    double perf_time = (perf_ts_end.tv_sec - perf_ts_start.tv_sec) + (perf_ts_end.tv_nsec - perf_ts_start.tv_nsec) / 1e9;
    printf("PERF_TIME: %f\\n", perf_time);

    return passed >= 3 ? 0 : 1;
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
