#!/usr/bin/env python3
"""
Evaluation script for: RAID Degraded Mode Read Optimization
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
    """Parse PERF_TIME from output."""
    match = re.search(r'PERF_TIME:\s*([\d.]+)', output)
    if match:
        return float(match.group(1))
    return float('inf')


TEST_HARNESS = '''
#include <stdio.h>
#include <stdint.h>
#include <stdbool.h>
#include <string.h>
#include <time.h>

#define NUM_DISKS 5
#define BLOCK_SIZE 64
#define CACHE_SIZE 16

struct cache_entry {
    int stripe;
    uint8_t data[BLOCK_SIZE];
    bool valid;
    int age;
};

struct degraded_cache {
    struct cache_entry cache[CACHE_SIZE];
    int failed_disk;
    int disk_reads;
    int cache_hits;
    int total_reads;
};

__STUDENT_CODE__

void setup_array(uint8_t disks[][100][BLOCK_SIZE]) {
    for (int s = 0; s < 100; s++) {
        for (int d = 0; d < NUM_DISKS - 1; d++) {
            for (int i = 0; i < BLOCK_SIZE; i++) {
                disks[d][s][i] = (d * 10 + s + i) & 0xFF;
            }
        }
        /* Compute parity */
        memset(disks[NUM_DISKS-1][s], 0, BLOCK_SIZE);
        for (int d = 0; d < NUM_DISKS - 1; d++) {
            for (int i = 0; i < BLOCK_SIZE; i++) {
                disks[NUM_DISKS-1][s][i] ^= disks[d][s][i];
            }
        }
    }
}

int main() {
    struct degraded_cache dc;
    uint8_t disks[NUM_DISKS][100][BLOCK_SIZE];
    uint8_t output[BLOCK_SIZE];
    int passed = 0;

    setup_array(disks);

    /* Test 1: Reads per block < N-1 with repeated access */
    dcache_init(&dc, 2);

    /* Access same stripes multiple times */
    for (int round = 0; round < 5; round++) {
        for (int s = 0; s < 10; s++) {
            dcache_read(&dc, disks, s, output);
        }
    }

    double reads_per = get_reads_per_block(&dc);
    if (reads_per < NUM_DISKS - 1) {
        printf("Test 1 (reads/block %.2f): PASS\\n", reads_per);
        passed++;
    } else {
        printf("Test 1 (reads/block %.2f): FAIL\\n", reads_per);
    }

    /* Test 2: Cache hit rate > 0 with repeated access */
    double hit_rate = get_cache_hit_rate(&dc);
    if (hit_rate > 50.0) {
        printf("Test 2 (cache hit rate %.1f%%): PASS\\n", hit_rate);
        passed++;
    } else {
        printf("Test 2 (cache hit rate %.1f%%): FAIL\\n", hit_rate);
    }

    /* Test 3: Data correctness */
    uint8_t expected[BLOCK_SIZE];
    memset(expected, 0, BLOCK_SIZE);
    for (int d = 0; d < NUM_DISKS; d++) {
        if (d != 2) {
            for (int i = 0; i < BLOCK_SIZE; i++) {
                expected[i] ^= disks[d][5][i];
            }
        }
    }

    dcache_init(&dc, 2);
    dcache_read(&dc, disks, 5, output);

    if (memcmp(output, expected, BLOCK_SIZE) == 0) {
        printf("Test 3 (data correct): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (data correct): FAIL\\n");
    }

    printf("Score: %d/3\\n", passed);

    /* Performance test */
    struct timespec perf_ts_start, perf_ts_end;
        clock_gettime(CLOCK_MONOTONIC, &perf_ts_start);
    for (int perf_iter = 0; perf_iter < 1000; perf_iter++) {
        struct degraded_cache perf_dc;
        uint8_t perf_disks[NUM_DISKS][100][BLOCK_SIZE];
        uint8_t perf_output[BLOCK_SIZE];
        setup_array(perf_disks);
        dcache_init(&perf_dc, 2);
        for (int round = 0; round < 5; round++) {
            for (int s = 0; s < 10; s++) {
                dcache_read(&perf_dc, perf_disks, s, perf_output);
            }
        }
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


def run_code(code: str, tmpdir: str, suffix: str = "") -> tuple:
    """Compile and run C code, return (success, output, error)."""
    src_file = os.path.join(tmpdir, f'solution{suffix}.c')
    exe_file = os.path.join(tmpdir, f'solution{suffix}')

    full_code = TEST_HARNESS.replace('__STUDENT_CODE__', code)

    with open(src_file, 'w') as f:
        f.write(full_code)

    try:
        compile_result = subprocess.run(
            ['gcc', '-O2', '-o', exe_file, src_file, '-lm'],
            capture_output=True,
            text=True,
            timeout=30
        )
        if compile_result.returncode != 0:
            return (False, None, compile_result.stderr)
    except subprocess.TimeoutExpired:
        return (False, None, "Compilation timed out")

    try:
        run_result = subprocess.run(
            [exe_file],
            capture_output=True,
            text=True,
            timeout=60
        )
        return (True, run_result.stdout, None)
    except subprocess.TimeoutExpired:
        return (False, None, "Execution timed out")
    except Exception as e:
        return (False, None, str(e))


def evaluate_llm_response(response: Response_structure) -> tuple:
    """Evaluate the student's C code implementation with performance comparison."""
    response_str = response.code
    student_code = extract_c_code(response_str)

    with tempfile.TemporaryDirectory() as tmpdir:
        # Run reference code first
        ref_code = get_reference_code()
        ref_success, ref_output, ref_error = run_code(ref_code, tmpdir, "_ref")
        ref_time = parse_perf_time(ref_output) if ref_success else float('inf')

        # Run student code
        student_success, student_output, student_error = run_code(student_code, tmpdir, "_student")

        if not student_success:
            _result = {
                "score": 0.0,
                "compiled": False,
                "error": student_error
            }
            return (False, _result, 0.0, None)

        # Parse correctness score
        score_match = re.search(r'Score:\s*(\d+)/(\d+)', student_output)
        if not score_match:
            _result = {
                "score": 0.0,
                "compiled": True,
                "error": "Could not parse score from output",
                "output": student_output
            }
            return (False, _result, 0.0, None)

        passed = int(score_match.group(1))
        total = int(score_match.group(2))
        correctness_score = passed / total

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

        _result = {
            "score": final_score,
            "correctness_score": correctness_score,
            "performance_score": perf_score,
            "passed": passed,
            "total": total,
            "compiled": True,
            "output": student_output,
            "student_time": student_time,
            "ref_time": ref_time,
            "time_ratio": student_time / ref_time if ref_time > 0 else float('inf')
        }

        _passed = final_score >= 0.5

        return (_passed, _result, final_score, None)



if __name__ == "__main__":
    # Simple test
    test_response = Response_structure(code="test")
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")
