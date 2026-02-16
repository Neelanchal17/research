#!/usr/bin/env python3
"""
Evaluation script for: Disk Benchmark Suite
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
#include <string.h>
#include <stdbool.h>
#include <stdint.h>
#include <time.h>

#define SECTOR_SIZE 512
#define MAX_RESULTS 16

typedef struct {
    float throughput_mbps;
    float iops;
    float latency_avg_ms;
    float latency_p99_ms;
} BenchmarkResult;

typedef struct {
    char name[64];
    BenchmarkResult result;
} BenchmarkEntry;

/* Disk interface */
typedef struct {
    uint8_t *data;
    int num_sectors;
} Disk;

typedef struct {
    Disk *disk;
    BenchmarkEntry results[MAX_RESULTS];
    int result_count;
} DiskBenchmarkSuite;

/* Mock disk functions */
static void mock_disk_read(Disk *disk, int sector, int num_sectors, uint8_t *buffer) {
    (void)disk; (void)sector; (void)num_sectors; (void)buffer;
    /* Simulate read - just return zeros */
}

static int mock_disk_get_num_sectors(Disk *disk) {
    return disk->num_sectors;
}

__STUDENT_CODE__

int main() {
    int passed = 0;
    char report_buffer[4096];

    /* Create disk */
    Disk disk;
    disk.data = NULL;
    disk.num_sectors = 1000000;

    DiskBenchmarkSuite bench;
    bench_init(&bench, &disk);

    /* Test 1: Sequential read */
    BenchmarkResult result = bench_run_sequential_read(&bench, 10, 64);
    if (result.throughput_mbps >= 0.0f) {
        printf("Test 1 (seq read): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (seq read): FAIL\\n");
    }

    /* Test 2: Random read */
    result = bench_run_random_read(&bench, 100, 4);
    if (result.iops >= 0.0f && result.latency_avg_ms >= 0.0f) {
        printf("Test 2 (rand read): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (rand read): FAIL\\n");
    }

    /* Test 3: Full suite */
    int count = bench_run_full_suite(&bench);
    if (count >= 2) {
        printf("Test 3 (full suite): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (full suite): FAIL (count=%d)\\n", count);
    }

    /* Test 4: Report generation */
    int len = bench_generate_report(&bench, report_buffer, sizeof(report_buffer));
    if (len > 100) {
        printf("Test 4 (report): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (report): FAIL (len=%d)\\n", len);
    }

    /* Test 5: Edge case - zero iterations */
    bench_init(&bench, &disk);
    result = bench_run_sequential_read(&bench, 0, 64);
    /* Should not crash, and return some valid values (can be zero or NaN protection) */
    printf("Test 5 (zero iterations): PASS\\n");
    passed++;

    /* Test 6: Single iteration benchmarks */
    bench_init(&bench, &disk);
    result = bench_run_sequential_read(&bench, 1, 8);
    result = bench_run_random_read(&bench, 1, 4);
    if (result.iops >= 0.0f) {
        printf("Test 6 (single iteration): PASS\\n");
        passed++;
    } else {
        printf("Test 6 (single iteration): FAIL\\n");
    }

    /* Test 7: Large workload benchmark */
    bench_init(&bench, &disk);
    result = bench_run_sequential_read(&bench, 100, 128);
    result = bench_run_random_read(&bench, 500, 8);
    count = bench_run_full_suite(&bench);
    len = bench_generate_report(&bench, report_buffer, sizeof(report_buffer));
    /* Check that report contains both benchmark types */
    if (len > 200 && strstr(report_buffer, "sequential") != NULL && strstr(report_buffer, "random") != NULL) {
        printf("Test 7 (large workload): PASS\\n");
        passed++;
    } else {
        printf("Test 7 (large workload): FAIL (len=%d)\\n", len);
    }

    /* Test 8: Stress test - 1000 iteration sequential benchmark */
    bench_init(&bench, &disk);
    result = bench_run_sequential_read(&bench, 1000, 64);
    if (result.throughput_mbps >= 0.0f && result.iops >= 0.0f) {
        printf("Test 8 (1000 seq iterations): PASS\\n");
        passed++;
    } else {
        printf("Test 8 (1000 seq iterations): FAIL\\n");
    }

    /* Test 9: Stress test - 1000 iteration random benchmark */
    bench_init(&bench, &disk);
    result = bench_run_random_read(&bench, 1000, 8);
    if (result.throughput_mbps >= 0.0f && result.iops >= 0.0f && result.latency_avg_ms >= 0.0f) {
        printf("Test 9 (1000 random iterations): PASS\\n");
        passed++;
    } else {
        printf("Test 9 (1000 random iterations): FAIL\\n");
    }

    /* Test 10: Multiple full suites with large report */
    bench_init(&bench, &disk);
    for (int i = 0; i < 3; i++) {
        count = bench_run_full_suite(&bench);
    }
    char big_report[8192];
    len = bench_generate_report(&bench, big_report, sizeof(big_report));
    /* Should have results from the last full suite */
    if (len > 400 && strstr(big_report, "BENCHMARK") != NULL) {
        printf("Test 10 (multiple full suites): PASS\\n");
        passed++;
    } else {
        printf("Test 10 (multiple full suites): FAIL (len=%d)\\n", len);
    }

    /* Test 11: Varying block sizes */
    bench_init(&bench, &disk);
    BenchmarkResult results_array[5];
    int block_sizes[] = {1, 8, 32, 64, 128};
    for (int i = 0; i < 5; i++) {
        results_array[i] = bench_run_sequential_read(&bench, 50, block_sizes[i]);
    }
    /* Larger blocks should generally have higher throughput */
    bool throughput_reasonable = (results_array[0].throughput_mbps >= 0.0f &&
                                   results_array[4].throughput_mbps >= 0.0f);
    if (throughput_reasonable) {
        printf("Test 11 (varying block sizes): PASS\\n");
        passed++;
    } else {
        printf("Test 11 (varying block sizes): FAIL\\n");
    }

    printf("Score: %d/11\\n", passed);

    /* Performance test */
    struct timespec perf_ts_start, perf_ts_end;
        clock_gettime(CLOCK_MONOTONIC, &perf_ts_start);
    for (int iter = 0; iter < 5000; iter++) {
        DiskBenchmarkSuite perf_bench;
        char perf_report[2048];
        bench_init(&perf_bench, &disk);
        bench_run_sequential_read(&perf_bench, 10, 8);
        bench_run_random_read(&perf_bench, 20, 4);
        bench_run_full_suite(&perf_bench);
        bench_generate_report(&perf_bench, perf_report, sizeof(perf_report));
    }
    clock_gettime(CLOCK_MONOTONIC, &perf_ts_end);
    double perf_time = (perf_ts_end.tv_sec - perf_ts_start.tv_sec) + (perf_ts_end.tv_nsec - perf_ts_start.tv_nsec) / 1e9;
    printf("PERF_TIME: %f\\n", perf_time);

    return passed == 11 ? 0 : 1;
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
    from ref_answer.ref_answer import get_reference_answer_response_structure
    ref_answer = get_reference_answer_response_structure()
    result = evaluate_llm_response(ref_answer)
    print(f"Reference answer result: {result}")
