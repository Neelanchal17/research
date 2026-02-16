#!/usr/bin/env python3
"""
Evaluation script for: Write Coalescing for HDDs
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

#define MAX_BUFFER_SIZE 1024
#define BLOCK_SIZE 512

struct write_entry {
    int track;
    int sector;
    uint8_t data[BLOCK_SIZE];
    int valid;
};

struct write_coalescer {
    struct write_entry buffer[MAX_BUFFER_SIZE];
    int num_entries;
    int max_buffer_size;
    double max_wait_ms;
    int writes_received;
    int writes_coalesced;
};

struct coalesce_stats {
    int writes_received;
    int writes_coalesced;
    double coalesce_ratio;
};

struct flush_result {
    int track;
    int sector;
    uint8_t data[BLOCK_SIZE];
};

/* Student's implementation */
'''

TEST_HARNESS = '''
int main() {
    struct write_coalescer wc;
    struct flush_result results[100];
    struct coalesce_stats stats;
    int passed = 0;

    /* Test 1: Basic write and coalescing detection */
    coalescer_init(&wc, 100, 10.0);
    uint8_t data[BLOCK_SIZE];
    memset(data, 'A', BLOCK_SIZE);
    coalescer_write(&wc, 100, 0, data);
    memset(data, 'B', BLOCK_SIZE);
    coalescer_write(&wc, 100, 1, data);
    memset(data, 'C', BLOCK_SIZE);
    coalescer_write(&wc, 100, 2, data);
    memset(data, 'D', BLOCK_SIZE);
    coalescer_write(&wc, 200, 0, data);
    memset(data, 'E', BLOCK_SIZE);
    coalescer_write(&wc, 100, 3, data);
    memset(data, 'F', BLOCK_SIZE);
    coalescer_write(&wc, 200, 1, data);

    coalescer_get_stats(&wc, &stats);
    if (stats.coalesce_ratio > 0.5) {
        printf("Test 1 (coalesce ratio %.2f > 0.5): PASS\\n", stats.coalesce_ratio);
        passed++;
    } else {
        printf("Test 1 (coalesce ratio %.2f <= 0.5): FAIL\\n", stats.coalesce_ratio);
    }

    /* Test 2: Flush returns data in SCAN order (sorted by track) */
    int count = coalescer_flush(&wc, results, 100);
    int track_changes = 0;
    for (int i = 1; i < count; i++) {
        if (results[i].track != results[i-1].track) {
            track_changes++;
        }
    }
    if (track_changes <= 1) {
        printf("Test 2 (track changes %d <= 1): PASS\\n", track_changes);
        passed++;
    } else {
        printf("Test 2 (track changes %d > 1): FAIL\\n", track_changes);
    }

    /* Test 3: Sectors within same track are sorted */
    coalescer_init(&wc, 100, 10.0);
    coalescer_write(&wc, 50, 5, data);
    coalescer_write(&wc, 50, 2, data);
    coalescer_write(&wc, 50, 8, data);
    coalescer_write(&wc, 50, 1, data);
    count = coalescer_flush(&wc, results, 100);
    int sectors_sorted = 1;
    for (int i = 1; i < count; i++) {
        if (results[i].track == results[i-1].track && results[i].sector < results[i-1].sector) {
            sectors_sorted = 0;
            break;
        }
    }
    if (sectors_sorted) {
        printf("Test 3 (sectors sorted): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (sectors sorted): FAIL\\n");
    }

    /* Test 4: Buffer cleared after flush */
    coalescer_init(&wc, 100, 10.0);
    coalescer_write(&wc, 100, 0, data);
    coalescer_flush(&wc, results, 100);
    count = coalescer_flush(&wc, results, 100);
    if (count == 0) {
        printf("Test 4 (buffer cleared): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (buffer cleared): FAIL (got %d entries)\\n", count);
    }

    printf("Score: %d/4\\n", passed);

    /* Performance test */
    struct timespec perf_ts_start, perf_ts_end;
        clock_gettime(CLOCK_MONOTONIC, &perf_ts_start);
    for (int iter = 0; iter < 10000; iter++) {
        struct write_coalescer perf_wc;
        struct flush_result perf_results[20];
        coalescer_init(&perf_wc, 100, 10.0);
        uint8_t perf_data[BLOCK_SIZE];
        memset(perf_data, 'X', BLOCK_SIZE);
        for (int i = 0; i < 10; i++) {
            coalescer_write(&perf_wc, 100 + i/3, i % 10, perf_data);
        }
        coalescer_flush(&perf_wc, perf_results, 20);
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
