#!/usr/bin/env python3
"""
Evaluation script for Reduce Lock Contention in Concurrent File Access.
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
#include <pthread.h>
#include <unistd.h>
#include <sys/time.h>

typedef uint8_t u8;
typedef uint16_t u16;
typedef uint32_t u32;
typedef uint64_t u64;

#define MAX_FILES 64
#define MAX_PATH 128
#define MAX_DATA 256

typedef struct {
    char path[MAX_PATH];
    char data[MAX_DATA];
    int size;
    bool in_use;
    pthread_rwlock_t lock;
} file_entry_t;

typedef struct {
    double operation_time_ms;
    int read_count;
    int write_count;
    pthread_mutex_t stats_lock;
    pthread_mutex_t files_lock;
    file_entry_t files[MAX_FILES];
} file_manager_t;

/* Helper function to get current time in seconds */
static inline double get_time_seconds(void) {
    struct timeval tv;
    gettimeofday(&tv, NULL);
    return tv.tv_sec + tv.tv_usec / 1000000.0;
}

/* Helper function to sleep for milliseconds */
static inline void sleep_ms(double ms) {
    usleep((useconds_t)(ms * 1000));
}

"""

TEST_HARNESS = """

/* Test context for thread functions */
typedef struct {
    file_manager_t *mgr;
    const char *path;
    char data[MAX_DATA];
    int size;
    int result;
} thread_context_t;

void *read_thread_func(void *arg) {
    thread_context_t *ctx = (thread_context_t *)arg;
    ctx->result = file_read(ctx->mgr, ctx->path, ctx->data, &ctx->size);
    return NULL;
}

void *write_then_read_func(void *arg) {
    thread_context_t *ctx = (thread_context_t *)arg;
    char write_data[16];
    snprintf(write_data, sizeof(write_data), "%d", ctx->size);  /* size used as thread id */
    file_write(ctx->mgr, ctx->path, write_data, strlen(write_data) + 1);
    ctx->result = file_read(ctx->mgr, ctx->path, ctx->data, &ctx->size);
    return NULL;
}

int main() {
    int passed = 0;
    file_manager_t mgr;
    char data_out[MAX_DATA];
    int size_out;

    /* Test 1: Basic functionality */
    file_manager_init(&mgr, 1.0);
    file_write(&mgr, "/test.txt", "hello", 6);
    int ret = file_read(&mgr, "/test.txt", data_out, &size_out);
    if (ret == 0 && size_out == 6 && strcmp(data_out, "hello") == 0) {
        printf("Test 1 (Basic functionality): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (Basic functionality): FAIL\\n");
    }

    /* Test 2: Concurrent reads to different files */
    file_manager_t mgr2;
    file_manager_init(&mgr2, 10.0);  /* 10ms per operation */
    for (int i = 0; i < 4; i++) {
        char path[32];
        char data[32];
        snprintf(path, sizeof(path), "/file%d.txt", i);
        snprintf(data, sizeof(data), "data%d", i);
        file_write(&mgr2, path, data, strlen(data) + 1);
    }

    pthread_t threads[4];
    thread_context_t contexts[4];
    char paths[4][32];
    for (int i = 0; i < 4; i++) {
        snprintf(paths[i], sizeof(paths[i]), "/file%d.txt", i);
        contexts[i].mgr = &mgr2;
        contexts[i].path = paths[i];
    }

    /* First, measure sequential baseline */
    double start = get_time_seconds();
    for (int i = 0; i < 4; i++) {
        char temp_data[MAX_DATA];
        int temp_size;
        file_read(&mgr2, paths[i], temp_data, &temp_size);
    }
    double sequential_time = get_time_seconds() - start;

    /* Then measure parallel */
    start = get_time_seconds();
    for (int i = 0; i < 4; i++) {
        pthread_create(&threads[i], NULL, read_thread_func, &contexts[i]);
    }
    for (int i = 0; i < 4; i++) {
        pthread_join(threads[i], NULL);
    }
    double parallel_time = get_time_seconds() - start;

    /* Parallel should be significantly faster than sequential (at least 50% faster) */
    if (parallel_time < sequential_time * 0.5) {
        printf("Test 2 (Parallel reads different files): PASS (%.1fms vs %.1fms seq)\\n",
               parallel_time * 1000, sequential_time * 1000);
        passed++;
    } else {
        printf("Test 2 (Parallel reads different files): FAIL (%.1fms vs %.1fms seq)\\n",
               parallel_time * 1000, sequential_time * 1000);
    }

    /* Test 3: Concurrent reads to same file */
    file_manager_t mgr3;
    file_manager_init(&mgr3, 10.0);
    file_write(&mgr3, "/shared.txt", "shared", 7);

    thread_context_t contexts3[4];
    for (int i = 0; i < 4; i++) {
        contexts3[i].mgr = &mgr3;
        contexts3[i].path = "/shared.txt";
    }

    /* First, measure sequential baseline for same file reads */
    start = get_time_seconds();
    for (int i = 0; i < 4; i++) {
        char temp_data[MAX_DATA];
        int temp_size;
        file_read(&mgr3, "/shared.txt", temp_data, &temp_size);
    }
    double seq_same_file = get_time_seconds() - start;

    /* Then measure parallel */
    start = get_time_seconds();
    for (int i = 0; i < 4; i++) {
        pthread_create(&threads[i], NULL, read_thread_func, &contexts3[i]);
    }
    for (int i = 0; i < 4; i++) {
        pthread_join(threads[i], NULL);
    }
    parallel_time = get_time_seconds() - start;

    /* With RW lock, concurrent reads should be parallel (faster than sequential) */
    if (parallel_time < seq_same_file * 0.5) {
        printf("Test 3 (Parallel reads same file): PASS (%.1fms vs %.1fms seq)\\n",
               parallel_time * 1000, seq_same_file * 1000);
        passed++;
    } else {
        printf("Test 3 (Parallel reads same file): FAIL (%.1fms vs %.1fms seq)\\n",
               parallel_time * 1000, seq_same_file * 1000);
    }

    /* Test 4: Writes are serialized */
    file_manager_t mgr4;
    file_manager_init(&mgr4, 5.0);

    thread_context_t contexts4[4];
    for (int i = 0; i < 4; i++) {
        contexts4[i].mgr = &mgr4;
        contexts4[i].path = "/serial.txt";
        contexts4[i].size = i;  /* Use size to pass thread id */
    }

    /* Measure a single write time for baseline */
    start = get_time_seconds();
    file_write(&mgr4, "/baseline.txt", "x", 2);
    double single_write_time = get_time_seconds() - start;

    start = get_time_seconds();
    for (int i = 0; i < 4; i++) {
        pthread_create(&threads[i], NULL, write_then_read_func, &contexts4[i]);
    }
    for (int i = 0; i < 4; i++) {
        pthread_join(threads[i], NULL);
    }
    double serial_time = get_time_seconds() - start;

    /* Writes should be serialized, so time should be at least 3x single write */
    if (serial_time >= single_write_time * 3.0) {
        printf("Test 4 (Writes serialized): PASS (%.1fms for 4 writes)\\n", serial_time * 1000);
        passed++;
    } else {
        printf("Test 4 (Writes serialized): FAIL (%.1fms, writes not serialized)\\n", serial_time * 1000);
    }

    /* Test 5: Throughput improvement */
    file_manager_t mgr5;
    file_manager_init(&mgr5, 5.0);
    for (int i = 0; i < 8; i++) {
        char path[32];
        snprintf(path, sizeof(path), "/tp%d.txt", i);
        file_write(&mgr5, path, "x", 2);
    }

    pthread_t threads8[8];
    thread_context_t contexts5[8];
    char paths5[8][32];
    for (int i = 0; i < 8; i++) {
        snprintf(paths5[i], sizeof(paths5[i]), "/tp%d.txt", i);
        contexts5[i].mgr = &mgr5;
        contexts5[i].path = paths5[i];
    }

    /* First, measure sequential baseline */
    start = get_time_seconds();
    for (int i = 0; i < 8; i++) {
        char temp_data[MAX_DATA];
        int temp_size;
        file_read(&mgr5, paths5[i], temp_data, &temp_size);
    }
    sequential_time = get_time_seconds() - start;

    /* Then measure parallel */
    start = get_time_seconds();
    for (int i = 0; i < 8; i++) {
        pthread_create(&threads8[i], NULL, read_thread_func, &contexts5[i]);
    }
    for (int i = 0; i < 8; i++) {
        pthread_join(threads8[i], NULL);
    }
    double opt_time = get_time_seconds() - start;

    /* Calculate speedup based on measured sequential time */
    double speedup = sequential_time / (opt_time > 0.001 ? opt_time : 0.001);

    if (speedup >= 3.0) {
        printf("Test 5 (Throughput): PASS (%.1fx speedup, %.1fms vs %.1fms)\\n",
               speedup, opt_time * 1000, sequential_time * 1000);
        passed++;
    } else {
        printf("Test 5 (Throughput): FAIL (%.1fx speedup, need 3x)\\n", speedup);
    }

    printf("Score: %d/5\\n", passed);

    /* Performance test */
    {
        file_manager_t perf_mgr;
        struct timespec perf_ts_start, perf_ts_end;

        file_manager_init(&perf_mgr, 0.0);
        for (int i = 0; i < 20; i++) {
            char path[32];
            char wdata[32];
            snprintf(path, sizeof(path), "/ptest%d.txt", i);
            snprintf(wdata, sizeof(wdata), "perfdata%d", i);
            file_write(&perf_mgr, path, wdata, strlen(wdata) + 1);
        }

        clock_gettime(CLOCK_MONOTONIC, &perf_ts_start);
        for (int i = 0; i < 10000; i++) {
            char path[32];
            char rdata[MAX_DATA];
            int rsize;
            snprintf(path, sizeof(path), "/ptest%d.txt", i % 20);
            file_read(&perf_mgr, path, rdata, &rsize);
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
            ['gcc', '-o', exe_file, src_file, '-lpthread', '-lm', '-lrt', '-w', '-O2'],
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
