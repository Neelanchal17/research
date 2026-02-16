#!/usr/bin/env python3
"""
Evaluation script for Write Coalescing Implementation.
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

typedef uint8_t u8;
typedef uint16_t u16;
typedef uint32_t u32;
typedef uint64_t u64;

#define MAX_FILES 8
#define MAX_PATH_LEN 128
#define MAX_FILE_SIZE 32768
#define MAX_PENDING_WRITES 256

/* A single pending write operation */
typedef struct {
    int offset;
    int data_len;
    uint8_t data[256];  /* Max 256 bytes per write */
    bool in_use;
} pending_write_t;

/* Per-file state including disk data and pending writes */
typedef struct {
    char path[MAX_PATH_LEN];
    uint8_t disk_data[MAX_FILE_SIZE];
    int disk_data_len;
    pending_write_t pending[MAX_PENDING_WRITES];
    int pending_count;
    bool in_use;
} file_state_t;

/* Main write coalescer structure */
typedef struct {
    float disk_latency_ms;
    int coalesce_threshold;
    int max_gap;
    int disk_write_count;
    int bytes_written;
    int pending_size;  /* Total bytes in pending writes */
    file_state_t files[MAX_FILES];
} write_coalescer_t;

/* Test harness stats function - reads counters from the coalescer structure */
int coalescer_get_stats(write_coalescer_t *wc, int *disk_write_count, int *bytes_written) {
    if (disk_write_count) *disk_write_count = wc->disk_write_count;
    if (bytes_written) *bytes_written = wc->bytes_written;
    return 0;
}

/* Provided API: Find or create file state for a path */
static file_state_t* find_or_create_file(write_coalescer_t *wc, const char *path) {
    /* First, try to find existing */
    for (int i = 0; i < MAX_FILES; i++) {
        if (wc->files[i].in_use && strcmp(wc->files[i].path, path) == 0) {
            return &wc->files[i];
        }
    }
    /* Not found, create new */
    for (int i = 0; i < MAX_FILES; i++) {
        if (!wc->files[i].in_use) {
            file_state_t *fs = &wc->files[i];
            strncpy(fs->path, path, MAX_PATH_LEN - 1);
            fs->path[MAX_PATH_LEN - 1] = '\\0';
            fs->disk_data_len = 0;
            fs->pending_count = 0;
            fs->in_use = true;
            memset(fs->disk_data, 0, MAX_FILE_SIZE);
            for (int j = 0; j < MAX_PENDING_WRITES; j++) {
                fs->pending[j].in_use = false;
            }
            return fs;
        }
    }
    return NULL;  /* No space */
}

/* Provided API: Find file state (read-only lookup) */
static file_state_t* find_file(write_coalescer_t *wc, const char *path) {
    for (int i = 0; i < MAX_FILES; i++) {
        if (wc->files[i].in_use && strcmp(wc->files[i].path, path) == 0) {
            return &wc->files[i];
        }
    }
    return NULL;
}

/* Provided API: Perform actual disk write */
static void disk_write(write_coalescer_t *wc, file_state_t *fs, int offset,
                       const uint8_t *data, int data_len) {
    wc->disk_write_count++;
    wc->bytes_written += data_len;

    /* Extend disk_data_len if needed */
    if (offset + data_len > fs->disk_data_len) {
        fs->disk_data_len = offset + data_len;
    }

    /* Copy data to disk */
    memcpy(fs->disk_data + offset, data, data_len);
}

"""

TEST_HARNESS = """

int main() {
    int passed = 0;
    uint8_t buffer[1024];
    int disk_writes, bytes_written;

    /* Allocate on heap to avoid stack overflow */
    write_coalescer_t *wc = (write_coalescer_t *)malloc(sizeof(write_coalescer_t));

    /* Test 1: Basic write functionality */
    coalescer_init(wc, 1.0, 65536, 4096);
    const char *hello = "Hello";
    coalescer_write(wc, "/test.txt", 0, (const uint8_t *)hello, 5);
    coalescer_sync(wc);
    int read_len = coalescer_read(wc, "/test.txt", 0, 5, buffer);
    if (read_len == 5 && memcmp(buffer, "Hello", 5) == 0) {
        printf("Test 1 (Basic write): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (Basic write): FAIL - read_len=%d\\n", read_len);
    }

    /* Test 2: Coalescing reduces disk writes */
    write_coalescer_t *wc2 = (write_coalescer_t *)malloc(sizeof(write_coalescer_t));
    coalescer_init(wc2, 1.0, 65536, 4096);
    uint8_t block[64];
    memset(block, 'x', 64);
    for (int i = 0; i < 100; i++) {
        coalescer_write(wc2, "/coalesce.txt", i * 64, block, 64);
    }
    coalescer_sync(wc2);
    coalescer_get_stats(wc2, &disk_writes, &bytes_written);
    if (disk_writes <= 30) {  /* 70% reduction from 100 writes */
        printf("Test 2 (Coalescing): PASS - %d writes for 100 inputs\\n", disk_writes);
        passed++;
    } else {
        printf("Test 2 (Coalescing): FAIL - %d writes (expected <= 30)\\n", disk_writes);
    }
    free(wc2);

    /* Test 3: Overlapping writes - later wins */
    write_coalescer_t *wc3 = (write_coalescer_t *)malloc(sizeof(write_coalescer_t));
    coalescer_init(wc3, 1.0, 65536, 4096);
    coalescer_write(wc3, "/overlap.txt", 0, (const uint8_t *)"AAAA", 4);
    coalescer_write(wc3, "/overlap.txt", 2, (const uint8_t *)"BB", 2);
    coalescer_sync(wc3);
    read_len = coalescer_read(wc3, "/overlap.txt", 0, 4, buffer);
    if (read_len == 4 && memcmp(buffer, "AABB", 4) == 0) {
        printf("Test 3 (Overlapping writes): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (Overlapping writes): FAIL - got %.4s\\n", buffer);
    }
    free(wc3);

    /* Test 4: Read sees pending writes */
    write_coalescer_t *wc4 = (write_coalescer_t *)malloc(sizeof(write_coalescer_t));
    coalescer_init(wc4, 1.0, 65536, 4096);
    coalescer_write(wc4, "/pending.txt", 0, (const uint8_t *)"pending", 7);
    read_len = coalescer_read(wc4, "/pending.txt", 0, 7, buffer);
    if (read_len == 7 && memcmp(buffer, "pending", 7) == 0) {
        printf("Test 4 (Read pending): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (Read pending): FAIL\\n");
    }
    free(wc4);

    /* Test 5: Performance - 70% reduction */
    write_coalescer_t *wc5 = (write_coalescer_t *)malloc(sizeof(write_coalescer_t));
    coalescer_init(wc5, 1.0, 32768, 1024);
    uint8_t block2[128];
    memset(block2, 'y', 128);
    for (int i = 0; i < 200; i++) {
        coalescer_write(wc5, "/perf.txt", i * 128, block2, 128);
    }
    coalescer_sync(wc5);
    coalescer_get_stats(wc5, &disk_writes, &bytes_written);
    float reduction = (200.0 - disk_writes) / 200.0;
    if (reduction >= 0.70) {
        printf("Test 5 (Performance): PASS - %.1f%% reduction\\n", reduction * 100);
        passed++;
    } else {
        printf("Test 5 (Performance): FAIL - %.1f%% reduction (need 70%%)\\n", reduction * 100);
    }
    free(wc5);

    free(wc);
    printf("Score: %d/5\\n", passed);

    /* Performance test */
    {
        write_coalescer_t *perf_wc = (write_coalescer_t *)malloc(sizeof(write_coalescer_t));
        uint8_t perf_block[128];
        struct timespec perf_ts_start, perf_ts_end;

        coalescer_init(perf_wc, 0.0, 65536, 4096);
        memset(perf_block, 'Z', 128);

        clock_gettime(CLOCK_MONOTONIC, &perf_ts_start);
        for (int i = 0; i < 10000; i++) {
            coalescer_write(perf_wc, "/perf_test.txt", (i % 256) * 128, perf_block, 128);
            if (i % 256 == 255) {
                coalescer_sync(perf_wc);
            }
        }
        coalescer_sync(perf_wc);
        clock_gettime(CLOCK_MONOTONIC, &perf_ts_end);

        double perf_time = (perf_ts_end.tv_sec - perf_ts_start.tv_sec) + (perf_ts_end.tv_nsec - perf_ts_start.tv_nsec) / 1e9;
        printf("PERF_TIME: %f\\n", perf_time);
        free(perf_wc);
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
