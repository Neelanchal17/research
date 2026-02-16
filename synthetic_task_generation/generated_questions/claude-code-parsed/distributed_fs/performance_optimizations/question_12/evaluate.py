#!/usr/bin/env python3
"""
Evaluation script for Implement Adaptive Cache Timeout Based on Access Patterns.
Compiles and runs student code with test harness.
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

HEADER_CODE = """
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
#include <stdbool.h>
#include <time.h>
#include <unistd.h>

#define MAX_CACHE_ENTRIES 256
#define MAX_PATH_LEN 256
#define MAX_DATA_LEN 1024
#define MAX_HISTORY_ENTRIES 256

typedef struct {
    char path[MAX_PATH_LEN];
    char data[MAX_DATA_LEN];
    double expires_at;
    double timeout;
    int access_count;
    double last_access;
    bool in_use;
} cache_entry_t;

typedef struct {
    char path[MAX_PATH_LEN];
    int access_count;
    double last_timeout;
    bool in_use;
} access_history_t;

typedef struct {
    char path[MAX_PATH_LEN];
    char data[MAX_DATA_LEN];
    bool in_use;
} server_entry_t;

typedef struct {
    double server_latency_ms;
    double min_timeout_sec;
    double max_timeout_sec;
    double initial_timeout_sec;
    int cache_hits;
    int cache_misses;
    cache_entry_t cache[MAX_CACHE_ENTRIES];
    server_entry_t server_data[MAX_CACHE_ENTRIES];
    access_history_t access_history[MAX_HISTORY_ENTRIES];
} adaptive_cache_t;

/* Helper function to get current time as double */
static inline double get_current_time(void) {
    struct timespec ts;
    clock_gettime(CLOCK_REALTIME, &ts);
    return ts.tv_sec + ts.tv_nsec / 1e9;
}

"""

TEST_HARNESS = """

int main() {
    int passed = 0;
    adaptive_cache_t cache;
    char data_out[MAX_DATA_LEN];

    /* Test 1: Basic functionality */
    cache_init(&cache, 1.0, 5.0, 120.0, 30.0);
    set_server_data(&cache, "/test.txt", "hello");
    if (cache_get(&cache, "/test.txt", data_out) == 0 &&
        strcmp(data_out, "hello") == 0) {
        printf("Test 1 (Basic functionality): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (Basic functionality): FAIL\\n");
    }

    /* Test 2: Timeout increases with frequent access */
    adaptive_cache_t cache2;
    cache_init(&cache2, 1.0, 5.0, 120.0, 30.0);
    set_server_data(&cache2, "/frequent.txt", "data");
    cache_get(&cache2, "/frequent.txt", data_out);
    double initial_timeout = get_timeout(&cache2, "/frequent.txt");

    for (int i = 0; i < 10; i++) {
        cache_get(&cache2, "/frequent.txt", data_out);
    }

    double final_timeout = get_timeout(&cache2, "/frequent.txt");

    if (final_timeout > initial_timeout) {
        printf("Test 2 (Timeout increase): PASS (%.1f -> %.1f)\\n", initial_timeout, final_timeout);
        passed++;
    } else {
        printf("Test 2 (Timeout increase): FAIL (%.1f -> %.1f)\\n", initial_timeout, final_timeout);
    }

    /* Test 3: Timeout bounded by max */
    adaptive_cache_t cache3;
    cache_init(&cache3, 1.0, 5.0, 60.0, 30.0);
    set_server_data(&cache3, "/bounded.txt", "data");

    for (int i = 0; i < 50; i++) {
        cache_get(&cache3, "/bounded.txt", data_out);
    }

    double bounded_timeout = get_timeout(&cache3, "/bounded.txt");
    if (bounded_timeout <= 60.0) {
        printf("Test 3 (Max bound): PASS (timeout=%.1f <= 60)\\n", bounded_timeout);
        passed++;
    } else {
        printf("Test 3 (Max bound): FAIL (timeout=%.1f > 60)\\n", bounded_timeout);
    }

    /* Test 4: Different files get different timeouts */
    adaptive_cache_t cache4;
    cache_init(&cache4, 1.0, 5.0, 120.0, 30.0);
    set_server_data(&cache4, "/hot.txt", "hot");
    set_server_data(&cache4, "/cold.txt", "cold");

    /* Access hot file many times */
    for (int i = 0; i < 20; i++) {
        cache_get(&cache4, "/hot.txt", data_out);
    }

    /* Access cold file once */
    cache_get(&cache4, "/cold.txt", data_out);

    double hot_timeout = get_timeout(&cache4, "/hot.txt");
    double cold_timeout = get_timeout(&cache4, "/cold.txt");

    if (hot_timeout > cold_timeout) {
        printf("Test 4 (Differentiation): PASS (hot=%.1f > cold=%.1f)\\n", hot_timeout, cold_timeout);
        passed++;
    } else {
        printf("Test 4 (Differentiation): FAIL (hot=%.1f, cold=%.1f)\\n", hot_timeout, cold_timeout);
    }

    /* Test 5: Improved hit rate for mixed workload */
    adaptive_cache_t cache5;
    cache_init(&cache5, 1.0, 1.0, 60.0, 5.0);

    /* Create files */
    for (int i = 0; i < 10; i++) {
        char path[64];
        char data[64];
        sprintf(path, "/file%d.txt", i);
        sprintf(data, "data%d", i);
        set_server_data(&cache5, path, data);
    }

    /* Simulate mixed workload: some files accessed frequently, others rarely */
    for (int round = 0; round < 100; round++) {
        /* Files 0-2 accessed frequently (70% of accesses) */
        for (int i = 0; i < 7; i++) {
            char path[64];
            sprintf(path, "/file%d.txt", i % 3);
            cache_get(&cache5, path, data_out);
        }
        /* Files 3-9 accessed rarely (30% of accesses) */
        for (int i = 0; i < 3; i++) {
            char path[64];
            sprintf(path, "/file%d.txt", 3 + (i % 7));
            cache_get(&cache5, path, data_out);
        }
    }

    int hits, misses;
    double hit_rate;
    get_stats(&cache5, &hits, &misses, &hit_rate);

    /* With adaptive timeout, hit rate should be better */
    if (hit_rate > 0.7) {
        printf("Test 5 (Hit rate): PASS (%.1f%%)\\n", hit_rate * 100);
        passed++;
    } else {
        printf("Test 5 (Hit rate): FAIL (%.1f%% need >70%%)\\n", hit_rate * 100);
    }

    printf("Score: %d/5\\n", passed);

    /* Performance test */
    {
        adaptive_cache_t perf_cache;
        char perf_data[MAX_DATA_LEN];
        struct timespec perf_ts_start, perf_ts_end;

        cache_init(&perf_cache, 0.0, 1.0, 120.0, 10.0);
        for (int i = 0; i < 20; i++) {
            char path[64];
            char data[64];
            sprintf(path, "/pfile%d.txt", i);
            sprintf(data, "pdata%d", i);
            set_server_data(&perf_cache, path, data);
        }

        clock_gettime(CLOCK_MONOTONIC, &perf_ts_start);
        for (int i = 0; i < 50000; i++) {
            char path[64];
            sprintf(path, "/pfile%d.txt", i % 20);
            cache_get(&perf_cache, path, perf_data);
        }
        clock_gettime(CLOCK_MONOTONIC, &perf_ts_end);

        double perf_time = (perf_ts_end.tv_sec - perf_ts_start.tv_sec) + (perf_ts_end.tv_nsec - perf_ts_start.tv_nsec) / 1e9;
        printf("PERF_TIME: %f\\n", perf_time);
    }

    return 0;
}

"""

def extract_c_code(response: str) -> str:
    """Extract C code from response."""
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



def compile_and_run(code: str, tmpdir: str, exe_name: str) -> tuple:
    """Compile and run C code, return (success, output, error)."""
    src_file = os.path.join(tmpdir, f'{exe_name}.c')
    exe_file = os.path.join(tmpdir, exe_name)

    with open(src_file, 'w') as f:
        f.write(code)

    try:
        compile_result = subprocess.run(
            ['gcc', '-o', exe_file, src_file, '-lm', '-lrt', '-w', '-O2'],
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
    """Evaluate the implementation response."""
    results = {"code_compiled": False}

    student_code = extract_c_code(response.code)
    if not student_code.strip():
        return (False, {"score": 0.0, "error": "No code provided", **results}, 0.0, None)

    full_student_code = HEADER_CODE + '\n' + student_code + '\n' + TEST_HARNESS

    with tempfile.TemporaryDirectory() as tmpdir:
        # Run student code
        success, student_output, error = compile_and_run(full_student_code, tmpdir, 'student')
        if not success:
            return (False, {"score": 0.0, "error": error, **results}, 0.0, None)

        results["code_compiled"] = True
        results["output"] = student_output

        # Parse correctness score
        score_match = re.search(r'Score:\s*(\d+)/(\d+)', student_output)
        if not score_match:
            return (False, {"score": 0.0, "error": "Could not parse score", **results}, 0.0, None)

        passed = int(score_match.group(1))
        total = int(score_match.group(2))
        correctness_score = passed / total if total > 0 else 0.0
        results["tests_passed"] = passed
        results["tests_total"] = total

        # Get student performance time
        student_time = parse_perf_time(student_output)

        # Run reference code for performance comparison
        ref_code = get_reference_code()
        full_ref_code = HEADER_CODE + '\n' + ref_code + '\n' + TEST_HARNESS
        ref_success, ref_output, _ = compile_and_run(full_ref_code, tmpdir, 'reference')

        if ref_success:
            ref_time = parse_perf_time(ref_output)
        else:
            ref_time = student_time  # Fallback if reference fails

        # Calculate performance score based on ratio
        if ref_time > 0 and student_time != float('inf'):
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
            perf_score = 0.0 if student_time == float('inf') else 1.0

        # Final score: 70% correctness + 30% performance
        final_score = 0.7 * correctness_score + 0.3 * perf_score

        results["correctness_score"] = correctness_score
        results["performance_score"] = perf_score
        results["student_time"] = student_time
        results["reference_time"] = ref_time
        results["performance_ratio"] = student_time / ref_time if ref_time > 0 else float('inf')

        return (final_score >= 0.5, {"score": final_score, **results}, final_score, None)


if __name__ == "__main__":
    test_response = Response_structure(code="// test")
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")
