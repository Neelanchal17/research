#!/usr/bin/env python3
"""
Evaluation script for Quota Management Per-Client Implementation.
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

#define MAX_CLIENTS 64
#define MAX_CLIENT_ID 64
#define MAX_MESSAGE 256
#define DEFAULT_GRACE_PERIOD 604800.0  /* 7 days in seconds */

/* Quota types */
typedef enum {
    QUOTA_TYPE_SPACE = 0,
    QUOTA_TYPE_INODES = 1,
    QUOTA_TYPE_INODE = 1  /* Alias for QUOTA_TYPE_INODES */
} quota_type_t;

/* Quota limit for a specific type */
typedef struct {
    int64_t soft_limit;
    int64_t hard_limit;
    double grace_period;  /* seconds */
    bool is_set;
} quota_limit_t;

/* Usage tracking for a client */
typedef struct {
    char client_id[MAX_CLIENT_ID];
    int64_t space_used;
    int inodes_used;
    double soft_limit_exceeded_at;  /* 0.0 if not exceeded */
    bool in_use;
} quota_usage_t;

/* Client quota entry (stores both space and inode quotas) */
typedef struct {
    char client_id[MAX_CLIENT_ID];
    quota_limit_t space_quota;
    quota_limit_t inode_quota;
    bool in_use;
} client_quota_t;

/* Quota manager */
typedef struct {
    client_quota_t quotas[MAX_CLIENTS];
    quota_usage_t usage[MAX_CLIENTS];
    int client_count;
} quota_manager_t;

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
    quota_manager_t mgr;
    quota_limit_t limit;
    quota_usage_t usage;
    char message[MAX_MESSAGE];
    char over_quota_clients[MAX_CLIENTS][MAX_CLIENT_ID];
    int over_space, over_inodes;
    int64_t space_remaining, inodes_remaining;

    /* Test 1: Set and get quota */
    quota_manager_init(&mgr);
    if (set_quota(&mgr, "client1", QUOTA_TYPE_SPACE, 1000, 2000, DEFAULT_GRACE_PERIOD) == 0 &&
        get_quota(&mgr, "client1", QUOTA_TYPE_SPACE, &limit) == 0 &&
        limit.soft_limit == 1000 && limit.hard_limit == 2000) {
        printf("Test 1 (Set and get quota): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (Set and get quota): FAIL\\n");
    }

    /* Test 2: Allocate space and check usage */
    if (allocate(&mgr, "client1", 500, 0) == 0 &&
        get_usage(&mgr, "client1", &usage) == 0 &&
        usage.space_used == 500) {
        printf("Test 2 (Allocate and check usage): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (Allocate and check usage): FAIL\\n");
    }

    /* Test 3: Check quota under soft limit */
    if (check_quota(&mgr, "client1", 400, 0, message) == 1) {
        printf("Test 3 (Check quota under soft limit): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (Check quota under soft limit): FAIL\\n");
    }

    /* Test 4: Check quota exceeds soft limit (should allow with warning) */
    int allowed = check_quota(&mgr, "client1", 600, 0, message);
    if (allowed == 1 && strstr(message, "soft") != NULL) {
        printf("Test 4 (Check quota exceeds soft limit): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (Check quota exceeds soft limit): FAIL (allowed=%d, message=%s)\\n", allowed, message);
    }

    /* Test 5: Check quota exceeds hard limit (should deny) */
    if (check_quota(&mgr, "client1", 2000, 0, message) == 0) {
        printf("Test 5 (Check quota exceeds hard limit): PASS\\n");
        passed++;
    } else {
        printf("Test 5 (Check quota exceeds hard limit): FAIL\\n");
    }

    /* Test 6: Release space and check usage */
    if (release(&mgr, "client1", 200, 0) == 0 &&
        get_usage(&mgr, "client1", &usage) == 0 &&
        usage.space_used == 300) {
        printf("Test 6 (Release and check usage): PASS\\n");
        passed++;
    } else {
        printf("Test 6 (Release and check usage): FAIL\\n");
    }

    /* Test 7: Inode quota and over quota check */
    set_quota(&mgr, "client1", QUOTA_TYPE_INODES, 10, 20, DEFAULT_GRACE_PERIOD);
    allocate(&mgr, "client1", 0, 15);
    is_over_quota(&mgr, "client1", &over_space, &over_inodes);
    if (over_inodes == 1) {
        printf("Test 7 (Inode over quota check): PASS\\n");
        passed++;
    } else {
        printf("Test 7 (Inode over quota check): FAIL\\n");
    }

    /* Test 8: Get remaining quota */
    get_remaining_quota(&mgr, "client1", &space_remaining, &inodes_remaining);
    if (space_remaining == 1700 && inodes_remaining == 5) {
        printf("Test 8 (Get remaining quota): PASS\\n");
        passed++;
    } else {
        printf("Test 8 (Get remaining quota): FAIL (space_remaining=%ld, inodes_remaining=%ld)\\n",
               (long)space_remaining, (long)inodes_remaining);
    }

    /* Test 9: Grace period expiration */
    quota_manager_t mgr2;
    quota_manager_init(&mgr2);
    set_quota(&mgr2, "client2", QUOTA_TYPE_SPACE, 100, 200, 0.1);  /* 0.1 second grace period */
    allocate(&mgr2, "client2", 150, 0);  /* Exceed soft limit */
    usleep(200000);  /* Sleep 0.2 seconds */
    if (is_grace_period_expired(&mgr2, "client2") == 1) {
        printf("Test 9 (Grace period expired): PASS\\n");
        passed++;
    } else {
        printf("Test 9 (Grace period expired): FAIL\\n");
    }

    /* Test 10: Get all clients over quota */
    int count = get_all_clients_over_quota(&mgr, over_quota_clients);
    int found_client1 = 0;
    for (int i = 0; i < count; i++) {
        if (strcmp(over_quota_clients[i], "client1") == 0) {
            found_client1 = 1;
            break;
        }
    }
    if (found_client1) {
        printf("Test 10 (Get all clients over quota): PASS\\n");
        passed++;
    } else {
        printf("Test 10 (Get all clients over quota): FAIL\\n");
    }

    /* Test 11: Stress test - 50 clients with quotas */
    quota_manager_t mgr_stress;
    quota_manager_init(&mgr_stress);
    int stress_ok = 1;
    for (int i = 0; i < 50 && stress_ok; i++) {
        char cname[MAX_CLIENT_ID];
        snprintf(cname, MAX_CLIENT_ID, "stress_cli_%d", i);
        if (set_quota(&mgr_stress, cname, QUOTA_TYPE_SPACE, 1000, 2000, 300.0) != 0) {
            stress_ok = 0;
        }
        if (allocate(&mgr_stress, cname, 500, 0) != 0) {
            stress_ok = 0;
        }
    }
    /* Verify first client */
    quota_usage_t stress_usage;
    if (get_usage(&mgr_stress, "stress_cli_0", &stress_usage) == 0 && stress_usage.space_used == 500) {
        stress_ok = stress_ok && 1;
    } else {
        stress_ok = 0;
    }
    if (stress_ok) {
        printf("Test 11 (50 clients stress): PASS\\n");
        passed++;
    } else {
        printf("Test 11 (50 clients stress): FAIL\\n");
    }

    /* Test 12: Multiple allocation/release cycles */
    quota_manager_t mgr_cycle;
    quota_manager_init(&mgr_cycle);
    set_quota(&mgr_cycle, "cycle_client", QUOTA_TYPE_SPACE, 500, 1000, 300.0);

    int cycle_ok = 1;
    for (int i = 0; i < 20; i++) {
        if (allocate(&mgr_cycle, "cycle_client", 50, 0) != 0) {
            cycle_ok = 0;
            break;
        }
    }
    /* Should have 1000 bytes used */
    quota_usage_t cycle_usage;
    get_usage(&mgr_cycle, "cycle_client", &cycle_usage);
    if (cycle_usage.space_used != 1000) cycle_ok = 0;

    /* Release half */
    for (int i = 0; i < 10; i++) {
        release(&mgr_cycle, "cycle_client", 50, 0);
    }
    get_usage(&mgr_cycle, "cycle_client", &cycle_usage);
    if (cycle_usage.space_used != 500) cycle_ok = 0;

    if (cycle_ok) {
        printf("Test 12 (Allocation cycles): PASS\\n");
        passed++;
    } else {
        printf("Test 12 (Allocation cycles): FAIL\\n");
    }

    /* Test 13: Both quotas exceeded */
    quota_manager_t mgr_both;
    quota_manager_init(&mgr_both);
    set_quota(&mgr_both, "both_client", QUOTA_TYPE_SPACE, 100, 200, 300.0);
    set_quota(&mgr_both, "both_client", QUOTA_TYPE_INODE, 5, 10, 300.0);
    allocate(&mgr_both, "both_client", 150, 6);  /* Exceed both soft limits */

    int over_s, over_i;
    is_over_quota(&mgr_both, "both_client", &over_s, &over_i);
    if (over_s == 1 && over_i == 1) {
        printf("Test 13 (Both quotas exceeded): PASS\\n");
        passed++;
    } else {
        printf("Test 13 (Both quotas exceeded): FAIL\\n");
    }

    /* Test 14: Multiple clients over quota check */
    quota_manager_t mgr_multi_over;
    quota_manager_init(&mgr_multi_over);
    for (int i = 0; i < 10; i++) {
        char cname[MAX_CLIENT_ID];
        snprintf(cname, MAX_CLIENT_ID, "over_%d", i);
        set_quota(&mgr_multi_over, cname, QUOTA_TYPE_SPACE, 100, 200, 300.0);
        /* Half the clients go over soft limit */
        if (i % 2 == 0) {
            allocate(&mgr_multi_over, cname, 150, 0);  /* Over soft */
        } else {
            allocate(&mgr_multi_over, cname, 50, 0);   /* Under soft */
        }
    }
    char multi_over_clients[MAX_CLIENTS][MAX_CLIENT_ID];
    int over_count = get_all_clients_over_quota(&mgr_multi_over, multi_over_clients);
    if (over_count == 5) {
        printf("Test 14 (Multiple over quota): PASS\\n");
        passed++;
    } else {
        printf("Test 14 (Multiple over quota): FAIL - count=%d\\n", over_count);
    }

    /* Test 15: Exact hard limit boundary */
    quota_manager_t mgr_boundary;
    quota_manager_init(&mgr_boundary);
    set_quota(&mgr_boundary, "boundary_cli", QUOTA_TYPE_SPACE, 80, 100, 300.0);
    allocate(&mgr_boundary, "boundary_cli", 100, 0);  /* Exactly at hard limit */

    char boundary_msg[MAX_MESSAGE];
    int boundary_allowed = check_quota(&mgr_boundary, "boundary_cli", 1, 0, boundary_msg);  /* Try 1 more */
    /* Should be blocked */
    if (boundary_allowed == 0) {
        printf("Test 15 (Hard limit boundary): PASS\\n");
        passed++;
    } else {
        printf("Test 15 (Hard limit boundary): FAIL\\n");
    }

    printf("Score: %d/15\\n", passed);

    /* Performance test - use static allocation to avoid stack overflow */
    {
        static quota_manager_t perf_mgr;
        quota_usage_t perf_usage;
        char perf_msg[MAX_MESSAGE];
        struct timespec perf_ts_start, perf_ts_end;

        quota_manager_init(&perf_mgr);
        /* Setup some clients */
        for (int i = 0; i < 50; i++) {
            char cname[MAX_CLIENT_ID];
            snprintf(cname, MAX_CLIENT_ID, "perf_cli_%d", i);
            set_quota(&perf_mgr, cname, QUOTA_TYPE_SPACE, 10000, 20000, 300.0);
            allocate(&perf_mgr, cname, 500, 0);
        }

        clock_gettime(CLOCK_MONOTONIC, &perf_ts_start);
        for (int i = 0; i < 20000; i++) {
            check_quota(&perf_mgr, "perf_cli_25", 100, 0, perf_msg);
            get_usage(&perf_mgr, "perf_cli_25", &perf_usage);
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
