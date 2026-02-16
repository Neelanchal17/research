#!/usr/bin/env python3
"""
Evaluation script for: Performance Optimizations Question 6: Batch Verification
Compiles and runs the student's C code with the test harness.
Scoring: 70% correctness + 30% performance
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from output_structure import Response_structure
import re
import subprocess
import tempfile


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
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include <stdbool.h>
#include <time.h>

#define MAX_BATCH_SIZE 64
#define BLOCK_SIZE 512

typedef uint8_t u8;
typedef uint32_t u32;
typedef uint64_t sector_t;

typedef struct {
    sector_t sector;
    u8 data[BLOCK_SIZE];
    u32 stored_checksum;
    bool valid;
    bool processed;
} VerifyItem;

typedef struct {
    VerifyItem items[MAX_BATCH_SIZE];
    int count;
    int batch_size;
} BatchVerifier;
'''

TEST_HARNESS = '''
/* Helper to compute expected checksum */
static u32 test_compute_cs(const u8 *data, size_t len) {
    u32 result = 0;
    for (size_t i = 0; i + 4 <= len; i += 4) {
        u32 chunk = ((u32)data[i] << 24) | ((u32)data[i+1] << 16) |
                    ((u32)data[i+2] << 8) | ((u32)data[i+3]);
        result ^= chunk;
    }
    return result;
}

int main() {
    int passed = 0;
    BatchVerifier bv;

    /* Test 1: Initialize and check empty state */
    batch_init(&bv, 8);
    if (bv.count == 0 && bv.batch_size == 8) {
        printf("Test 1 (init): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (init): FAIL\\n");
    }

    /* Test 2: Queue single item */
    u8 data1[BLOCK_SIZE];
    for (int i = 0; i < BLOCK_SIZE; i++) data1[i] = (u8)(i & 0xFF);
    u32 cs1 = test_compute_cs(data1, BLOCK_SIZE);
    bool q1 = batch_queue(&bv, 100, data1, cs1);
    if (q1 && bv.count == 1) {
        printf("Test 2 (queue one): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (queue one): FAIL\\n");
    }

    /* Test 3: Flush and verify valid item */
    int valid_count = batch_flush(&bv);
    bool is_valid;
    bool found = batch_get_result(&bv, 100, &is_valid);
    if (valid_count == 1 && found && is_valid) {
        printf("Test 3 (flush valid): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (flush valid): FAIL\\n");
    }

    /* Test 4: Detect invalid checksum */
    batch_reset(&bv);
    u8 data2[BLOCK_SIZE];
    for (int i = 0; i < BLOCK_SIZE; i++) data2[i] = 0xAA;
    batch_queue(&bv, 200, data2, 0xDEADBEEF);  /* Wrong checksum */
    batch_flush(&bv);
    found = batch_get_result(&bv, 200, &is_valid);
    if (found && !is_valid) {
        printf("Test 4 (invalid checksum): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (invalid checksum): FAIL\\n");
    }

    /* Test 5: Auto-flush when batch_size reached */
    batch_reset(&bv);
    batch_init(&bv, 4);
    u8 data3[BLOCK_SIZE];
    memset(data3, 0x55, BLOCK_SIZE);
    u32 cs3 = test_compute_cs(data3, BLOCK_SIZE);
    for (int i = 0; i < 4; i++) {
        batch_queue(&bv, 300 + i, data3, cs3);
    }
    /* After queueing 4 items with batch_size=4, should auto-flush */
    found = batch_get_result(&bv, 300, &is_valid);
    if (found && is_valid) {
        printf("Test 5 (auto-flush): PASS\\n");
        passed++;
    } else {
        printf("Test 5 (auto-flush): FAIL\\n");
    }

    /* Test 6: Multiple items mixed valid/invalid */
    batch_reset(&bv);
    batch_init(&bv, 16);
    u8 data4[BLOCK_SIZE];
    for (int i = 0; i < 10; i++) {
        for (int j = 0; j < BLOCK_SIZE; j++) data4[j] = (u8)((i + j) & 0xFF);
        u32 cs = test_compute_cs(data4, BLOCK_SIZE);
        /* Make every other one invalid */
        if (i % 2 == 1) cs = ~cs;
        batch_queue(&bv, 400 + i, data4, cs);
    }
    int flushed = batch_flush(&bv);
    if (flushed == 5) {  /* 5 valid, 5 invalid */
        printf("Test 6 (mixed batch): PASS\\n");
        passed++;
    } else {
        printf("Test 6 (mixed batch): FAIL (got %d valid)\\n", flushed);
    }

    /* Test 7: Get result for non-existent sector */
    bool dummy;
    if (!batch_get_result(&bv, 9999, &dummy)) {
        printf("Test 7 (not found): PASS\\n");
        passed++;
    } else {
        printf("Test 7 (not found): FAIL\\n");
    }

    printf("Score: %d/7\\n", passed);

    /* Performance measurement */
    struct timespec perf_ts_start, perf_ts_end;
        clock_gettime(CLOCK_MONOTONIC, &perf_ts_start);
    BatchVerifier perf_bv;
    u8 perf_data[BLOCK_SIZE];

    for (int iter = 0; iter < 5000; iter++) {
        batch_init(&perf_bv, MAX_BATCH_SIZE);

        /* Queue a full batch */
        for (int i = 0; i < MAX_BATCH_SIZE; i++) {
            for (int j = 0; j < BLOCK_SIZE; j++) {
                perf_data[j] = (u8)((iter + i + j) & 0xFF);
            }
            u32 cs = compute_checksum(perf_data, BLOCK_SIZE);
            batch_queue(&perf_bv, iter * MAX_BATCH_SIZE + i, perf_data, cs);
        }

        /* Query results */
        bool v;
        for (int i = 0; i < MAX_BATCH_SIZE; i++) {
            batch_get_result(&perf_bv, iter * MAX_BATCH_SIZE + i, &v);
        }
    }
    clock_gettime(CLOCK_MONOTONIC, &perf_ts_end);
    double perf_time = (perf_ts_end.tv_sec - perf_ts_start.tv_sec) + (perf_ts_end.tv_nsec - perf_ts_start.tv_nsec) / 1e9;
    printf("PERF_TIME: %f\\n", perf_time);

    return passed >= 5 ? 0 : 1;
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


def run_code(code: str, tmpdir: str, suffix: str = "") -> tuple:
    """Compile and run code, return (success, output, error)"""
    full_code = HEADER_CODE + '\n' + code + '\n' + TEST_HARNESS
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
    response_str = response.code

    """Evaluate the student's C code implementation."""
    student_code = extract_c_code(response_str)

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
    # Simple test
    test_response = Response_structure(code="test code")
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")
