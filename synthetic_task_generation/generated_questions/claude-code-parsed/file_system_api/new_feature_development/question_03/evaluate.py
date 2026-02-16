#!/usr/bin/env python3
"""
Evaluation script - transformed for test_eval_unified.py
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
    """Parse performance time from output."""
    match = re.search(r'PERF_TIME:\s*([\d.]+)', output)
    if match:
        return float(match.group(1))
    return float('inf')


TEST_HARNESS = """
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdbool.h>
#include <stdint.h>
#include <sys/types.h>
#include <time.h>

#define BLOCK_SIZE 4096
#define MAX_BLOCKS 1024

typedef struct {
    bool allocated[MAX_BLOCKS];
    size_t file_size;
} sparse_file_t;

__STUDENT_CODE__

int main() {
    int passed = 0;
    sparse_file_t sf;

    /* Test 1: Initial file is all holes */
    sparse_init(&sf, 10 * BLOCK_SIZE);
    if (sparse_is_hole(&sf, 0) && sparse_allocated_size(&sf) == 0) {
        printf("Test 1 (initial holes): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (initial holes): FAIL\\n");
    }

    /* Test 2: Write creates data region */
    sparse_write(&sf, 0, BLOCK_SIZE);  /* Write first block */
    if (!sparse_is_hole(&sf, 0) && sparse_is_hole(&sf, BLOCK_SIZE)) {
        printf("Test 2 (write data): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (write data): FAIL\\n");
    }

    /* Test 3: Seek data */
    sparse_write(&sf, 5 * BLOCK_SIZE, BLOCK_SIZE);  /* Write block 5 */
    off_t data_pos = sparse_seek_data(&sf, 2 * BLOCK_SIZE);
    if (data_pos == 5 * BLOCK_SIZE) {
        printf("Test 3 (seek data): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (seek data): FAIL (pos=%ld)\\n", (long)data_pos);
    }

    /* Test 4: Seek hole */
    off_t hole_pos = sparse_seek_hole(&sf, 0);
    if (hole_pos == BLOCK_SIZE) {  /* Hole starts after first block */
        printf("Test 4 (seek hole): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (seek hole): FAIL (pos=%ld)\\n", (long)hole_pos);
    }

    /* Test 5: Punch hole */
    sparse_punch_hole(&sf, 0, BLOCK_SIZE);  /* Deallocate first block */
    if (sparse_is_hole(&sf, 0)) {
        printf("Test 5 (punch hole): PASS\\n");
        passed++;
    } else {
        printf("Test 5 (punch hole): FAIL\\n");
    }

    /* Test 6: Allocated size */
    size_t alloc = sparse_allocated_size(&sf);
    if (alloc == BLOCK_SIZE) {  /* Only block 5 allocated now */
        printf("Test 6 (allocated size): PASS\\n");
        passed++;
    } else {
        printf("Test 6 (allocated size): FAIL (size=%zu)\\n", alloc);
    }

    /* Test 7: Seek data at end of file */
    data_pos = sparse_seek_data(&sf, 8 * BLOCK_SIZE);
    if (data_pos == sf.file_size) {
        printf("Test 7 (seek data past end): PASS\\n");
        passed++;
    } else {
        printf("Test 7 (seek data past end): FAIL\\n");
    }

    /* Test 8: Write at offset 0 again (overwrite) */
    sparse_write(&sf, 0, BLOCK_SIZE);
    if (!sparse_is_hole(&sf, 0)) {
        printf("Test 8 (write overwrite): PASS\\n");
        passed++;
    } else {
        printf("Test 8 (write overwrite): FAIL\\n");
    }

    /* Test 9: Punch hole with negative offset handling */
    sparse_file_t sf2;
    sparse_init(&sf2, 5 * BLOCK_SIZE);
    sparse_write(&sf2, 0, 2 * BLOCK_SIZE);
    sparse_punch_hole(&sf2, BLOCK_SIZE, BLOCK_SIZE);
    if (sparse_is_hole(&sf2, BLOCK_SIZE) && !sparse_is_hole(&sf2, 0)) {
        printf("Test 9 (punch middle hole): PASS\\n");
        passed++;
    } else {
        printf("Test 9 (punch middle hole): FAIL\\n");
    }

    /* Test 10: Seek hole when file is all data */
    sparse_file_t sf3;
    sparse_init(&sf3, 2 * BLOCK_SIZE);
    sparse_write(&sf3, 0, 2 * BLOCK_SIZE);
    hole_pos = sparse_seek_hole(&sf3, 0);
    if (hole_pos == sf3.file_size) {
        printf("Test 10 (seek hole all data): PASS\\n");
        passed++;
    } else {
        printf("Test 10 (seek hole all data): FAIL\\n");
    }

    /* Test 11: Stress test - 500 write/punch operations */
    sparse_file_t sf4;
    sparse_init(&sf4, 200 * BLOCK_SIZE);
    int stress_ok = 1;
    /* Write every other block */
    for (int i = 0; i < 100; i++) {
        sparse_write(&sf4, i * 2 * BLOCK_SIZE, BLOCK_SIZE);
    }
    /* Punch every 4th block that was written */
    for (int i = 0; i < 25; i++) {
        sparse_punch_hole(&sf4, i * 8 * BLOCK_SIZE, BLOCK_SIZE);
    }
    /* Verify allocated size is correct: 100 written - 25 punched = 75 blocks */
    size_t expected_alloc = 75 * BLOCK_SIZE;
    if (sparse_allocated_size(&sf4) == expected_alloc) {
        printf("Test 11 (stress 500 ops): PASS\\n");
        passed++;
    } else {
        printf("Test 11 (stress 500 ops): FAIL (alloc=%zu, expected=%zu)\\n",
               sparse_allocated_size(&sf4), expected_alloc);
    }

    /* Test 12: Alternating data/hole pattern - seek correctness */
    sparse_file_t sf5;
    sparse_init(&sf5, 10 * BLOCK_SIZE);
    /* Create pattern: data, hole, data, hole, data, hole, data, hole, data, hole */
    for (int i = 0; i < 5; i++) {
        sparse_write(&sf5, i * 2 * BLOCK_SIZE, BLOCK_SIZE);
    }
    int pattern_ok = 1;
    /* Verify seek_data finds all data regions */
    off_t pos = 0;
    for (int i = 0; i < 5 && pattern_ok; i++) {
        off_t found = sparse_seek_data(&sf5, pos);
        if (found != (off_t)(i * 2 * BLOCK_SIZE)) pattern_ok = 0;
        pos = found + BLOCK_SIZE;
    }
    /* Verify seek_hole finds all holes */
    pos = 0;
    for (int i = 0; i < 5 && pattern_ok; i++) {
        off_t found = sparse_seek_hole(&sf5, pos);
        if (found != (off_t)(i * 2 * BLOCK_SIZE + BLOCK_SIZE)) pattern_ok = 0;
        pos = found + BLOCK_SIZE;
    }
    if (pattern_ok) {
        printf("Test 12 (alternating pattern): PASS\\n");
        passed++;
    } else {
        printf("Test 12 (alternating pattern): FAIL\\n");
    }

    /* Test 13: Punch hole that spans multiple blocks */
    sparse_file_t sf6;
    sparse_init(&sf6, 20 * BLOCK_SIZE);
    sparse_write(&sf6, 0, 20 * BLOCK_SIZE);  /* All data */
    sparse_punch_hole(&sf6, 5 * BLOCK_SIZE, 10 * BLOCK_SIZE);  /* Punch middle 10 blocks */
    int multi_ok = 1;
    /* Blocks 0-4 should be data */
    for (int i = 0; i < 5 && multi_ok; i++) {
        if (sparse_is_hole(&sf6, i * BLOCK_SIZE)) multi_ok = 0;
    }
    /* Blocks 5-14 should be holes */
    for (int i = 5; i < 15 && multi_ok; i++) {
        if (!sparse_is_hole(&sf6, i * BLOCK_SIZE)) multi_ok = 0;
    }
    /* Blocks 15-19 should be data */
    for (int i = 15; i < 20 && multi_ok; i++) {
        if (sparse_is_hole(&sf6, i * BLOCK_SIZE)) multi_ok = 0;
    }
    if (multi_ok && sparse_allocated_size(&sf6) == 10 * BLOCK_SIZE) {
        printf("Test 13 (multi-block punch): PASS\\n");
        passed++;
    } else {
        printf("Test 13 (multi-block punch): FAIL\\n");
    }

    /* Test 14: Write that extends file size */
    sparse_file_t sf7;
    sparse_init(&sf7, 5 * BLOCK_SIZE);
    sparse_write(&sf7, 8 * BLOCK_SIZE, BLOCK_SIZE);  /* Write beyond original size */
    int extend_ok = (sf7.file_size >= 9 * BLOCK_SIZE);
    extend_ok = extend_ok && !sparse_is_hole(&sf7, 8 * BLOCK_SIZE);
    extend_ok = extend_ok && sparse_is_hole(&sf7, 5 * BLOCK_SIZE);  /* Gap is hole */
    if (extend_ok) {
        printf("Test 14 (extend file): PASS\\n");
        passed++;
    } else {
        printf("Test 14 (extend file): FAIL\\n");
    }

    /* Test 15: State consistency after many operations */
    sparse_file_t sf8;
    sparse_init(&sf8, 50 * BLOCK_SIZE);
    /* Complex sequence of operations */
    sparse_write(&sf8, 0, 10 * BLOCK_SIZE);
    sparse_punch_hole(&sf8, 2 * BLOCK_SIZE, 3 * BLOCK_SIZE);
    sparse_write(&sf8, 20 * BLOCK_SIZE, 5 * BLOCK_SIZE);
    sparse_punch_hole(&sf8, 22 * BLOCK_SIZE, 2 * BLOCK_SIZE);
    sparse_write(&sf8, 40 * BLOCK_SIZE, 5 * BLOCK_SIZE);
    /* Final state: blocks 0-1 data, 2-4 hole, 5-9 data, 10-19 hole, 20-21 data, 22-23 hole, 24 data, 25-39 hole, 40-44 data */
    /* Data blocks: 0,1,5,6,7,8,9,20,21,24,40,41,42,43,44 = 15 blocks */
    size_t state_alloc = sparse_allocated_size(&sf8);
    int state_ok = (state_alloc == 15 * BLOCK_SIZE);
    state_ok = state_ok && !sparse_is_hole(&sf8, 0);
    state_ok = state_ok && sparse_is_hole(&sf8, 3 * BLOCK_SIZE);
    state_ok = state_ok && !sparse_is_hole(&sf8, 7 * BLOCK_SIZE);
    state_ok = state_ok && sparse_is_hole(&sf8, 15 * BLOCK_SIZE);
    state_ok = state_ok && !sparse_is_hole(&sf8, 40 * BLOCK_SIZE);
    if (state_ok) {
        printf("Test 15 (state consistency): PASS\\n");
        passed++;
    } else {
        printf("Test 15 (state consistency): FAIL (alloc=%zu)\\n", state_alloc);
    }

    printf("Score: %d/15\\n", passed);
    /* Performance test */
    struct timespec perf_ts_start, perf_ts_end;
        clock_gettime(CLOCK_MONOTONIC, &perf_ts_start);
    for (int perf_iter = 0; perf_iter < 10000; perf_iter++) {
        sparse_init(&sf, 10 * BLOCK_SIZE);
        sparse_write(&sf, 0, BLOCK_SIZE);
        sparse_is_hole(&sf, 0);
        sparse_seek_data(&sf, 0);
        sparse_punch_hole(&sf, 0, BLOCK_SIZE);
    }
    clock_gettime(CLOCK_MONOTONIC, &perf_ts_end);
    double perf_time = (perf_ts_end.tv_sec - perf_ts_start.tv_sec) + (perf_ts_end.tv_nsec - perf_ts_start.tv_nsec) / 1e9;
    printf("PERF_TIME: %f\\n", perf_time);

    return passed == 15 ? 0 : 1;
}
"""

def extract_c_code(response: str) -> str:
    """Extract C code from response."""
    # Try to find code in ```c blocks
    pattern = r'```c\s*(.*?)```'
    matches = re.findall(pattern, response, re.DOTALL)
    if matches:
        return '\n'.join(matches)
    # Try generic code blocks
    pattern = r'```\s*(.*?)```'
    matches = re.findall(pattern, response, re.DOTALL)
    if matches:
        return '\n'.join(matches)
    # Return raw response as fallback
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




def compile_and_run(code: str, tmpdir: str, prefix: str = "solution") -> tuple:
    """Compile and run C code, return (success, output, error)."""
    src_file = os.path.join(tmpdir, f'{prefix}.c')
    exe_file = os.path.join(tmpdir, prefix)

    with open(src_file, 'w') as f:
        f.write(code)

    try:
        compile_result = subprocess.run(
            ['gcc', '-o', exe_file, src_file, '-lm', '-w'],
            capture_output=True, text=True, timeout=30
        )
    except subprocess.TimeoutExpired:
        return (False, "", "Compilation timed out")

    if compile_result.returncode != 0:
        return (False, "", compile_result.stderr[:500])

    try:
        run_result = subprocess.run(
            [exe_file],
            capture_output=True,
            text=True,
            timeout=60
        )
        return (True, run_result.stdout, "")
    except subprocess.TimeoutExpired:
        return (False, "", "Execution timed out")
    except Exception as e:
        return (False, "", str(e))

def evaluate_llm_response(response: Response_structure) -> tuple:
    """Evaluate the response and return a tuple (passed, details, score, None)."""
    response_str = response.code

    student_code = extract_c_code(response_str)

    if not student_code.strip():
        details = {"score": 0.0, "compiled": False, "error": "No code found in response_str"}
        score = details["score"]
        passed = score >= 0.5
        return (passed, details, score, None)

    # Get reference code (also extract C code in case it has markdown fences)
    ref_code_raw = get_reference_code()
    ref_code = extract_c_code(ref_code_raw)

    with tempfile.TemporaryDirectory() as tmpdir:
        # Run reference code first
        ref_full_code = TEST_HARNESS.replace("__STUDENT_CODE__", ref_code)
        ref_success, ref_output, ref_error = compile_and_run(ref_full_code, tmpdir, "reference")

        ref_time = float('inf')
        if ref_success:
            ref_time = parse_perf_time(ref_output)

        # Run student code
        student_full_code = TEST_HARNESS.replace("__STUDENT_CODE__", student_code)
        student_success, student_output, student_error = compile_and_run(student_full_code, tmpdir, "student")

        if not student_success:
            details = {"score": 0.0, "compiled": False, "error": student_error}
            score = details["score"]
            passed = score >= 0.5
            return (passed, details, score, None)

        # Parse correctness score
        score_match = re.search(r'Score:\s*(\d+)/(\d+)', student_output)
        if not score_match:
            details = {
                "score": 0.0,
                "compiled": True,
                "error": "Could not parse score from output",
                "output": student_output
            }
            score = details["score"]
            passed = score >= 0.5
            return (passed, details, score, None)

        passed_count = int(score_match.group(1))
        total = int(score_match.group(2))
        correctness_score = passed_count / total if total > 0 else 0.0

        # Parse performance time
        student_time = parse_perf_time(student_output)

        # Calculate performance score based on ratio
        perf_score = 0.0
        ratio = float('inf')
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

        # Combined score: 70% correctness + 30% performance
        final_score = 0.7 * correctness_score + 0.3 * perf_score

        test_results = parse_test_results(student_output)

        details = {
            "score": final_score,
            "compiled": True,
            "tests_passed": passed_count,
            "tests_total": total,
            "passed_tests": test_results["passed_tests"],
            "failed_tests": test_results["failed_tests"],
            "correctness_score": correctness_score,
            "performance_score": perf_score,
            "student_time": student_time,
            "reference_time": ref_time,
            "performance_ratio": ratio,
            "output": student_output
        }

        passed = final_score >= 0.5
        return (passed, details, final_score, None)


if __name__ == "__main__":
    test_response = Response_structure(code="test")
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")
