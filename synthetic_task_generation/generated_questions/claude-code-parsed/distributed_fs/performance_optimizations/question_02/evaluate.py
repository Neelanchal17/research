#!/usr/bin/env python3
"""
Evaluation script for Batch Multiple Small NFS Writes.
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
#include <unistd.h>
#include <time.h>

typedef uint8_t u8;
typedef uint16_t u16;
typedef uint32_t u32;
typedef uint64_t u64;

#define MAX_FILES 8
#define MAX_PATH 128
#define MAX_FILE_SIZE 8192
#define MAX_PENDING_WRITES 512
#define MAX_SMALL_WRITE 256

/* Statistics structure */
typedef struct {
    int write_rpc_count;
    size_t bytes_written;
} write_stats_t;

/* A pending write operation */
typedef struct {
    int file_idx;           /* Index into file_buffers array, -1 if unused */
    size_t offset;
    size_t len;
    unsigned char data[MAX_SMALL_WRITE];
    bool in_use;
} pending_write_t;

/* Per-file buffer tracking */
typedef struct {
    char path[MAX_PATH];
    int write_count;        /* Number of pending writes for this file */
    bool in_use;
} file_buffer_t;

/* Server-side file storage (simulated) */
typedef struct {
    char path[MAX_PATH];
    unsigned char data[MAX_FILE_SIZE];
    size_t size;
    bool in_use;
} server_file_t;

/* Main write manager structure */
typedef struct {
    double server_latency_ms;
    size_t max_buffer_size;
    size_t small_write_threshold;
    size_t current_buffer_size;
    int write_rpc_count;
    size_t bytes_written;
    file_buffer_t file_buffers[MAX_FILES];
    pending_write_t pending_writes[MAX_PENDING_WRITES];
    server_file_t server_files[MAX_FILES];
} write_manager_t;

/* Provided API: Server write RPC - writes data to server file storage.
 * This function incurs network latency and increments write_rpc_count and bytes_written. */
static void server_write(write_manager_t *mgr, const char *path,
                                  size_t offset, const unsigned char *data, size_t len) {
    usleep((useconds_t)(mgr->server_latency_ms * 1000));
    mgr->write_rpc_count++;
    mgr->bytes_written += len;

    /* Find or create server file */
    server_file_t *sf = NULL;
    for (int i = 0; i < MAX_FILES; i++) {
        if (mgr->server_files[i].in_use &&
            strcmp(mgr->server_files[i].path, path) == 0) {
            sf = &mgr->server_files[i];
            break;
        }
    }
    if (!sf) {
        for (int i = 0; i < MAX_FILES; i++) {
            if (!mgr->server_files[i].in_use) {
                sf = &mgr->server_files[i];
                strncpy(sf->path, path, MAX_PATH - 1);
                sf->path[MAX_PATH - 1] = '\\0';
                sf->size = 0;
                sf->in_use = true;
                break;
            }
        }
    }
    if (!sf) return;

    /* Extend file if needed */
    if (offset + len > sf->size) {
        if (offset > sf->size) {
            memset(sf->data + sf->size, 0, offset - sf->size);
        }
        sf->size = offset + len;
    }
    if (sf->size > MAX_FILE_SIZE) sf->size = MAX_FILE_SIZE;

    /* Write data */
    size_t write_len = len;
    if (offset + len > MAX_FILE_SIZE) {
        write_len = MAX_FILE_SIZE - offset;
    }
    memcpy(sf->data + offset, data, write_len);
}

"""

TEST_HARNESS = """

int main() {
    int passed = 0;
    write_stats_t stats;
    unsigned char buffer[256];

    /* Test 1: Basic write functionality */
    write_manager_t *mgr = malloc(sizeof(write_manager_t));
    write_manager_init(mgr, 1.0, 32768, 4096);
    const char *test_data = "Hello World";
    write_data(mgr, "/test.txt", 0, (const unsigned char *)test_data, 11);
    flush_writes(mgr);
    size_t read_len = read_data(mgr, "/test.txt", 0, 11, buffer);
    if (read_len == 11 && memcmp(buffer, "Hello World", 11) == 0) {
        printf("Test 1 (Basic write): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (Basic write): FAIL\\n");
    }
    free(mgr);

    /* Test 2: Batching reduces RPC count */
    write_manager_t *mgr2 = malloc(sizeof(write_manager_t));
    write_manager_init(mgr2, 1.0, 4096, 4096);
    char data_buf[16];
    for (int i = 0; i < 100; i++) {
        snprintf(data_buf, sizeof(data_buf), "data%03d!", i);
        write_data(mgr2, "/batch.txt", i * 8, (const unsigned char *)data_buf, 8);
    }
    flush_writes(mgr2);
    get_stats(mgr2, &stats);
    /* With proper coalescing, 100 adjacent 8-byte writes should become few RPCs */
    if (stats.write_rpc_count <= 25) {
        printf("Test 2 (Batching): PASS (%d RPCs for 100 writes)\\n", stats.write_rpc_count);
        passed++;
    } else {
        printf("Test 2 (Batching): FAIL (%d RPCs, expected <= 25)\\n", stats.write_rpc_count);
    }
    free(mgr2);

    /* Test 3: Read sees buffered data before flush */
    write_manager_t *mgr3 = malloc(sizeof(write_manager_t));
    write_manager_init(mgr3, 1.0, 65536, 4096);
    write_data(mgr3, "/buffered.txt", 0, (const unsigned char *)"buffered", 8);
    read_len = read_data(mgr3, "/buffered.txt", 0, 8, buffer);
    if (read_len == 8 && memcmp(buffer, "buffered", 8) == 0) {
        printf("Test 3 (Read buffered): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (Read buffered): FAIL\\n");
    }
    free(mgr3);

    /* Test 4: Adjacent write coalescing */
    write_manager_t *mgr4 = malloc(sizeof(write_manager_t));
    write_manager_init(mgr4, 1.0, 65536, 4096);
    write_data(mgr4, "/coalesce.txt", 0, (const unsigned char *)"AAAA", 4);
    write_data(mgr4, "/coalesce.txt", 4, (const unsigned char *)"BBBB", 4);
    write_data(mgr4, "/coalesce.txt", 8, (const unsigned char *)"CCCC", 4);
    flush_writes(mgr4);
    read_len = read_data(mgr4, "/coalesce.txt", 0, 12, buffer);
    get_stats(mgr4, &stats);
    if (read_len == 12 && memcmp(buffer, "AAAABBBBCCCC", 12) == 0 && stats.write_rpc_count <= 2) {
        printf("Test 4 (Coalescing): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (Coalescing): FAIL (data=%.*s, rpcs=%d)\\n",
               (int)read_len, buffer, stats.write_rpc_count);
    }
    free(mgr4);

    /* Test 5: Performance - 75% reduction */
    write_manager_t *mgr5 = malloc(sizeof(write_manager_t));
    write_manager_init(mgr5, 1.0, 16384, 4096);
    unsigned char perf_data[32];
    memset(perf_data, 'x', 32);
    for (int i = 0; i < 200; i++) {
        write_data(mgr5, "/perf.txt", i * 32, perf_data, 32);
    }
    flush_writes(mgr5);
    get_stats(mgr5, &stats);
    double reduction = (200.0 - stats.write_rpc_count) / 200.0;
    if (reduction >= 0.75) {
        printf("Test 5 (Performance): PASS (%.1f%% reduction)\\n", reduction * 100);
        passed++;
    } else {
        printf("Test 5 (Performance): FAIL (%.1f%% reduction, need 75%%)\\n", reduction * 100);
    }
    free(mgr5);

    printf("Score: %d/5\\n", passed);

    /* Performance test */
    {
        write_manager_t *perf_mgr = malloc(sizeof(write_manager_t));
        unsigned char perf_data[64];
        struct timespec perf_ts_start, perf_ts_end;

        write_manager_init(perf_mgr, 0.0, 65536, 4096);  /* No latency for perf test */
        memset(perf_data, 'P', 64);

        clock_gettime(CLOCK_MONOTONIC, &perf_ts_start);
        for (int i = 0; i < 10000; i++) {
            write_data(perf_mgr, "/perf_test.txt", (i % 100) * 64, perf_data, 64);
            if (i % 100 == 99) {
                flush_writes(perf_mgr);
            }
        }
        flush_writes(perf_mgr);
        clock_gettime(CLOCK_MONOTONIC, &perf_ts_end);

        double perf_time = (perf_ts_end.tv_sec - perf_ts_start.tv_sec) + (perf_ts_end.tv_nsec - perf_ts_start.tv_nsec) / 1e9;
        printf("PERF_TIME: %f\\n", perf_time);
        free(perf_mgr);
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
            ['gcc', '-o', exe_file, src_file, '-lm', '-w', '-O2'],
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
