#!/usr/bin/env python3
"""Evaluation script for: New Feature Development Question 08"""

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
#define HASH_BUCKETS 16
#define MAX_ENTRIES_PER_BUCKET 4
#define MAX_NAME_LEN 32

struct dir_index_entry {
    char name[MAX_NAME_LEN];
    uint32_t inode;
    bool valid;
};

struct dir_bucket {
    struct dir_index_entry entries[MAX_ENTRIES_PER_BUCKET];
    int count;
};

struct dir_index {
    struct dir_bucket buckets[HASH_BUCKETS];
    int total_entries;
};

__STUDENT_CODE__

int main() {
    struct dir_index idx;
    int passed = 0;
    int total = 9;

    idx_init(&idx);

    /* Test 1: Insert and lookup */
    idx_insert(&idx, "file.txt", 100);
    if (idx_lookup(&idx, "file.txt") == 100) {
        printf("Test 1 (insert/lookup): PASS\\n"); passed++;
    } else { printf("Test 1 (insert/lookup): FAIL\\n"); }

    /* Test 2: Multiple entries */
    idx_insert(&idx, "data.bin", 200);
    idx_insert(&idx, "readme.md", 300);
    if (idx_count(&idx) == 3) {
        printf("Test 2 (multiple): PASS\\n"); passed++;
    } else { printf("Test 2 (multiple): FAIL\\n"); }

    /* Test 3: Remove entry */
    idx_remove(&idx, "data.bin");
    if (idx_lookup(&idx, "data.bin") < 0 && idx_count(&idx) == 2) {
        printf("Test 3 (remove): PASS\\n"); passed++;
    } else { printf("Test 3 (remove): FAIL\\n"); }

    /* Test 4: Hash distribution */
    idx_init(&idx);
    for (int i = 0; i < 20; i++) {
        char name[32];
        snprintf(name, sizeof(name), "file_%d", i);
        idx_insert(&idx, name, 1000 + i);
    }
    if (idx_count(&idx) == 20 && idx_lookup(&idx, "file_15") == 1015) {
        printf("Test 4 (hash dist): PASS\\n"); passed++;
    } else { printf("Test 4 (hash dist): FAIL\\n"); }

    /* Test 5: Stress - 500 insert/lookup/remove operations */
    struct dir_index idx_stress;
    idx_init(&idx_stress);
    int stress_ok = 1;
    for (int i = 0; i < 500; i++) {
        /* Reset periodically to avoid overflow */
        if (i % 50 == 0) idx_init(&idx_stress);
        char name[MAX_NAME_LEN];
        snprintf(name, MAX_NAME_LEN, "stress%d", i % 40);
        idx_insert(&idx_stress, name, 5000 + i);
        if (idx_lookup(&idx_stress, name) != 5000 + i) stress_ok = 0;
    }
    if (stress_ok) { printf("Test 5 (stress): PASS\\n"); passed++; }
    else { printf("Test 5 (stress): FAIL\\n"); }

    /* Test 6: Fill to capacity (HASH_BUCKETS * MAX_ENTRIES_PER_BUCKET) */
    struct dir_index idx_full;
    idx_init(&idx_full);
    int max_capacity = HASH_BUCKETS * MAX_ENTRIES_PER_BUCKET;
    int full_ok = 1;
    for (int i = 0; i < max_capacity; i++) {
        char name[MAX_NAME_LEN];
        snprintf(name, MAX_NAME_LEN, "entry%d", i);
        int ret = idx_insert(&idx_full, name, 6000 + i);
        /* Some may fail due to bucket overflow, that's ok */
    }
    /* Verify count is reasonable */
    if (idx_count(&idx_full) > 0 && idx_count(&idx_full) <= max_capacity) {
        printf("Test 6 (capacity): PASS\\n"); passed++;
    } else { printf("Test 6 (capacity): FAIL\\n"); }

    /* Test 7: Update existing entry */
    struct dir_index idx_upd;
    idx_init(&idx_upd);
    idx_insert(&idx_upd, "update_me", 100);
    idx_insert(&idx_upd, "update_me", 999);  /* Update same name */
    if (idx_count(&idx_upd) == 1 && idx_lookup(&idx_upd, "update_me") == 999) {
        printf("Test 7 (update): PASS\\n"); passed++;
    } else { printf("Test 7 (update): FAIL\\n"); }

    /* Test 8: Lookup non-existent entry */
    struct dir_index idx_miss;
    idx_init(&idx_miss);
    idx_insert(&idx_miss, "exists", 100);
    int miss1 = idx_lookup(&idx_miss, "not_here");
    int miss2 = idx_lookup(&idx_miss, "also_missing");
    if (miss1 < 0 && miss2 < 0) {
        printf("Test 8 (missing): PASS\\n"); passed++;
    } else { printf("Test 8 (missing): FAIL\\n"); }

    /* Test 9: Remove and re-add (slot reuse) */
    struct dir_index idx_reuse;
    idx_init(&idx_reuse);
    for (int i = 0; i < 20; i++) {
        char name[MAX_NAME_LEN];
        snprintf(name, MAX_NAME_LEN, "reuse%d", i);
        idx_insert(&idx_reuse, name, 7000 + i);
    }
    for (int i = 0; i < 20; i++) {
        char name[MAX_NAME_LEN];
        snprintf(name, MAX_NAME_LEN, "reuse%d", i);
        idx_remove(&idx_reuse, name);
    }
    int reuse_ok = (idx_count(&idx_reuse) == 0);
    for (int i = 0; i < 20 && reuse_ok; i++) {
        char name[MAX_NAME_LEN];
        snprintf(name, MAX_NAME_LEN, "new%d", i);
        idx_insert(&idx_reuse, name, 8000 + i);
        if (idx_lookup(&idx_reuse, name) != 8000 + i) reuse_ok = 0;
    }
    if (reuse_ok && idx_count(&idx_reuse) == 20) {
        printf("Test 9 (reuse): PASS\\n"); passed++;
    } else { printf("Test 9 (reuse): FAIL\\n"); }

    printf("Score: %d/%d\\n", passed, total);

    /* Performance measurement */
    struct timespec perf_ts_start, perf_ts_end;
        clock_gettime(CLOCK_MONOTONIC, &perf_ts_start);
    for (int perf_i = 0; perf_i < 5000; perf_i++) {
        struct dir_index perf_idx;
        idx_init(&perf_idx);
        for (int j = 0; j < 30; j++) {
            char pname[MAX_NAME_LEN];
            snprintf(pname, MAX_NAME_LEN, "file%d_%d", perf_i % 100, j);
            idx_insert(&perf_idx, pname, 5000 + j);
        }
        for (int j = 0; j < 30; j++) {
            char pname[MAX_NAME_LEN];
            snprintf(pname, MAX_NAME_LEN, "file%d_%d", perf_i % 100, j);
            idx_lookup(&perf_idx, pname);
        }
        for (int j = 0; j < 15; j++) {
            char pname[MAX_NAME_LEN];
            snprintf(pname, MAX_NAME_LEN, "file%d_%d", perf_i % 100, j);
            idx_remove(&perf_idx, pname);
        }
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
