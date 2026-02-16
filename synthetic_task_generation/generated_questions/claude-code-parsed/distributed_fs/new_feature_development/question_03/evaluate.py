#!/usr/bin/env python3
"""
Evaluation script for Lease-Based Locking Implementation.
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

#define MAX_LEASES 256
#define MAX_QUEUED 64
#define MAX_CLIENT_ID 64
#define MAX_LEASE_ID 64

/* Lock modes */
#define LOCK_MODE_SHARED    0
#define LOCK_MODE_EXCLUSIVE 1

/* Lease states */
#define LEASE_STATE_ACTIVE       0
#define LEASE_STATE_EXPIRED      1
#define LEASE_STATE_GRACE_PERIOD 2
#define LEASE_STATE_RELEASED     3

typedef struct {
    char lease_id[MAX_LEASE_ID];
    char client_id[MAX_CLIENT_ID];
    uint32_t inode_num;
    int mode;  /* LOCK_MODE_SHARED or LOCK_MODE_EXCLUSIVE */
    double acquired_at;
    double expires_at;
    int state;  /* LEASE_STATE_* */
    bool in_use;
} lease_t;

typedef struct {
    char client_id[MAX_CLIENT_ID];
    int mode;
    bool in_use;
} queued_request_t;

typedef struct {
    uint32_t inode_num;
    queued_request_t requests[MAX_QUEUED];
    int request_count;
    bool in_use;
} file_queue_t;

typedef struct {
    double default_ttl;
    double grace_period;
    int lease_count;
    lease_t leases[MAX_LEASES];
    file_queue_t queues[MAX_LEASES];  /* Per-file queues */
    int next_lease_id;
} lease_manager_t;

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
    lease_manager_t mgr;
    lease_t lease1, lease2, lease3, lease4;
    lease_t leases[MAX_LEASES];
    char expired_ids[MAX_LEASES][MAX_LEASE_ID];

    /* Test 1: Initialize and acquire exclusive lease */
    lease_manager_init(&mgr, 10.0, 2.0);
    if (acquire_lease(&mgr, "client1", 100, LOCK_MODE_EXCLUSIVE, -1, false, &lease1) == 0 &&
        lease1.mode == LOCK_MODE_EXCLUSIVE &&
        lease1.state == LEASE_STATE_ACTIVE) {
        printf("Test 1 (Acquire exclusive): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (Acquire exclusive): FAIL\\n");
    }

    /* Test 2: Exclusive blocks exclusive */
    if (acquire_lease(&mgr, "client2", 100, LOCK_MODE_EXCLUSIVE, -1, false, &lease2) < 0) {
        printf("Test 2 (Exclusive blocks exclusive): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (Exclusive blocks exclusive): FAIL\\n");
    }

    /* Test 3: Exclusive blocks shared */
    if (acquire_lease(&mgr, "client3", 100, LOCK_MODE_SHARED, -1, false, &lease3) < 0) {
        printf("Test 3 (Exclusive blocks shared): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (Exclusive blocks shared): FAIL\\n");
    }

    /* Test 4: Release and acquire */
    release_lease(&mgr, lease1.lease_id);
    if (acquire_lease(&mgr, "client2", 100, LOCK_MODE_EXCLUSIVE, -1, false, &lease4) == 0 &&
        strcmp(lease4.client_id, "client2") == 0) {
        printf("Test 4 (Release and acquire): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (Release and acquire): FAIL\\n");
    }
    release_lease(&mgr, lease4.lease_id);

    /* Test 5: Multiple shared locks */
    lease_manager_t mgr2;
    lease_manager_init(&mgr2, 30.0, 5.0);
    lease_t s1, s2, s3;
    int ok1 = acquire_lease(&mgr2, "clientA", 200, LOCK_MODE_SHARED, -1, false, &s1);
    int ok2 = acquire_lease(&mgr2, "clientB", 200, LOCK_MODE_SHARED, -1, false, &s2);
    int ok3 = acquire_lease(&mgr2, "clientC", 200, LOCK_MODE_SHARED, -1, false, &s3);
    if (ok1 == 0 && ok2 == 0 && ok3 == 0) {
        printf("Test 5 (Multiple shared locks): PASS\\n");
        passed++;
    } else {
        printf("Test 5 (Multiple shared locks): FAIL\\n");
    }

    /* Test 6: Shared blocks exclusive */
    lease_t e1;
    if (acquire_lease(&mgr2, "clientD", 200, LOCK_MODE_EXCLUSIVE, -1, false, &e1) < 0) {
        printf("Test 6 (Shared blocks exclusive): PASS\\n");
        passed++;
    } else {
        printf("Test 6 (Shared blocks exclusive): FAIL\\n");
    }

    /* Test 7: Renew lease */
    double old_expires = s1.expires_at;
    usleep(100000);  /* Sleep 0.1 seconds */
    if (renew_lease(&mgr2, s1.lease_id, -1) == 0) {
        lease_t renewed;
        if (get_lease(&mgr2, s1.lease_id, &renewed) == 0 && renewed.expires_at > old_expires) {
            printf("Test 7 (Renew lease): PASS\\n");
            passed++;
        } else {
            printf("Test 7 (Renew lease): FAIL\\n");
        }
    } else {
        printf("Test 7 (Renew lease): FAIL\\n");
    }

    /* Test 8: Lease expiration */
    lease_manager_t mgr3;
    lease_manager_init(&mgr3, 0.1, 0.05);
    lease_t exp_lease;
    acquire_lease(&mgr3, "clientX", 300, LOCK_MODE_EXCLUSIVE, -1, false, &exp_lease);
    usleep(200000);  /* Sleep 0.2 seconds */
    int expired_count = process_expirations(&mgr3, expired_ids);
    lease_t check_lease;
    if (expired_count >= 1 || get_lease(&mgr3, exp_lease.lease_id, &check_lease) < 0) {
        printf("Test 8 (Lease expiration): PASS\\n");
        passed++;
    } else {
        printf("Test 8 (Lease expiration): FAIL\\n");
    }

    /* Test 9: Get client leases */
    lease_manager_t mgr4;
    lease_manager_init(&mgr4, 30.0, 5.0);
    lease_t cl1, cl2, cl3;
    acquire_lease(&mgr4, "multi", 400, LOCK_MODE_SHARED, -1, false, &cl1);
    acquire_lease(&mgr4, "multi", 401, LOCK_MODE_SHARED, -1, false, &cl2);
    acquire_lease(&mgr4, "multi", 402, LOCK_MODE_EXCLUSIVE, -1, false, &cl3);
    int client_lease_count = get_client_leases(&mgr4, "multi", leases);
    if (client_lease_count == 3) {
        printf("Test 9 (Get client leases): PASS\\n");
        passed++;
    } else {
        printf("Test 9 (Get client leases): FAIL\\n");
    }

    /* Test 10: Lock compatibility check */
    lease_manager_t mgr5;
    lease_manager_init(&mgr5, 30.0, 5.0);
    lease_t holder;
    acquire_lease(&mgr5, "holder", 500, LOCK_MODE_EXCLUSIVE, -1, false, &holder);
    if (is_lock_held(&mgr5, 500, LOCK_MODE_EXCLUSIVE) == 1 &&
        is_lock_held(&mgr5, 500, LOCK_MODE_SHARED) == 1) {
        printf("Test 10 (Lock compatibility): PASS\\n");
        passed++;
    } else {
        printf("Test 10 (Lock compatibility): FAIL\\n");
    }

    /* Test 11: Edge case - release non-existent lease returns error */
    lease_manager_t mgr6;
    lease_manager_init(&mgr6, 10.0, 2.0);
    if (release_lease(&mgr6, "non_existent_lease") < 0) {
        printf("Test 11 (Release nonexistent): PASS\\n");
        passed++;
    } else {
        printf("Test 11 (Release nonexistent): FAIL\\n");
    }

    /* Test 12: Edge case - renew non-existent lease returns error */
    if (renew_lease(&mgr6, "non_existent_lease", -1) < 0) {
        printf("Test 12 (Renew nonexistent): PASS\\n");
        passed++;
    } else {
        printf("Test 12 (Renew nonexistent): FAIL\\n");
    }

    /* Test 13: Edge case - get lease for non-existent lease returns error */
    lease_t dummy_lease;
    if (get_lease(&mgr6, "non_existent_lease", &dummy_lease) < 0) {
        printf("Test 13 (Get nonexistent): PASS\\n");
        passed++;
    } else {
        printf("Test 13 (Get nonexistent): FAIL\\n");
    }

    /* Test 14: Lease ID uniqueness */
    lease_t unique1, unique2;
    acquire_lease(&mgr, "unique_cli1", 614, LOCK_MODE_EXCLUSIVE, -1, false, &unique1);
    release_lease(&mgr, unique1.lease_id);
    acquire_lease(&mgr, "unique_cli2", 614, LOCK_MODE_EXCLUSIVE, -1, false, &unique2);
    if (strcmp(unique1.lease_id, unique2.lease_id) != 0) {
        printf("Test 14 (Lease ID uniqueness): PASS\\n");
        passed++;
    } else {
        printf("Test 14 (Lease ID uniqueness): FAIL\\n");
    }

    /* Test 15: Same client different files */
    lease_t same_cli1, same_cli2, same_cli3;
    int sc1 = acquire_lease(&mgr, "same_client", 715, LOCK_MODE_EXCLUSIVE, -1, false, &same_cli1);
    int sc2 = acquire_lease(&mgr, "same_client", 716, LOCK_MODE_SHARED, -1, false, &same_cli2);
    int sc3 = acquire_lease(&mgr, "same_client", 717, LOCK_MODE_EXCLUSIVE, -1, false, &same_cli3);
    if (sc1 == 0 && sc2 == 0 && sc3 == 0) {
        printf("Test 15 (Same client different files): PASS\\n");
        passed++;
    } else {
        printf("Test 15 (Same client different files): FAIL\\n");
    }

    /* Test 16: Release non-existent lease */
    int bad_release = release_lease(&mgr, "nonexistent_lease_id_12345");
    if (bad_release < 0) {
        printf("Test 16 (Release nonexistent): PASS\\n");
        passed++;
    } else {
        printf("Test 16 (Release nonexistent): FAIL\\n");
    }

    /* Test 17: Multiple shared then release all */
    lease_t msl1, msl2, msl3;
    acquire_lease(&mgr2, "msl_A", 817, LOCK_MODE_SHARED, -1, false, &msl1);
    acquire_lease(&mgr2, "msl_B", 817, LOCK_MODE_SHARED, -1, false, &msl2);
    acquire_lease(&mgr2, "msl_C", 817, LOCK_MODE_SHARED, -1, false, &msl3);
    release_lease(&mgr2, msl1.lease_id);
    release_lease(&mgr2, msl2.lease_id);
    release_lease(&mgr2, msl3.lease_id);
    /* Now exclusive should work */
    lease_t after_release_excl;
    int after_release = acquire_lease(&mgr2, "new_excl", 817, LOCK_MODE_EXCLUSIVE, -1, false, &after_release_excl);
    if (after_release == 0) {
        printf("Test 17 (Shared release then exclusive): PASS\\n");
        passed++;
    } else {
        printf("Test 17 (Shared release then exclusive): FAIL\\n");
    }

    /* Test 18: Get lease info */
    lease_t info_lease;
    acquire_lease(&mgr, "info_client", 918, LOCK_MODE_EXCLUSIVE, -1, false, &info_lease);
    lease_t retrieved;
    int get_result = get_lease(&mgr, info_lease.lease_id, &retrieved);
    if (get_result == 0 && strcmp(retrieved.client_id, "info_client") == 0 &&
        retrieved.inode_num == 918) {
        printf("Test 18 (Get lease info): PASS\\n");
        passed++;
    } else {
        printf("Test 18 (Get lease info): FAIL\\n");
    }

    printf("Score: %d/18\\n", passed);

    /* Performance test - use static allocation to avoid stack overflow */
    {
        static lease_manager_t perf_mgr;
        static lease_t perf_lease;
        struct timespec perf_ts_start, perf_ts_end;

        lease_manager_init(&perf_mgr, 300.0, 30.0);
        /* Pre-populate with some leases */
        for (int i = 0; i < 100; i++) {
            char client_name[MAX_CLIENT_ID];
            snprintf(client_name, MAX_CLIENT_ID, "perf_client_%d", i);
            acquire_lease(&perf_mgr, client_name, 5000 + (i % 50), LOCK_MODE_SHARED, -1, false, &perf_lease);
        }

        clock_gettime(CLOCK_MONOTONIC, &perf_ts_start);
        for (int i = 0; i < 20000; i++) {
            get_lease(&perf_mgr, "lease_50", &perf_lease);
            is_lock_held(&perf_mgr, 5000 + (i % 50), LOCK_MODE_SHARED);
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
