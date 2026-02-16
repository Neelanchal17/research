#!/usr/bin/env python3
"""
Evaluation script for Optimize Large File Transfer with Pipelining.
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

#define MAX_FILES 16
#define MAX_PATH_LEN 256
#define MAX_FILE_SIZE 262144  /* 256 KB */
#define MAX_CHUNKS 64

typedef struct {
    char path[MAX_PATH_LEN];
    char *data;           /* Dynamically allocated */
    int size;
    bool in_use;
} file_entry_t;

typedef struct {
    double network_latency_ms;
    double bandwidth_mbps;
    int pipeline_depth;
    int rpc_count;
    file_entry_t files[MAX_FILES];
    pthread_mutex_t rpc_lock;
} pipelined_file_transfer_t;

/* Thread argument structure for pipelined reads */
typedef struct {
    pipelined_file_transfer_t *pft;
    const char *path;
    int offset;
    int length;
    char *data_out;
    int bytes_read;
} chunk_read_args_t;

/* Helper function to get current time in milliseconds */
static inline double get_time_ms(void) {
    struct timeval tv;
    gettimeofday(&tv, NULL);
    return tv.tv_sec * 1000.0 + tv.tv_usec / 1000.0;
}

"""

TEST_HARNESS = """

int main() {
    int passed = 0;
    pipelined_file_transfer_t *pft = malloc(sizeof(pipelined_file_transfer_t));
    char *buffer = malloc(MAX_FILE_SIZE);
    double start_time, pipelined_time, sequential_time;

    /* Test 1: Basic functionality - create and read file */
    pft_init(pft, 1.0, 1000.0, 8);
    pft_create_file(pft, "/test.txt", 1000);
    int bytes = pft_read_file(pft, "/test.txt", 500, buffer);
    if (bytes == 1000) {
        int correct = 1;
        for (int i = 0; i < 1000; i++) {
            if (buffer[i] != 'x') {
                correct = 0;
                break;
            }
        }
        if (correct) {
            printf("Test 1 (Basic functionality): PASS\\n");
            passed++;
        } else {
            printf("Test 1 (Basic functionality): FAIL - data corruption\\n");
        }
    } else {
        printf("Test 1 (Basic functionality): FAIL - got %d bytes, expected 1000\\n", bytes);
    }

    /* Test 2: Data integrity with pipelining */
    pipelined_file_transfer_t *pft2 = malloc(sizeof(pipelined_file_transfer_t));
    pft_init(pft2, 5.0, 1000.0, 4);
    pft_create_file(pft2, "/integrity.txt", 10000);
    bytes = pft_read_file(pft2, "/integrity.txt", 1000, buffer);
    if (bytes == 10000) {
        int correct = 1;
        for (int i = 0; i < 10000; i++) {
            if (buffer[i] != 'x') {
                correct = 0;
                break;
            }
        }
        if (correct) {
            printf("Test 2 (Data integrity): PASS\\n");
            passed++;
        } else {
            printf("Test 2 (Data integrity): FAIL - data corruption\\n");
        }
    } else {
        printf("Test 2 (Data integrity): FAIL - got %d bytes\\n", bytes);
    }
    free(pft2);

    /* Test 3: Pipelining improves throughput */
    /* First, measure sequential baseline with pipeline_depth=1 */
    pipelined_file_transfer_t *pft3_seq = malloc(sizeof(pipelined_file_transfer_t));
    pft_init(pft3_seq, 20.0, 10000.0, 1);  /* depth=1 means sequential */
    pft_create_file(pft3_seq, "/seq_speed.txt", 100000);

    start_time = get_time_ms();
    pft_read_file(pft3_seq, "/seq_speed.txt", 10000, buffer);
    sequential_time = get_time_ms() - start_time;
    free(pft3_seq);

    /* Now measure pipelined with depth=10 */
    pipelined_file_transfer_t *pft3 = malloc(sizeof(pipelined_file_transfer_t));
    pft_init(pft3, 20.0, 10000.0, 10);
    pft_create_file(pft3, "/speed.txt", 100000);

    start_time = get_time_ms();
    bytes = pft_read_file(pft3, "/speed.txt", 10000, buffer);  /* 10 chunks */
    pipelined_time = get_time_ms() - start_time;

    if (pipelined_time < sequential_time * 0.6) {  /* At least 40% faster */
        printf("Test 3 (Speedup): PASS - %.1fms vs %.1fms sequential\\n",
               pipelined_time, sequential_time);
        passed++;
    } else {
        printf("Test 3 (Speedup): FAIL - %.1fms (expected < %.1fms)\\n",
               pipelined_time, sequential_time * 0.6);
    }
    free(pft3);

    /* Test 4: Configurable pipeline depth - deeper pipeline should be faster or equal */
    pipelined_file_transfer_t *pft4_shallow = malloc(sizeof(pipelined_file_transfer_t));
    pipelined_file_transfer_t *pft4_deep = malloc(sizeof(pipelined_file_transfer_t));
    pft_init(pft4_shallow, 10.0, 10000.0, 2);
    pft_init(pft4_deep, 10.0, 10000.0, 8);

    pft_create_file(pft4_shallow, "/depth.txt", 80000);
    pft_create_file(pft4_deep, "/depth.txt", 80000);

    start_time = get_time_ms();
    pft_read_file(pft4_shallow, "/depth.txt", 10000, buffer);
    double shallow_time = get_time_ms() - start_time;

    start_time = get_time_ms();
    pft_read_file(pft4_deep, "/depth.txt", 10000, buffer);
    double deep_time = get_time_ms() - start_time;

    if (deep_time <= shallow_time + 5.0) {  /* Allow 5ms tolerance */
        printf("Test 4 (Pipeline depth): PASS - deep=%.1fms <= shallow=%.1fms\\n",
               deep_time, shallow_time);
        passed++;
    } else {
        printf("Test 4 (Pipeline depth): FAIL - deeper pipeline not faster\\n");
    }
    free(pft4_shallow);
    free(pft4_deep);

    /* Test 5: 2x throughput improvement */
    /* First, measure sequential baseline with pipeline_depth=1 */
    pipelined_file_transfer_t *pft5_seq = malloc(sizeof(pipelined_file_transfer_t));
    pft_init(pft5_seq, 25.0, 10000.0, 1);  /* depth=1 means sequential */
    pft_create_file(pft5_seq, "/seq_perf.txt", 200000);

    start_time = get_time_ms();
    pft_read_file(pft5_seq, "/seq_perf.txt", 25000, buffer);  /* 8 chunks sequentially */
    sequential_time = get_time_ms() - start_time;
    free(pft5_seq);

    /* Now measure pipelined with depth=8 */
    pipelined_file_transfer_t *pft5 = malloc(sizeof(pipelined_file_transfer_t));
    pft_init(pft5, 25.0, 10000.0, 8);
    pft_create_file(pft5, "/perf.txt", 200000);

    start_time = get_time_ms();
    pft_read_file(pft5, "/perf.txt", 25000, buffer);  /* 8 chunks */
    double actual_time = get_time_ms() - start_time;

    double speedup = sequential_time / (actual_time > 0.001 ? actual_time : 0.001);

    if (speedup >= 2.0) {
        printf("Test 5 (2x speedup): PASS - %.1fx speedup (%.1fms vs %.1fms seq)\\n",
               speedup, actual_time, sequential_time);
        passed++;
    } else {
        printf("Test 5 (2x speedup): FAIL - %.1fx speedup (need 2x)\\n", speedup);
    }
    free(pft5);

    free(buffer);
    free(pft);
    printf("Score: %d/5\\n", passed);

    /* Performance test */
    {
        pipelined_file_transfer_t *perf_pft = malloc(sizeof(pipelined_file_transfer_t));
        char *perf_buf = malloc(MAX_FILE_SIZE);
        struct timespec perf_ts_start, perf_ts_end;

        pft_init(perf_pft, 0.0, 100000.0, 8);
        pft_create_file(perf_pft, "/perfbig.txt", 100000);

        clock_gettime(CLOCK_MONOTONIC, &perf_ts_start);
        for (int i = 0; i < 500; i++) {
            pft_read_file(perf_pft, "/perfbig.txt", 10000, perf_buf);
        }
        clock_gettime(CLOCK_MONOTONIC, &perf_ts_end);

        double perf_time = (perf_ts_end.tv_sec - perf_ts_start.tv_sec) + (perf_ts_end.tv_nsec - perf_ts_start.tv_nsec) / 1e9;
        printf("PERF_TIME: %f\\n", perf_time);
        free(perf_buf);
        free(perf_pft);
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
