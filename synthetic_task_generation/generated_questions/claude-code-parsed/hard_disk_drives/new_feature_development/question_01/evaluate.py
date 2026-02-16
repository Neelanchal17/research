#!/usr/bin/env python3
"""
Evaluation script for: Add I/O Statistics Tracking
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
#include <math.h>
#include <time.h>

#define MAX_LATENCIES 10000
#define MAX_PENDING 1000

typedef struct {
    int track;
    int sector;
    bool is_read;
    int size_kb;
} IORequest;

typedef struct {
    int num_tracks;
    int rpm;
    float avg_seek_ms;
    int next_id;
    int last_track;
    IORequest pending[MAX_PENDING];
    bool pending_valid[MAX_PENDING];
    int read_count;
    int write_count;
    int total_bytes;
    float latencies[MAX_LATENCIES];
    int latency_count;
    int seek_distances[MAX_LATENCIES];
    int seek_count;
} DiskSchedulerStats;

typedef struct {
    int total_ios;
    int read_ios;
    int write_ios;
    int total_bytes;
    float avg_latency_ms;
    float p50_latency;
    float p99_latency;
    int iops;
    float throughput_mbps;
    float avg_seek_distance;
} IOStats;

/* Student implementation */
__STUDENT_CODE__

int main() {
    DiskSchedulerStats sched;
    int passed = 0;

    /* Test 1: Basic counting */
    disk_stats_init(&sched, 10000, 7200, 9.0);
    int id1 = disk_stats_submit_io(&sched, 100, 0, true, 4);
    disk_stats_complete_io(&sched, id1, 12.0);
    int id2 = disk_stats_submit_io(&sched, 200, 0, false, 8);
    disk_stats_complete_io(&sched, id2, 15.0);
    IOStats stats = disk_stats_get_stats(&sched);
    if (stats.total_ios == 2 && stats.read_ios == 1) {
        printf("Test 1 (basic counting): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (basic counting): FAIL (total_ios=%d, read_ios=%d)\\n", stats.total_ios, stats.read_ios);
    }

    /* Test 2: Latency tracking */
    if (fabs(stats.avg_latency_ms - 13.5) < 0.1) {
        printf("Test 2 (latency tracking): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (latency tracking): FAIL (avg_latency=%.2f)\\n", stats.avg_latency_ms);
    }

    /* Test 3: Bytes tracking */
    if (stats.total_bytes == 12 * 1024) {
        printf("Test 3 (bytes tracking): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (bytes tracking): FAIL (total_bytes=%d)\\n", stats.total_bytes);
    }

    /* Test 4: Reset */
    disk_stats_reset(&sched);
    stats = disk_stats_get_stats(&sched);
    if (stats.total_ios == 0) {
        printf("Test 4 (reset): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (reset): FAIL\\n");
    }

    /* Test 5: Edge case - empty stats on fresh init */
    DiskSchedulerStats sched2;
    disk_stats_init(&sched2, 5000, 5400, 12.0);
    stats = disk_stats_get_stats(&sched2);
    if (stats.total_ios == 0 && stats.read_ios == 0 && stats.write_ios == 0 &&
        stats.total_bytes == 0 && stats.avg_latency_ms == 0.0) {
        printf("Test 5 (empty stats): PASS\\n");
        passed++;
    } else {
        printf("Test 5 (empty stats): FAIL\\n");
    }

    /* Test 6: Boundary - invalid request_id handling */
    disk_stats_init(&sched, 10000, 7200, 9.0);
    disk_stats_complete_io(&sched, -1, 10.0);  /* negative id */
    disk_stats_complete_io(&sched, MAX_PENDING + 1, 10.0);  /* id too large */
    disk_stats_complete_io(&sched, 999, 10.0);  /* valid range but not submitted */
    stats = disk_stats_get_stats(&sched);
    if (stats.total_ios == 0) {
        printf("Test 6 (invalid request_id): PASS\\n");
        passed++;
    } else {
        printf("Test 6 (invalid request_id): FAIL (total_ios=%d)\\n", stats.total_ios);
    }

    /* Test 7: Large workload - many I/Os */
    disk_stats_init(&sched, 10000, 7200, 9.0);
    for (int i = 0; i < 100; i++) {
        int io_id = disk_stats_submit_io(&sched, i * 50, i % 63, i % 2 == 0, 4);
        disk_stats_complete_io(&sched, io_id, 8.0 + (i % 10));
    }
    stats = disk_stats_get_stats(&sched);
    if (stats.total_ios == 100 && stats.read_ios == 50 && stats.write_ios == 50 &&
        stats.total_bytes == 100 * 4 * 1024) {
        printf("Test 7 (large workload): PASS\\n");
        passed++;
    } else {
        printf("Test 7 (large workload): FAIL (total=%d, reads=%d, writes=%d, bytes=%d)\\n",
               stats.total_ios, stats.read_ios, stats.write_ios, stats.total_bytes);
    }

    /* Test 8: Stress test - 1000 I/O requests with varying sizes */
    disk_stats_init(&sched, 20000, 10000, 5.0);
    int expected_bytes = 0;
    for (int i = 0; i < 1000 && i < MAX_PENDING; i++) {
        int size_kb = 1 + (i % 64);  /* 1KB to 64KB */
        int io_id = disk_stats_submit_io(&sched, i % 10000, i % 63, i % 3 != 0, size_kb);
        disk_stats_complete_io(&sched, io_id, 5.0 + (i % 50) * 0.5);
        expected_bytes += size_kb * 1024;
    }
    stats = disk_stats_get_stats(&sched);
    if (stats.total_ios == 1000 && stats.total_bytes == expected_bytes) {
        printf("Test 8 (stress 1000 I/Os): PASS\\n");
        passed++;
    } else {
        printf("Test 8 (stress 1000 I/Os): FAIL (total=%d, bytes=%d expected=%d)\\n",
               stats.total_ios, stats.total_bytes, expected_bytes);
    }

    /* Test 9: Percentile latency calculation correctness */
    disk_stats_init(&sched, 10000, 7200, 9.0);
    /* Submit 100 I/Os with known latencies: 1.0, 2.0, 3.0, ... 100.0 */
    for (int i = 0; i < 100; i++) {
        int io_id = disk_stats_submit_io(&sched, i * 10, 0, true, 4);
        disk_stats_complete_io(&sched, io_id, (float)(i + 1));  /* Latencies 1-100 */
    }
    stats = disk_stats_get_stats(&sched);
    /* p50 should be around 50-51, p99 should be 99-100, avg should be 50.5 */
    if (fabs(stats.avg_latency_ms - 50.5) < 0.5 &&
        stats.p50_latency >= 49.0 && stats.p50_latency <= 52.0 &&
        stats.p99_latency >= 98.0 && stats.p99_latency <= 100.0) {
        printf("Test 9 (percentile accuracy): PASS\\n");
        passed++;
    } else {
        printf("Test 9 (percentile accuracy): FAIL (avg=%.2f, p50=%.2f, p99=%.2f)\\n",
               stats.avg_latency_ms, stats.p50_latency, stats.p99_latency);
    }

    /* Test 10: Seek distance tracking across 500 tracks */
    disk_stats_init(&sched, 10000, 7200, 9.0);
    int total_seek = 0;
    int prev_track = 0;
    for (int i = 0; i < 500; i++) {
        int track = (i * 17) % 10000;  /* Pseudo-random track pattern */
        int io_id = disk_stats_submit_io(&sched, track, 0, true, 4);
        disk_stats_complete_io(&sched, io_id, 10.0);
        if (i > 0) {
            int dist = track - prev_track;
            if (dist < 0) dist = -dist;
            total_seek += dist;
        }
        prev_track = track;
    }
    stats = disk_stats_get_stats(&sched);
    float expected_avg_seek = (float)total_seek / 499.0f;
    if (fabs(stats.avg_seek_distance - expected_avg_seek) < expected_avg_seek * 0.1) {
        printf("Test 10 (seek distance 500 tracks): PASS\\n");
        passed++;
    } else {
        printf("Test 10 (seek distance 500 tracks): FAIL (got=%.2f, expected=%.2f)\\n",
               stats.avg_seek_distance, expected_avg_seek);
    }

    /* Test 11: Concurrent pending requests - submit many before completing */
    disk_stats_init(&sched, 10000, 7200, 9.0);
    int ids[500];
    for (int i = 0; i < 500; i++) {
        ids[i] = disk_stats_submit_io(&sched, i * 20, i % 63, i % 2 == 0, 8);
    }
    /* Now complete all in reverse order */
    for (int i = 499; i >= 0; i--) {
        disk_stats_complete_io(&sched, ids[i], 15.0 + (i % 20));
    }
    stats = disk_stats_get_stats(&sched);
    if (stats.total_ios == 500 && stats.read_ios == 250 && stats.write_ios == 250) {
        printf("Test 11 (500 concurrent pending): PASS\\n");
        passed++;
    } else {
        printf("Test 11 (500 concurrent pending): FAIL (total=%d, reads=%d, writes=%d)\\n",
               stats.total_ios, stats.read_ios, stats.write_ios);
    }

    printf("Score: %d/11\\n", passed);

    /* Performance test */
    struct timespec perf_ts_start, perf_ts_end;
        clock_gettime(CLOCK_MONOTONIC, &perf_ts_start);
    for (int iter = 0; iter < 10000; iter++) {
        DiskSchedulerStats perf_sched;
        disk_stats_init(&perf_sched, 10000, 7200, 9.0);
        for (int i = 0; i < 20; i++) {
            int pid = disk_stats_submit_io(&perf_sched, i * 50, i % 63, i % 2 == 0, 4);
            disk_stats_complete_io(&perf_sched, pid, 10.0 + i);
        }
        disk_stats_get_stats(&perf_sched);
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
    # Simple test
    test_response = Response_structure(code="test")
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")
