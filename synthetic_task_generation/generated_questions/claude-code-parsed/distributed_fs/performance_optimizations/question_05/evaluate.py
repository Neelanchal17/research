#!/usr/bin/env python3
"""
Evaluation script for Reduce Callback Overhead with Bulk Callback Operations.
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

#define MAX_CLIENTS 32
#define MAX_CACHED_FILES 128
#define MAX_PATH_LEN 256
#define MAX_CLIENT_ID 64
#define MAX_PENDING_NOTIFICATIONS 256

/* Callback handler function type - receives array of paths and count */
typedef void (*callback_handler_t)(const char **paths, int count);

/* Per-client cached file tracking */
typedef struct {
    char path[MAX_PATH_LEN];
    bool in_use;
} cached_file_t;

/* Per-client pending notification tracking */
typedef struct {
    char path[MAX_PATH_LEN];
    bool in_use;
} pending_notification_t;

/* Client info structure */
typedef struct {
    char client_id[MAX_CLIENT_ID];
    bool in_use;
    cached_file_t cached_files[MAX_CACHED_FILES];
    int cached_count;
    pending_notification_t pending[MAX_PENDING_NOTIFICATIONS];
    int pending_count;
    callback_handler_t handler;  /* Set by test harness */
} client_info_t;

/* Callback manager structure */
typedef struct {
    float callback_latency_ms;
    int max_batch_size;
    float batch_timeout_ms;
    int callback_rpc_count;
    int total_notifications;
    client_info_t clients[MAX_CLIENTS];
    int client_count;
} callback_manager_t;

/* Helper to set client handler (used by test harness) */
void set_client_handler(callback_manager_t *mgr, const char *client_id, callback_handler_t handler) {
    for (int i = 0; i < MAX_CLIENTS; i++) {
        if (mgr->clients[i].in_use && strcmp(mgr->clients[i].client_id, client_id) == 0) {
            mgr->clients[i].handler = handler;
            return;
        }
    }
}

"""

TEST_HARNESS = """

/* Global arrays to collect received notifications for testing */
static char g_received1[MAX_PENDING_NOTIFICATIONS][MAX_PATH_LEN];
static int g_received1_count = 0;

static char g_received2[MAX_PENDING_NOTIFICATIONS][MAX_PATH_LEN];
static int g_received2_count = 0;

static char g_received_c1[MAX_PENDING_NOTIFICATIONS][MAX_PATH_LEN];
static int g_received_c1_count = 0;

static char g_received_c2[MAX_PENDING_NOTIFICATIONS][MAX_PATH_LEN];
static int g_received_c2_count = 0;

static char g_received5[MAX_PENDING_NOTIFICATIONS][MAX_PATH_LEN];
static int g_received5_count = 0;

void handler1(const char **paths, int count) {
    for (int i = 0; i < count && g_received1_count < MAX_PENDING_NOTIFICATIONS; i++) {
        strncpy(g_received1[g_received1_count], paths[i], MAX_PATH_LEN - 1);
        g_received1[g_received1_count][MAX_PATH_LEN - 1] = '\\0';
        g_received1_count++;
    }
}

void handler2(const char **paths, int count) {
    for (int i = 0; i < count && g_received2_count < MAX_PENDING_NOTIFICATIONS; i++) {
        strncpy(g_received2[g_received2_count], paths[i], MAX_PATH_LEN - 1);
        g_received2[g_received2_count][MAX_PATH_LEN - 1] = '\\0';
        g_received2_count++;
    }
}

void handler_c1(const char **paths, int count) {
    for (int i = 0; i < count && g_received_c1_count < MAX_PENDING_NOTIFICATIONS; i++) {
        strncpy(g_received_c1[g_received_c1_count], paths[i], MAX_PATH_LEN - 1);
        g_received_c1[g_received_c1_count][MAX_PATH_LEN - 1] = '\\0';
        g_received_c1_count++;
    }
}

void handler_c2(const char **paths, int count) {
    for (int i = 0; i < count && g_received_c2_count < MAX_PENDING_NOTIFICATIONS; i++) {
        strncpy(g_received_c2[g_received_c2_count], paths[i], MAX_PATH_LEN - 1);
        g_received_c2[g_received_c2_count][MAX_PATH_LEN - 1] = '\\0';
        g_received_c2_count++;
    }
}

void handler5(const char **paths, int count) {
    for (int i = 0; i < count && g_received5_count < MAX_PENDING_NOTIFICATIONS; i++) {
        strncpy(g_received5[g_received5_count], paths[i], MAX_PATH_LEN - 1);
        g_received5[g_received5_count][MAX_PATH_LEN - 1] = '\\0';
        g_received5_count++;
    }
}

int contains_path(char arr[][MAX_PATH_LEN], int count, const char *path) {
    for (int i = 0; i < count; i++) {
        if (strcmp(arr[i], path) == 0) return 1;
    }
    return 0;
}

int main() {
    int passed = 0;
    int rpc_count;

    /* Test 1: Basic callback functionality */
    {
        callback_manager_t mgr;
        callback_manager_init(&mgr, 1.0, 16, 50.0);
        register_client(&mgr, "client1");
        set_client_handler(&mgr, "client1", handler1);
        client_caches_file(&mgr, "client1", "/file.txt");
        notify_file_modified(&mgr, "/file.txt", "client2");
        flush_pending(&mgr);

        if (contains_path(g_received1, g_received1_count, "/file.txt")) {
            printf("Test 1 (Basic callback): PASS\\n");
            passed++;
        } else {
            printf("Test 1 (Basic callback): FAIL - callback not received\\n");
        }
    }

    /* Test 2: Batching reduces RPC count */
    {
        callback_manager_t mgr2;
        callback_manager_init(&mgr2, 1.0, 50, 50.0);
        register_client(&mgr2, "client1");
        set_client_handler(&mgr2, "client1", handler2);

        for (int i = 0; i < 20; i++) {
            char path[64];
            sprintf(path, "/file%d.txt", i);
            client_caches_file(&mgr2, "client1", path);
        }

        const char *paths[20];
        char path_storage[20][64];
        for (int i = 0; i < 20; i++) {
            sprintf(path_storage[i], "/file%d.txt", i);
            paths[i] = path_storage[i];
        }
        notify_files_modified(&mgr2, paths, 20, "client2");

        get_stats(&mgr2, &rpc_count);

        /* 20 notifications should require much fewer than 20 RPCs (70% reduction means <= 6) */
        if (rpc_count <= 6) {
            printf("Test 2 (Batching reduces RPC): PASS - %d RPCs for 20 notifications\\n", rpc_count);
            passed++;
        } else {
            printf("Test 2 (Batching reduces RPC): FAIL - %d RPCs (expected <= 6)\\n", rpc_count);
        }
    }

    /* Test 3: All notifications delivered */
    {
        if (g_received2_count == 20) {
            printf("Test 3 (All delivered): PASS - all 20 notifications delivered\\n");
            passed++;
        } else {
            printf("Test 3 (All delivered): FAIL - only %d of 20 delivered\\n", g_received2_count);
        }
    }

    /* Test 4: Multiple clients */
    {
        callback_manager_t mgr4;
        callback_manager_init(&mgr4, 1.0, 16, 50.0);
        register_client(&mgr4, "c1");
        register_client(&mgr4, "c2");
        set_client_handler(&mgr4, "c1", handler_c1);
        set_client_handler(&mgr4, "c2", handler_c2);
        client_caches_file(&mgr4, "c1", "/shared.txt");
        client_caches_file(&mgr4, "c2", "/shared.txt");
        notify_file_modified(&mgr4, "/shared.txt", "c3");
        flush_pending(&mgr4);

        int c1_got = contains_path(g_received_c1, g_received_c1_count, "/shared.txt");
        int c2_got = contains_path(g_received_c2, g_received_c2_count, "/shared.txt");

        if (c1_got && c2_got) {
            printf("Test 4 (Multiple clients): PASS\\n");
            passed++;
        } else {
            printf("Test 4 (Multiple clients): FAIL - not all clients notified\\n");
        }
    }

    /* Test 5: Performance - 70% reduction on larger batch */
    {
        callback_manager_t mgr5;
        callback_manager_init(&mgr5, 1.0, 20, 50.0);
        register_client(&mgr5, "client");
        set_client_handler(&mgr5, "client", handler5);

        for (int i = 0; i < 50; i++) {
            char path[64];
            sprintf(path, "/f%d.txt", i);
            client_caches_file(&mgr5, "client", path);
        }

        const char *paths[50];
        char path_storage[50][64];
        for (int i = 0; i < 50; i++) {
            sprintf(path_storage[i], "/f%d.txt", i);
            paths[i] = path_storage[i];
        }
        notify_files_modified(&mgr5, paths, 50, "other");

        get_stats(&mgr5, &rpc_count);
        float reduction = (50.0 - rpc_count) / 50.0;

        if (reduction >= 0.70) {
            printf("Test 5 (Performance 70%% reduction): PASS - %.1f%% reduction\\n", reduction * 100);
            passed++;
        } else {
            printf("Test 5 (Performance 70%% reduction): FAIL - %.1f%% reduction (need 70%%)\\n", reduction * 100);
        }
    }

    printf("Score: %d/5\\n", passed);

    /* Performance test */
    {
        callback_manager_t perf_mgr;
        struct timespec perf_ts_start, perf_ts_end;

        callback_manager_init(&perf_mgr, 0.0, 100, 50.0);
        register_client(&perf_mgr, "perf_client");
        set_client_handler(&perf_mgr, "perf_client", handler5);

        for (int i = 0; i < 100; i++) {
            char path[64];
            sprintf(path, "/pf%d.txt", i);
            client_caches_file(&perf_mgr, "perf_client", path);
        }

        clock_gettime(CLOCK_MONOTONIC, &perf_ts_start);
        for (int iter = 0; iter < 500; iter++) {
            const char *paths[10];
            char path_storage[10][64];
            for (int i = 0; i < 10; i++) {
                sprintf(path_storage[i], "/pf%d.txt", i % 100);
                paths[i] = path_storage[i];
            }
            notify_files_modified(&perf_mgr, paths, 10, "other");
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
