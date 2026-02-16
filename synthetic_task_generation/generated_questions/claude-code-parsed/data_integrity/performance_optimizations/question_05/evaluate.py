#!/usr/bin/env python3
"""
Evaluation script for: Performance Optimizations Question 5: Incremental Checksum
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

#define BLOCK_SIZE 4096

typedef uint8_t u8;
typedef uint32_t u32;
'''

TEST_HARNESS = '''
int main() {
    int passed = 0;

    /* Test 1: Full checksum of all zeros */
    u8 zeros[16] = {0};
    if (compute_full_checksum(zeros, 16) == 0) {
        printf("Test 1 (all zeros): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (all zeros): FAIL\\n");
    }

    /* Test 2: Full checksum of pattern */
    u8 data2[8] = {0x12, 0x34, 0x56, 0x78, 0x9A, 0xBC, 0xDE, 0xF0};
    u32 expected2 = 0x12345678 ^ 0x9ABCDEF0;
    if (compute_full_checksum(data2, 8) == expected2) {
        printf("Test 2 (checksum pattern): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (checksum pattern): FAIL\\n");
    }

    /* Test 3: Incremental update matches full recompute */
    u8 block[BLOCK_SIZE];
    for (int i = 0; i < BLOCK_SIZE; i++) block[i] = (u8)(i & 0xFF);
    u32 full_cs = compute_full_checksum(block, BLOCK_SIZE);

    u8 old_data[8], new_data[8];
    memcpy(old_data, block + 100, 8);
    for (int i = 0; i < 8; i++) new_data[i] = 0xAA;

    u32 incr_cs = update_checksum_incremental(full_cs, old_data, new_data, 8, 100);
    memcpy(block + 100, new_data, 8);
    u32 verify_cs = compute_full_checksum(block, BLOCK_SIZE);

    if (incr_cs == verify_cs) {
        printf("Test 3 (incremental matches full): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (incremental matches full): FAIL (got %u, expected %u)\\n", incr_cs, verify_cs);
    }

    /* Test 4: update_checksum_range correctness */
    u8 block2[BLOCK_SIZE];
    for (int i = 0; i < BLOCK_SIZE; i++) block2[i] = (u8)((i * 7) & 0xFF);
    u32 cs2 = compute_full_checksum(block2, BLOCK_SIZE);

    u8 replacement[16];
    for (int i = 0; i < 16; i++) replacement[i] = 0x55;
    u32 new_cs = update_checksum_range(block2, cs2, 200, replacement, 16);
    u32 verify_cs2 = compute_full_checksum(block2, BLOCK_SIZE);

    if (new_cs == verify_cs2) {
        printf("Test 4 (range update): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (range update): FAIL\\n");
    }

    /* Test 5: Multiple incremental updates */
    u8 block3[BLOCK_SIZE];
    memset(block3, 0, BLOCK_SIZE);
    u32 cs3 = compute_full_checksum(block3, BLOCK_SIZE);

    u8 patch1[4] = {0x11, 0x22, 0x33, 0x44};
    u8 patch2[4] = {0x55, 0x66, 0x77, 0x88};
    u8 zero4[4] = {0, 0, 0, 0};

    cs3 = update_checksum_incremental(cs3, zero4, patch1, 4, 0);
    memcpy(block3, patch1, 4);
    cs3 = update_checksum_incremental(cs3, zero4, patch2, 4, 100);
    memcpy(block3 + 100, patch2, 4);

    u32 verify_cs3 = compute_full_checksum(block3, BLOCK_SIZE);
    if (cs3 == verify_cs3) {
        printf("Test 5 (multiple updates): PASS\\n");
        passed++;
    } else {
        printf("Test 5 (multiple updates): FAIL\\n");
    }

    /* Test 6: Large update at end of block */
    u8 block4[BLOCK_SIZE];
    for (int i = 0; i < BLOCK_SIZE; i++) block4[i] = (u8)(i % 256);
    u32 cs4 = compute_full_checksum(block4, BLOCK_SIZE);

    u8 end_patch[256];
    for (int i = 0; i < 256; i++) end_patch[i] = 0xCC;
    u32 cs4_new = update_checksum_range(block4, cs4, BLOCK_SIZE - 256, end_patch, 256);
    u32 verify_cs4 = compute_full_checksum(block4, BLOCK_SIZE);

    if (cs4_new == verify_cs4) {
        printf("Test 6 (end of block update): PASS\\n");
        passed++;
    } else {
        printf("Test 6 (end of block update): FAIL\\n");
    }

    /* Test 7: Overwrite same location multiple times */
    u8 block5[BLOCK_SIZE];
    memset(block5, 0xAB, BLOCK_SIZE);
    u32 cs5 = compute_full_checksum(block5, BLOCK_SIZE);

    u8 val1[4] = {0x00, 0x00, 0x00, 0x01};
    u8 val2[4] = {0x00, 0x00, 0x00, 0x02};
    u8 val3[4] = {0x00, 0x00, 0x00, 0x03};
    u8 orig[4] = {0xAB, 0xAB, 0xAB, 0xAB};

    cs5 = update_checksum_incremental(cs5, orig, val1, 4, 0);
    memcpy(block5, val1, 4);
    cs5 = update_checksum_incremental(cs5, val1, val2, 4, 0);
    memcpy(block5, val2, 4);
    cs5 = update_checksum_incremental(cs5, val2, val3, 4, 0);
    memcpy(block5, val3, 4);

    u32 verify_cs5 = compute_full_checksum(block5, BLOCK_SIZE);
    if (cs5 == verify_cs5) {
        printf("Test 7 (repeated overwrites): PASS\\n");
        passed++;
    } else {
        printf("Test 7 (repeated overwrites): FAIL\\n");
    }

    printf("Score: %d/7\\n", passed);

    /* Performance measurement */
    struct timespec perf_ts_start, perf_ts_end;
        clock_gettime(CLOCK_MONOTONIC, &perf_ts_start);
    u8 perf_block[BLOCK_SIZE];
    for (int i = 0; i < BLOCK_SIZE; i++) perf_block[i] = (u8)(i & 0xFF);

    for (int iter = 0; iter < 10000; iter++) {
        u32 cs = compute_full_checksum(perf_block, BLOCK_SIZE);

        /* Simulate 10 small updates per iteration */
        for (int upd = 0; upd < 10; upd++) {
            size_t off = (upd * 100) % (BLOCK_SIZE - 8);
            off = off - (off % 4);  /* Align to 4 */
            u8 old_d[8], new_d[8];
            memcpy(old_d, perf_block + off, 8);
            for (int b = 0; b < 8; b++) new_d[b] = (u8)((iter + upd + b) & 0xFF);
            cs = update_checksum_incremental(cs, old_d, new_d, 8, off);
            memcpy(perf_block + off, new_d, 8);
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
