#!/usr/bin/env python3
"""
Evaluation script for: Read-Ahead Prefetching
Compiles and runs the student's C code with the test harness.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from output_structure import Response_structure

import subprocess
import tempfile
import re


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
#include <stdbool.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>

#define MAX_PREFETCH_ENTRIES 64

struct prefetch_request {
    int track;
    int start_sector;
    int num_sectors;
};

struct prefetch_stats {
    int prefetch_hits;
    int prefetch_misses;
    int wasted_prefetches;
    double hit_rate;
};

struct read_ahead_prefetcher {
    int max_prefetch_sectors;
    int prefetch_hits;
    int prefetch_misses;
    int wasted_prefetches;
    int last_track;
    int last_end_sector;
    int sequential_count;
    int prefetch_size;
};

/* Student's implementation */
'''

TEST_HARNESS = '''
int main() {
    struct read_ahead_prefetcher pf;
    struct prefetch_request prefetch_list[MAX_PREFETCH_ENTRIES];
    struct prefetch_stats stats;
    int passed = 0;

    /* Test 1: Sequential pattern detection with hit rate > 0.80 */
    prefetcher_init(&pf, 256);
    struct prefetch_request prev_prefetch[MAX_PREFETCH_ENTRIES];
    int prev_count = 0;

    for (int i = 0; i < 100; i++) {
        int track = 0, start = i * 8, num = 8;

        /* Check if current read hits previous prefetch */
        if (i > 0 && prev_count > 0) {
            for (int j = 0; j < prev_count; j++) {
                if (prev_prefetch[j].start_sector == start) {
                    prefetcher_on_hit(&pf, track, start);
                    break;
                }
            }
        }

        int count = prefetcher_on_read(&pf, track, start, num, prefetch_list, MAX_PREFETCH_ENTRIES);
        prev_count = count;
        for (int j = 0; j < count && j < MAX_PREFETCH_ENTRIES; j++) {
            prev_prefetch[j] = prefetch_list[j];
        }
    }

    prefetcher_get_stats(&pf, &stats);
    if (stats.hit_rate > 0.80) {
        printf("Test 1 (hit rate %.2f > 0.80): PASS\\n", stats.hit_rate);
        passed++;
    } else {
        printf("Test 1 (hit rate %.2f <= 0.80): FAIL\\n", stats.hit_rate);
    }

    /* Test 2: Adaptive prefetch - later prefetch should return more entries */
    prefetcher_init(&pf, 256);
    int first_count = prefetcher_on_read(&pf, 0, 0, 8, prefetch_list, MAX_PREFETCH_ENTRIES);

    /* Do many sequential reads */
    for (int i = 1; i <= 20; i++) {
        prefetcher_on_read(&pf, 0, i * 8, 8, prefetch_list, MAX_PREFETCH_ENTRIES);
    }

    int later_count = prefetcher_on_read(&pf, 0, 168, 8, prefetch_list, MAX_PREFETCH_ENTRIES);
    if (later_count > first_count) {
        printf("Test 2 (adaptive prefetch %d > %d): PASS\\n", later_count, first_count);
        passed++;
    } else {
        printf("Test 2 (adaptive prefetch %d <= %d): FAIL\\n", later_count, first_count);
    }

    /* Test 3: Statistics tracking */
    prefetcher_init(&pf, 256);
    prefetcher_on_read(&pf, 0, 0, 8, prefetch_list, MAX_PREFETCH_ENTRIES);
    prefetcher_on_hit(&pf, 0, 8);
    prefetcher_on_hit(&pf, 0, 16);
    prefetcher_on_evict(&pf, 0, 24);
    prefetcher_get_stats(&pf, &stats);
    if (stats.prefetch_hits == 2 && stats.wasted_prefetches == 1) {
        printf("Test 3 (stats tracking): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (stats tracking): FAIL (hits=%d, wasted=%d)\\n", stats.prefetch_hits, stats.wasted_prefetches);
    }

    /* Test 4: Reset on random access */
    prefetcher_init(&pf, 256);
    /* Build up sequential pattern */
    for (int i = 0; i < 10; i++) {
        prefetcher_on_read(&pf, 0, i * 8, 8, prefetch_list, MAX_PREFETCH_ENTRIES);
    }
    int before_random = pf.prefetch_size;
    /* Random access should reset */
    prefetcher_on_read(&pf, 5, 1000, 8, prefetch_list, MAX_PREFETCH_ENTRIES);
    int after_random = pf.prefetch_size;
    if (after_random < before_random) {
        printf("Test 4 (reset on random): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (reset on random): FAIL\\n");
    }

    printf("Score: %d/4\\n", passed);

    /* Performance test */
    struct timespec perf_ts_start, perf_ts_end;
        clock_gettime(CLOCK_MONOTONIC, &perf_ts_start);
    for (int iter = 0; iter < 10000; iter++) {
        struct read_ahead_prefetcher perf_pf;
        struct prefetch_request perf_list[MAX_PREFETCH_ENTRIES];
        prefetcher_init(&perf_pf, 256);
        for (int i = 0; i < 20; i++) {
            prefetcher_on_read(&perf_pf, 0, i * 8, 8, perf_list, MAX_PREFETCH_ENTRIES);
            if (i > 0) prefetcher_on_hit(&perf_pf, 0, i * 8);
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
    response_text = response.code

    student_code = extract_c_code(response_text)
    reference_code = get_reference_code()

    student_full_code = HEADER_CODE + '\n' + student_code + '\n' + TEST_HARNESS
    reference_full_code = HEADER_CODE + '\n' + reference_code + '\n' + TEST_HARNESS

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
    test_response = Response_structure(code="test")
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")
