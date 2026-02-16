#!/usr/bin/env python3
"""
Evaluation script for AFS-Style Callback Manager Implementation.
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

#define MAX_CALLBACKS 256
#define MAX_CLIENT_ID 64

/* Callback states */
#define CB_STATE_VALID   0
#define CB_STATE_BROKEN  1
#define CB_STATE_EXPIRED 2

typedef struct {
    char client_id[MAX_CLIENT_ID];
    uint32_t inode_num;
    double registered_at;
    double expires_at;
    int state;  /* CB_STATE_VALID, CB_STATE_BROKEN, or CB_STATE_EXPIRED */
    bool in_use;
} callback_t;

typedef struct {
    double default_timeout;
    int callback_count;
    callback_t callbacks[MAX_CALLBACKS];
} callback_manager_t;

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
    callback_manager_t mgr;
    callback_t cb;
    char broken_clients[MAX_CALLBACKS][MAX_CLIENT_ID];
    char client_ids[MAX_CALLBACKS][MAX_CLIENT_ID];

    /* Test 1: Initialize and register callback */
    callback_manager_init(&mgr, 10.0);
    if (register_callback(&mgr, "client1", 100, &cb) == 0 &&
        strcmp(cb.client_id, "client1") == 0 &&
        cb.inode_num == 100 &&
        cb.state == CB_STATE_VALID) {
        printf("Test 1 (Register callback): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (Register callback): FAIL\\n");
    }

    /* Test 2: Multiple clients register for same file */
    register_callback(&mgr, "client2", 100, &cb);
    register_callback(&mgr, "client3", 100, &cb);
    int count = get_clients_with_callback(&mgr, 100, client_ids);
    int found_all = (count == 3);
    if (found_all) {
        int found1 = 0, found2 = 0, found3 = 0;
        for (int i = 0; i < count; i++) {
            if (strcmp(client_ids[i], "client1") == 0) found1 = 1;
            if (strcmp(client_ids[i], "client2") == 0) found2 = 1;
            if (strcmp(client_ids[i], "client3") == 0) found3 = 1;
        }
        found_all = found1 && found2 && found3;
    }
    if (found_all) {
        printf("Test 2 (Multiple clients register): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (Multiple clients register): FAIL\\n");
    }

    /* Test 3: Break callbacks on modification */
    int broken_count = break_callbacks(&mgr, 100, "client1", broken_clients);
    if (broken_count == 2) {
        int found2 = 0, found3 = 0;
        for (int i = 0; i < broken_count; i++) {
            if (strcmp(broken_clients[i], "client2") == 0) found2 = 1;
            if (strcmp(broken_clients[i], "client3") == 0) found3 = 1;
        }
        if (found2 && found3) {
            printf("Test 3 (Break callbacks): PASS\\n");
            passed++;
        } else {
            printf("Test 3 (Break callbacks): FAIL\\n");
        }
    } else {
        printf("Test 3 (Break callbacks): FAIL\\n");
    }

    /* Test 4: Modifier's callback remains valid */
    int state = get_callback_state(&mgr, "client1", 100);
    if (state == CB_STATE_VALID) {
        printf("Test 4 (Modifier callback valid): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (Modifier callback valid): FAIL\\n");
    }

    /* Test 5: Broken callback state */
    state = get_callback_state(&mgr, "client2", 100);
    if (state == CB_STATE_BROKEN) {
        printf("Test 5 (Broken callback state): PASS\\n");
        passed++;
    } else {
        printf("Test 5 (Broken callback state): FAIL\\n");
    }

    /* Test 6: Renew callback */
    callback_manager_t mgr2;
    callback_manager_init(&mgr2, 10.0);
    register_callback(&mgr2, "clientA", 200, &cb);
    usleep(100000);  /* Sleep 0.1 seconds */
    if (renew_callback(&mgr2, "clientA", 200) == 0) {
        printf("Test 6 (Renew callback): PASS\\n");
        passed++;
    } else {
        printf("Test 6 (Renew callback): FAIL\\n");
    }

    /* Test 7: Remove client callbacks */
    callback_manager_t mgr3;
    callback_manager_init(&mgr3, 300.0);
    register_callback(&mgr3, "clientX", 300, &cb);
    register_callback(&mgr3, "clientX", 301, &cb);
    register_callback(&mgr3, "clientX", 302, &cb);
    int removed = remove_client_callbacks(&mgr3, "clientX");
    if (removed == 3 && get_callback_state(&mgr3, "clientX", 300) < 0) {
        printf("Test 7 (Remove client callbacks): PASS\\n");
        passed++;
    } else {
        printf("Test 7 (Remove client callbacks): FAIL\\n");
    }

    /* Test 8: Expired callback cleanup */
    callback_manager_t mgr4;
    callback_manager_init(&mgr4, 0.1);  /* Very short timeout */
    register_callback(&mgr4, "clientY", 400, &cb);
    usleep(200000);  /* Sleep 0.2 seconds */
    int cleaned = cleanup_expired(&mgr4);
    if (cleaned >= 1 && get_callback_state(&mgr4, "clientY", 400) < 0) {
        printf("Test 8 (Expired callback cleanup): PASS\\n");
        passed++;
    } else {
        printf("Test 8 (Expired callback cleanup): FAIL\\n");
    }

    /* Test 9: Edge case - register callback with empty client_id behavior */
    callback_manager_t mgr5;
    callback_manager_init(&mgr5, 10.0);
    if (register_callback(&mgr5, "", 500, &cb) == 0 &&
        cb.inode_num == 500 && cb.state == CB_STATE_VALID) {
        printf("Test 9 (Empty client_id registration): PASS\\n");
        passed++;
    } else {
        printf("Test 9 (Empty client_id registration): FAIL\\n");
    }

    /* Test 10: Edge case - renew non-existent callback returns error */
    callback_manager_t mgr6;
    callback_manager_init(&mgr6, 10.0);
    if (renew_callback(&mgr6, "nonexistent", 999) < 0) {
        printf("Test 10 (Renew nonexistent callback): PASS\\n");
        passed++;
    } else {
        printf("Test 10 (Renew nonexistent callback): FAIL\\n");
    }

    /* Test 11: Edge case - break callbacks when modifier is only client (no others to break) */
    callback_manager_t mgr7;
    callback_manager_init(&mgr7, 10.0);
    register_callback(&mgr7, "soleClient", 600, &cb);
    int sole_broken = break_callbacks(&mgr7, 600, "soleClient", broken_clients);
    if (sole_broken == 0 && get_callback_state(&mgr7, "soleClient", 600) == CB_STATE_VALID) {
        printf("Test 11 (Break with sole modifier): PASS\\n");
        passed++;
    } else {
        printf("Test 11 (Break with sole modifier): FAIL\\n");
    }

    /* Test 12: Stress test - register 200 callbacks across multiple files and clients */
    callback_manager_t mgr8;
    callback_manager_init(&mgr8, 300.0);
    int stress_success = 1;
    for (int i = 0; i < 200; i++) {
        char client_name[MAX_CLIENT_ID];
        snprintf(client_name, MAX_CLIENT_ID, "stress_client_%d", i);
        int ret = register_callback(&mgr8, client_name, 700 + (i % 50), &cb);
        if (ret != 0) {
            stress_success = 0;
            break;
        }
    }
    if (stress_success && mgr8.callback_count == 200) {
        printf("Test 12 (Stress test 200 callbacks): PASS\\n");
        passed++;
    } else {
        printf("Test 12 (Stress test 200 callbacks): FAIL\\n");
    }

    /* Test 13: Bulk break callbacks - multiple clients on same file */
    callback_manager_t mgr9;
    callback_manager_init(&mgr9, 300.0);
    for (int i = 0; i < 50; i++) {
        char client_name[MAX_CLIENT_ID];
        snprintf(client_name, MAX_CLIENT_ID, "bulk_client_%d", i);
        register_callback(&mgr9, client_name, 800, &cb);
    }
    int bulk_broken = break_callbacks(&mgr9, 800, "bulk_client_0", broken_clients);
    int all_broken_correct = (bulk_broken == 49);
    if (all_broken_correct) {
        /* Verify modifier's callback is still valid */
        if (get_callback_state(&mgr9, "bulk_client_0", 800) == CB_STATE_VALID) {
            /* Verify all others are broken */
            int broken_verified = 1;
            for (int i = 1; i < 50; i++) {
                char client_name[MAX_CLIENT_ID];
                snprintf(client_name, MAX_CLIENT_ID, "bulk_client_%d", i);
                if (get_callback_state(&mgr9, client_name, 800) != CB_STATE_BROKEN) {
                    broken_verified = 0;
                    break;
                }
            }
            if (broken_verified) {
                printf("Test 13 (Bulk break 50 callbacks): PASS\\n");
                passed++;
            } else {
                printf("Test 13 (Bulk break 50 callbacks): FAIL - not all broken\\n");
            }
        } else {
            printf("Test 13 (Bulk break 50 callbacks): FAIL - modifier not valid\\n");
        }
    } else {
        printf("Test 13 (Bulk break 50 callbacks): FAIL - count=%d\\n", bulk_broken);
    }

    /* Test 14: Concurrent file operations - multiple files, multiple clients */
    callback_manager_t mgr10;
    callback_manager_init(&mgr10, 300.0);
    /* Register callbacks for 20 files with 5 clients each */
    for (int file = 0; file < 20; file++) {
        for (int cli = 0; cli < 5; cli++) {
            char client_name[MAX_CLIENT_ID];
            snprintf(client_name, MAX_CLIENT_ID, "multi_cli_%d", cli);
            register_callback(&mgr10, client_name, 900 + file, &cb);
        }
    }
    /* Break callbacks on file 910 by client 2 */
    int multi_broken = break_callbacks(&mgr10, 910, "multi_cli_2", broken_clients);
    /* Should break 4 (all except modifier) */
    int multi_correct = (multi_broken == 4);
    /* Verify other files unaffected */
    int other_files_valid = 1;
    for (int file = 0; file < 20; file++) {
        if (file == 10) continue;  /* Skip file 910 */
        int valid_count = get_clients_with_callback(&mgr10, 900 + file, client_ids);
        if (valid_count != 5) {
            other_files_valid = 0;
            break;
        }
    }
    if (multi_correct && other_files_valid) {
        printf("Test 14 (Multi-file isolation): PASS\\n");
        passed++;
    } else {
        printf("Test 14 (Multi-file isolation): FAIL\\n");
    }

    /* Test 15: Callback count consistency after multiple operations */
    callback_manager_t mgr11;
    callback_manager_init(&mgr11, 0.05);  /* 50ms timeout */
    for (int i = 0; i < 30; i++) {
        char client_name[MAX_CLIENT_ID];
        snprintf(client_name, MAX_CLIENT_ID, "count_cli_%d", i);
        register_callback(&mgr11, client_name, 1000 + (i % 10), &cb);
    }
    int initial_count = mgr11.callback_count;
    /* Remove 10 client callbacks */
    for (int i = 0; i < 10; i++) {
        char client_name[MAX_CLIENT_ID];
        snprintf(client_name, MAX_CLIENT_ID, "count_cli_%d", i);
        remove_client_callbacks(&mgr11, client_name);
    }
    /* Wait for expiration */
    usleep(100000);
    int cleaned2 = cleanup_expired(&mgr11);
    /* Remaining should be 20 - cleaned */
    int remaining = mgr11.callback_count;
    if (initial_count == 30 && remaining <= 20) {
        printf("Test 15 (Count consistency): PASS\\n");
        passed++;
    } else {
        printf("Test 15 (Count consistency): FAIL - initial=%d, remaining=%d\\n", initial_count, remaining);
    }

    /* Test 16: Get clients with callback - verify correct filtering */
    callback_manager_t mgr12;
    callback_manager_init(&mgr12, 300.0);
    /* File 1100: clients A, B, C */
    register_callback(&mgr12, "filter_A", 1100, &cb);
    register_callback(&mgr12, "filter_B", 1100, &cb);
    register_callback(&mgr12, "filter_C", 1100, &cb);
    /* File 1101: clients D, E */
    register_callback(&mgr12, "filter_D", 1101, &cb);
    register_callback(&mgr12, "filter_E", 1101, &cb);
    /* Break B's callback on 1100 */
    break_callbacks(&mgr12, 1100, "filter_A", broken_clients);
    /* Now only A should be valid on 1100 */
    int valid_1100 = get_clients_with_callback(&mgr12, 1100, client_ids);
    int valid_1101 = get_clients_with_callback(&mgr12, 1101, client_ids);
    if (valid_1100 == 1 && valid_1101 == 2) {
        printf("Test 16 (Valid callback filtering): PASS\\n");
        passed++;
    } else {
        printf("Test 16 (Valid callback filtering): FAIL - 1100=%d, 1101=%d\\n", valid_1100, valid_1101);
    }

    printf("Score: %d/16\\n", passed);

    /* Performance test */
    {
        callback_manager_t perf_mgr;
        callback_t perf_cb;
        struct timespec perf_ts_start, perf_ts_end;

        callback_manager_init(&perf_mgr, 300.0);
        for (int i = 0; i < 200; i++) {
            char client_name[MAX_CLIENT_ID];
            snprintf(client_name, MAX_CLIENT_ID, "perf_client_%d", i);
            register_callback(&perf_mgr, client_name, 2000 + (i % 50), &perf_cb);
        }

        clock_gettime(CLOCK_MONOTONIC, &perf_ts_start);
        for (int i = 0; i < 20000; i++) {
            get_callback_state(&perf_mgr, "perf_client_100", 2000 + (i % 50));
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
