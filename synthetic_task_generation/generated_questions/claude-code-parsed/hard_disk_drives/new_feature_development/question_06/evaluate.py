#!/usr/bin/env python3
"""
Evaluation script for: Add I/O Request Tracing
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

#define MAX_TRACE_EVENTS 10000
#define EVENT_SUBMIT    0
#define EVENT_START     1
#define EVENT_COMPLETE  2

typedef struct {
    int event_id;
    int request_id;
    int event_type;
    float timestamp;
    int sector;
    bool is_read;
    int size_bytes;
    float service_time_ms;
} TraceEvent;

typedef struct {
    int request_id;
    int sector;
    bool is_read;
    int size_bytes;
    float submit_time;
    float start_time;
    float service_time_ms;
} RequestInfo;

typedef struct {
    int buffer_size;
    TraceEvent events[MAX_TRACE_EVENTS];
    int event_count;
    int next_event_id;
    int events_dropped;
    RequestInfo requests[MAX_TRACE_EVENTS];
    int request_count;
} DiskIOTracer;

typedef struct {
    int total_events;
    int events_dropped;
    float oldest_timestamp;
    float newest_timestamp;
} TraceStats;

/* Student implementation */
__STUDENT_CODE__

int main() {
    DiskIOTracer tracer;
    TraceEvent results[100];
    int passed = 0;

    /* Test 1: Basic tracing */
    tracer_init(&tracer, 1000);
    tracer_trace_submit(&tracer, 0, 100, 0, true, 4096);
    tracer_trace_start(&tracer, 0, 5.0);
    tracer_trace_complete(&tracer, 0, 10.0);
    int count = tracer_get_trace(&tracer, 0, 10, results);
    if (count == 3) {
        printf("Test 1 (basic tracing): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (basic tracing): FAIL (count=%d)\\n", count);
    }

    /* Test 2: Filter by criteria */
    tracer_init(&tracer, 1000);
    tracer_trace_submit(&tracer, 0, 100, 0, true, 4096);
    tracer_trace_complete(&tracer, 0, 5.0);
    tracer_trace_submit(&tracer, 1, 200, 0, false, 4096);
    tracer_trace_complete(&tracer, 1, 50.0);
    count = tracer_filter_trace(&tracer, true, true, results, 100);
    if (count >= 1) {
        printf("Test 2 (filter by read): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (filter by read): FAIL (count=%d)\\n", count);
    }

    /* Test 3: Export JSON */
    char buffer[4096];
    int len = tracer_export_trace_json(&tracer, buffer, sizeof(buffer));
    if (len > 0 && strstr(buffer, "{") != NULL) {
        printf("Test 3 (export JSON): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (export JSON): FAIL\\n");
    }

    /* Test 4: Stats */
    TraceStats stats = tracer_get_stats(&tracer);
    if (stats.total_events >= 4) {
        printf("Test 4 (stats): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (stats): FAIL (total_events=%d)\\n", stats.total_events);
    }

    /* Test 5: Edge case - empty trace returns zero */
    tracer_init(&tracer, 1000);
    count = tracer_get_trace(&tracer, 0, 100, results);
    if (count == 0) {
        printf("Test 5 (empty trace): PASS\\n");
        passed++;
    } else {
        printf("Test 5 (empty trace): FAIL (count=%d)\\n", count);
    }

    /* Test 6: Time range filtering */
    tracer_init(&tracer, 1000);
    for (int i = 0; i < 10; i++) {
        tracer_trace_submit(&tracer, i, 100 + i, i * 10.0f, i % 2 == 0, 4096);
        tracer_trace_complete(&tracer, i, i * 10.0f + 5.0f);
    }
    stats = tracer_get_stats(&tracer);
    if (stats.total_events == 20 && stats.oldest_timestamp == 0.0f && stats.newest_timestamp == 95.0f) {
        printf("Test 6 (time range): PASS\\n");
        passed++;
    } else {
        printf("Test 6 (time range): FAIL (events=%d, oldest=%.1f, newest=%.1f)\\n",
               stats.total_events, stats.oldest_timestamp, stats.newest_timestamp);
    }

    /* Test 7: Large workload stress test */
    tracer_init(&tracer, 500);
    for (int i = 0; i < 300; i++) {
        tracer_trace_submit(&tracer, i, 1000 + i, i * 1.0f, true, 8192);
        tracer_trace_start(&tracer, i, i * 1.0f + 0.1f);
        tracer_trace_complete(&tracer, i, i * 1.0f + 1.0f);
    }
    stats = tracer_get_stats(&tracer);
    /* Buffer should be at capacity (500) with some dropped events */
    if (stats.total_events <= 500 && stats.events_dropped >= 400) {
        printf("Test 7 (large workload overflow): PASS\\n");
        passed++;
    } else {
        printf("Test 7 (large workload overflow): FAIL (events=%d, dropped=%d)\\n",
               stats.total_events, stats.events_dropped);
    }

    /* Test 8: Stress test - 1000 I/O events with varied sizes */
    tracer_init(&tracer, 3000);
    for (int i = 0; i < 1000; i++) {
        int size = 512 * (1 + (i % 16));  /* 512 to 8192 bytes */
        tracer_trace_submit(&tracer, i, i * 10, i * 1.0f, i % 2 == 0, size);
        tracer_trace_complete(&tracer, i, i * 1.0f + 2.0f);
    }
    stats = tracer_get_stats(&tracer);
    if (stats.total_events == 2000) {  /* 1000 submits + 1000 completes */
        printf("Test 8 (1000 I/O events): PASS\\n");
        passed++;
    } else {
        printf("Test 8 (1000 I/O events): FAIL (total_events=%d)\\n", stats.total_events);
    }

    /* Test 9: Filter correctness with many events */
    tracer_init(&tracer, 5000);
    for (int i = 0; i < 200; i++) {
        tracer_trace_submit(&tracer, i, i * 5, i * 0.5f, true, 4096);  /* Read */
        tracer_trace_submit(&tracer, 200 + i, i * 5 + 2, i * 0.5f + 0.1f, false, 4096);  /* Write */
    }
    int read_events = tracer_filter_trace(&tracer, true, true, results, 100);
    int write_events = tracer_filter_trace(&tracer, true, false, results, 100);
    if (read_events == 100 && write_events == 100) {  /* Limited by results array */
        printf("Test 9 (filter 400 events): PASS\\n");
        passed++;
    } else {
        printf("Test 9 (filter 400 events): FAIL (reads=%d, writes=%d)\\n", read_events, write_events);
    }

    /* Test 10: Service time calculation accuracy */
    tracer_init(&tracer, 1000);
    for (int i = 0; i < 100; i++) {
        tracer_trace_submit(&tracer, i, i * 10, i * 10.0f, true, 4096);
        tracer_trace_start(&tracer, i, i * 10.0f + 1.0f);
        tracer_trace_complete(&tracer, i, i * 10.0f + 6.0f);  /* 5ms service time each */
    }
    count = tracer_get_trace(&tracer, 0, 100, results);
    /* Check that complete events have service time recorded */
    bool service_times_ok = true;
    for (int i = 0; i < count; i++) {
        if (results[i].event_type == EVENT_COMPLETE) {
            if (results[i].service_time_ms < 4.5f || results[i].service_time_ms > 5.5f) {
                service_times_ok = false;
                break;
            }
        }
    }
    if (service_times_ok && count > 0) {
        printf("Test 10 (service time accuracy): PASS\\n");
        passed++;
    } else {
        printf("Test 10 (service time accuracy): FAIL\\n");
    }

    /* Test 11: JSON export with many events */
    tracer_init(&tracer, 100);
    for (int i = 0; i < 50; i++) {
        tracer_trace_submit(&tracer, i, i * 100, i * 1.0f, true, 8192);
    }
    char big_buffer[16384];
    len = tracer_export_trace_json(&tracer, big_buffer, sizeof(big_buffer));
    /* Validate JSON structure */
    bool valid_json = (big_buffer[0] == '[' && big_buffer[len-1] == ']');
    if (len > 1000 && valid_json) {
        printf("Test 11 (large JSON export): PASS\\n");
        passed++;
    } else {
        printf("Test 11 (large JSON export): FAIL (len=%d)\\n", len);
    }

    printf("Score: %d/11\\n", passed);

    /* Performance test */
    struct timespec perf_ts_start, perf_ts_end;
        clock_gettime(CLOCK_MONOTONIC, &perf_ts_start);
    for (int iter = 0; iter < 10000; iter++) {
        DiskIOTracer perf_tracer;
        TraceEvent perf_results[50];
        tracer_init(&perf_tracer, 1000);
        for (int i = 0; i < 50; i++) {
            tracer_trace_submit(&perf_tracer, i, i * 10, i * 1.0f, i % 2 == 0, 4096);
            tracer_trace_start(&perf_tracer, i, i * 1.0f + 0.5f);
            tracer_trace_complete(&perf_tracer, i, i * 1.0f + 1.0f);
        }
        tracer_get_trace(&perf_tracer, 0, 50, perf_results);
        tracer_filter_trace(&perf_tracer, true, true, perf_results, 50);
        tracer_get_stats(&perf_tracer);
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
