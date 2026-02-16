#!/usr/bin/env python3
"""
Evaluation script for: Disk Cache Management
Compiles and runs the student's C code with the test harness.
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


TEST_HARNESS = '''
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <stdbool.h>
#include <string.h>
#include <time.h>

#define MAX_CACHE_BLOCKS 64
#define BLOCK_SIZE 4096

struct cache_block {
    int lba;
    char data[BLOCK_SIZE];
    bool dirty;
    int last_access;
    bool valid;
};

struct disk_cache {
    struct cache_block blocks[MAX_CACHE_BLOCKS];
    int max_blocks;
    int block_size;
    int access_counter;
    int read_hits;
    int read_misses;
    int write_hits;
    int write_misses;
};

__STUDENT_CODE__

int main() {
    struct disk_cache cache;
    int passed = 0;
    char data[BLOCK_SIZE];

    cache_init(&cache, 10, BLOCK_SIZE);

    /* Test reads - first pass misses, second pass hits */
    for (int lba = 0; lba < 5; lba++) {
        cache_read(&cache, lba, data);
    }

    for (int lba = 0; lba < 5; lba++) {
        cache_read(&cache, lba, data);
    }

    /* Test 1: Read hits should be >= 5 */
    int hits = cache_get_read_hits(&cache);
    if (hits >= 5) {
        printf("Test 1 (read hits %d): PASS\\n", hits);
        passed++;
    } else {
        printf("Test 1 (read hits %d): FAIL\\n", hits);
    }

    /* Test writes and flush optimization */
    char write_data[BLOCK_SIZE];
    memset(write_data, 'X', BLOCK_SIZE);

    int write_lbas[] = {100, 10, 50, 30, 80};
    for (int i = 0; i < 5; i++) {
        cache_write(&cache, write_lbas[i], write_data);
    }

    int flushed_lbas[10];
    int flush_count = cache_flush(&cache, flushed_lbas, 10);

    /* Test 2: Flush should return LBAs in sorted (SCAN) order */
    int expected[] = {10, 30, 50, 80, 100};
    bool sorted = true;
    if (flush_count >= 5) {
        for (int i = 0; i < 5; i++) {
            if (flushed_lbas[i] != expected[i]) {
                sorted = false;
                break;
            }
        }
    } else {
        sorted = false;
    }

    if (sorted) {
        printf("Test 2 (flush order): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (flush order): FAIL\\n");
    }

    /* Test 3: Dirty count should be 0 after flush */
    int dirty = cache_get_dirty_count(&cache);
    if (dirty == 0) {
        printf("Test 3 (dirty count %d): PASS\\n", dirty);
        passed++;
    } else {
        printf("Test 3 (dirty count %d): FAIL\\n", dirty);
    }

    printf("Score: %d/3\\n", passed);

    /* Performance test */
    struct timespec perf_ts_start, perf_ts_end;
        clock_gettime(CLOCK_MONOTONIC, &perf_ts_start);
    for (int iter = 0; iter < 10000; iter++) {
        struct disk_cache perf_cache;
        char perf_data[BLOCK_SIZE];
        cache_init(&perf_cache, 10, BLOCK_SIZE);
        for (int lba = 0; lba < 10; lba++) {
            cache_read(&perf_cache, lba, perf_data);
        }
        for (int lba = 0; lba < 5; lba++) {
            cache_write(&perf_cache, lba + 100, perf_data);
        }
        int flushed[10];
        cache_flush(&perf_cache, flushed, 10);
    }
    clock_gettime(CLOCK_MONOTONIC, &perf_ts_end);
    double perf_time = (perf_ts_end.tv_sec - perf_ts_start.tv_sec) + (perf_ts_end.tv_nsec - perf_ts_start.tv_nsec) / 1e9;
    printf("PERF_TIME: %f\\n", perf_time);

    return passed >= 2 ? 0 : 1;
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


def run_code_and_get_result(code: str, tmpdir: str, prefix: str = "solution"):
    """Compile and run C code, returning (success, output, error)."""
    src_file = os.path.join(tmpdir, f'{prefix}.c')
    exe_file = os.path.join(tmpdir, prefix)

    with open(src_file, 'w') as f:
        f.write(code)

    try:
        compile_result = subprocess.run(
            ['gcc', '-o', exe_file, src_file, '-lm', '-O2'],
            capture_output=True,
            text=True,
            timeout=30
        )
    except subprocess.TimeoutExpired:
        return (False, "", "Compilation timed out")

    if compile_result.returncode != 0:
        return (False, "", compile_result.stderr)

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
    """Evaluate the student's C code implementation."""
    response_str = response.code

    student_code = extract_c_code(response_str)
    reference_code = get_reference_code()

    student_full_code = TEST_HARNESS.replace('__STUDENT_CODE__', student_code)
    reference_full_code = TEST_HARNESS.replace('__STUDENT_CODE__', reference_code)

    with tempfile.TemporaryDirectory() as tmpdir:
        # Run reference code first
        ref_success, ref_output, ref_error = run_code_and_get_result(
            reference_full_code, tmpdir, "reference"
        )
        ref_time = parse_perf_time(ref_output) if ref_success else float('inf')

        # Run student code
        student_success, student_output, student_error = run_code_and_get_result(
            student_full_code, tmpdir, "student"
        )

        if not student_success:
            _result = {
                "score": 0.0,
                "compiled": False,
                "error": student_error
            }
            return (False, _result, 0.0, None)

        # Parse correctness score
        score_match = re.search(r'Score:\s*(\d+)/(\d+)', student_output)
        if score_match:
            passed = int(score_match.group(1))
            total = int(score_match.group(2))
            correctness_score = passed / total
        else:
            _result = {
                "score": 0.0,
                "compiled": True,
                "error": "Could not parse score from output",
                "output": student_output
            }
            return (False, _result, 0.0, None)

        # Calculate performance score
        student_time = parse_perf_time(student_output)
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
            ratio = float('inf')

        # Final score: 70% correctness + 30% performance
        final_score = 0.7 * correctness_score + 0.3 * perf_score
        _passed = final_score >= 0.5

        _result = {
            "score": final_score,
            "correctness_score": correctness_score,
            "performance_score": perf_score,
            "passed": passed,
            "total": total,
            "compiled": True,
            "output": student_output,
            "student_time": student_time,
            "reference_time": ref_time,
            "time_ratio": ratio
        }
        return (_passed, _result, final_score, None)


if __name__ == "__main__":
    # Simple test
    test_response = Response_structure(code="test")
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")
