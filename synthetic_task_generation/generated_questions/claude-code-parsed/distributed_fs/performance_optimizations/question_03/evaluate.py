#!/usr/bin/env python3
"""
Evaluation script for Implement Read-ahead for Sequential File Access.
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

typedef uint8_t u8;
typedef uint16_t u16;
typedef uint32_t u32;
typedef uint64_t u64;

#define MAX_FILES 64
#define MAX_PATH_LEN 256
#define MAX_FILE_SIZE (512 * 1024)
#define MAX_CACHE_BLOCKS 1024

/* Read-ahead state for tracking sequential access per file */
typedef struct {
    size_t last_offset;
    size_t last_length;
    int sequential_count;
    int readahead_size;  /* Number of blocks to prefetch */
} readahead_state_t;

/* Cache entry for a single block */
typedef struct {
    char path[MAX_PATH_LEN];
    int block_num;
    unsigned char *data;
    size_t data_len;
    double timestamp;
    bool in_use;
} cache_entry_t;

/* Server file storage */
typedef struct {
    char path[MAX_PATH_LEN];
    unsigned char *data;
    size_t data_len;
    bool in_use;
    readahead_state_t ra_state;
} server_file_t;

/* Main read manager structure */
typedef struct {
    double server_latency_ms;
    size_t block_size;
    int max_readahead_blocks;
    int read_rpc_count;
    size_t bytes_read;
    server_file_t files[MAX_FILES];
    cache_entry_t cache[MAX_CACHE_BLOCKS];
} read_manager_t;

/* Helper function to get current time as double */
static inline double get_current_time(void) {
    struct timespec ts;
    clock_gettime(CLOCK_REALTIME, &ts);
    return ts.tv_sec + ts.tv_nsec / 1e9;
}

/* Provided API: Find a file by path in the files array */
static server_file_t* find_file(read_manager_t *mgr, const char *path) {
    for (int i = 0; i < MAX_FILES; i++) {
        if (mgr->files[i].in_use && strcmp(mgr->files[i].path, path) == 0) {
            return &mgr->files[i];
        }
    }
    return NULL;
}

/* Provided API: Server read RPC - reads data from server file storage */
static int server_read(read_manager_t *mgr, server_file_t *file,
                                 size_t offset, size_t length,
                                 unsigned char *out_buffer) {
    mgr->read_rpc_count++;

    if (offset >= file->data_len) {
        return 0;
    }

    size_t actual_len = length;
    if (offset + length > file->data_len) {
        actual_len = file->data_len - offset;
    }

    memcpy(out_buffer, file->data + offset, actual_len);
    mgr->bytes_read += actual_len;
    return (int)actual_len;
}

"""

TEST_HARNESS = """

int main() {
    int passed = 0;
    read_manager_t mgr;
    unsigned char buffer[8192];

    /* Test 1: Basic read functionality */
    read_manager_init(&mgr, 1.0, 1024, 32);
    unsigned char test_data[1011];
    memcpy(test_data, "Hello World", 11);
    memset(test_data + 11, 'x', 1000);
    if (create_file(&mgr, "/test.txt", test_data, 1011) == 0) {
        int bytes = read_file(&mgr, "/test.txt", 0, 11, buffer);
        if (bytes == 11 && memcmp(buffer, "Hello World", 11) == 0) {
            printf("Test 1 (Basic read): PASS\\n");
            passed++;
        } else {
            printf("Test 1 (Basic read): FAIL (bytes=%d)\\n", bytes);
        }
    } else {
        printf("Test 1 (Basic read): FAIL (create failed)\\n");
    }

    /* Test 2: Sequential read reduces RPCs (expect at least 40% reduction) */
    read_manager_t mgr2;
    read_manager_init(&mgr2, 1.0, 1024, 32);
    unsigned char *file_data = malloc(64 * 1024);
    memset(file_data, 'x', 64 * 1024);
    create_file(&mgr2, "/seq.txt", file_data, 64 * 1024);

    for (int i = 0; i < 64; i++) {
        read_file(&mgr2, "/seq.txt", i * 1024, 1024, buffer);
    }

    int rpc_count = get_read_rpc_count(&mgr2);
    if (rpc_count <= 40) {  /* At least 40% reduction from 64 */
        printf("Test 2 (Sequential RPC reduction): PASS (%d RPCs for 64 reads)\\n", rpc_count);
        passed++;
    } else {
        printf("Test 2 (Sequential RPC reduction): FAIL (%d RPCs, expected <= 40)\\n", rpc_count);
    }
    free(file_data);

    /* Test 3: Data correctness with readahead */
    read_manager_t mgr3;
    read_manager_init(&mgr3, 1.0, 1024, 32);
    unsigned char *correct_data = malloc(25600);
    for (int i = 0; i < 25600; i++) {
        correct_data[i] = (unsigned char)(i % 256);
    }
    create_file(&mgr3, "/correct.txt", correct_data, 25600);

    int all_correct = 1;
    for (int i = 0; i < 25; i++) {
        int bytes = read_file(&mgr3, "/correct.txt", i * 1024, 1024, buffer);
        if (bytes != 1024) {
            all_correct = 0;
            break;
        }
        for (int j = 0; j < 1024; j++) {
            if (buffer[j] != correct_data[i * 1024 + j]) {
                all_correct = 0;
                break;
            }
        }
        if (!all_correct) break;
    }

    if (all_correct) {
        printf("Test 3 (Data correctness): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (Data correctness): FAIL\\n");
    }
    free(correct_data);

    /* Test 4: Random reads don't trigger excessive readahead */
    read_manager_t mgr4;
    read_manager_init(&mgr4, 1.0, 1024, 32);
    unsigned char *random_data = malloc(64 * 1024);
    memset(random_data, 'x', 64 * 1024);
    create_file(&mgr4, "/random.txt", random_data, 64 * 1024);

    size_t offsets[] = {32768, 4096, 61440, 8192, 40960};
    for (int i = 0; i < 5; i++) {
        read_file(&mgr4, "/random.txt", offsets[i], 1024, buffer);
    }

    rpc_count = get_read_rpc_count(&mgr4);
    if (rpc_count <= 10) {
        printf("Test 4 (Random reads): PASS (%d RPCs for 5 random reads)\\n", rpc_count);
        passed++;
    } else {
        printf("Test 4 (Random reads): FAIL (%d RPCs, expected <= 10)\\n", rpc_count);
    }
    free(random_data);

    /* Test 5: Performance - 20% reduction for sequential */
    read_manager_t mgr5;
    read_manager_init(&mgr5, 1.0, 4096, 16);
    unsigned char *perf_data = malloc(256 * 1024);
    memset(perf_data, 'y', 256 * 1024);
    create_file(&mgr5, "/perf.txt", perf_data, 256 * 1024);

    for (int i = 0; i < 64; i++) {
        read_file(&mgr5, "/perf.txt", i * 4096, 4096, buffer);
    }

    rpc_count = get_read_rpc_count(&mgr5);
    double reduction = (64.0 - rpc_count) / 64.0;
    if (reduction >= 0.20) {
        printf("Test 5 (Performance): PASS (%.1f%% reduction)\\n", reduction * 100);
        passed++;
    } else {
        printf("Test 5 (Performance): FAIL (%.1f%% reduction, need 20%%)\\n", reduction * 100);
    }
    free(perf_data);

    printf("Score: %d/5\\n", passed);

    /* Performance test */
    {
        read_manager_t perf_mgr;
        unsigned char perf_buffer[4096];
        struct timespec perf_ts_start, perf_ts_end;

        read_manager_init(&perf_mgr, 0.0, 1024, 32);
        unsigned char *perf_file_data = malloc(128 * 1024);
        memset(perf_file_data, 'Z', 128 * 1024);
        create_file(&perf_mgr, "/perf_test.txt", perf_file_data, 128 * 1024);

        clock_gettime(CLOCK_MONOTONIC, &perf_ts_start);
        for (int i = 0; i < 20000; i++) {
            read_file(&perf_mgr, "/perf_test.txt", (i % 128) * 1024, 1024, perf_buffer);
        }
        clock_gettime(CLOCK_MONOTONIC, &perf_ts_end);

        double perf_time = (perf_ts_end.tv_sec - perf_ts_start.tv_sec) + (perf_ts_end.tv_nsec - perf_ts_start.tv_nsec) / 1e9;
        printf("PERF_TIME: %f\\n", perf_time);
        free(perf_file_data);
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
