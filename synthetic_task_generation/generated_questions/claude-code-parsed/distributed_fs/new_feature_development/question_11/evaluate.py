#!/usr/bin/env python3
"""
Evaluation script for NFSv4-Style Delegation Support Implementation.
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

#define MAX_DELEGATIONS 256
#define MAX_CLIENT_ID 64
#define MAX_DELEGATION_ID 64

/* Delegation types */
#define DELEG_TYPE_NONE  0
#define DELEG_TYPE_READ  1
#define DELEG_TYPE_WRITE 2

/* Access modes */
#define ACCESS_READ       0
#define ACCESS_WRITE      1
#define ACCESS_READ_WRITE 2

/* Recall reasons */
#define RECALL_CONFLICTING_ACCESS 0
#define RECALL_SERVER_RESTART     1
#define RECALL_ADMIN_REVOKE       2
#define RECALL_CONFLICT           0  /* Alias for RECALL_CONFLICTING_ACCESS */

typedef struct {
    char delegation_id[MAX_DELEGATION_ID];
    char client_id[MAX_CLIENT_ID];
    uint32_t inode_num;
    int delegation_type;  /* DELEG_TYPE_NONE, DELEG_TYPE_READ, or DELEG_TYPE_WRITE */
    double granted_at;
    bool recalled;
    int recall_reason;
    bool in_use;
} delegation_t;

/* Pre-restart delegation record for grace period recovery */
typedef struct {
    char client_id[MAX_CLIENT_ID];
    uint32_t inode_num;
    int delegation_type;
    bool in_use;
} pre_restart_record_t;

typedef struct {
    double recall_timeout;
    double grace_period_duration;
    double grace_period_start;
    bool grace_period_active;
    int delegation_count;
    int next_delegation_id;
    delegation_t delegations[MAX_DELEGATIONS];
    pre_restart_record_t pre_restart_records[MAX_DELEGATIONS];
    int pre_restart_count;
} delegation_manager_t;

/* Helper function to get current time as double */
static inline double get_current_time(void) {
    struct timespec ts;
    clock_gettime(CLOCK_REALTIME, &ts);
    return ts.tv_sec + ts.tv_nsec / 1e9;
}

/* Helper function to generate delegation ID */
static inline void generate_delegation_id(delegation_manager_t *mgr, char *id_out) {
    snprintf(id_out, MAX_DELEGATION_ID, "deleg_%d", mgr->next_delegation_id++);
}

"""

TEST_HARNESS = """

int main() {
    int passed = 0;
    delegation_manager_t mgr;
    delegation_t deleg;
    delegation_t delegations[MAX_DELEGATIONS];
    char recall_id[MAX_DELEGATION_ID];
    char saved_deleg_id[MAX_DELEGATION_ID];

    /* Test 1: Request read delegation */
    delegation_manager_init(&mgr, 30.0, 90.0);
    if (request_delegation(&mgr, "client1", 100, ACCESS_READ, &deleg) == 0 &&
        deleg.delegation_type == DELEG_TYPE_READ) {
        printf("Test 1 (Request read delegation): PASS\\n");
        passed++;
        strncpy(saved_deleg_id, deleg.delegation_id, MAX_DELEGATION_ID);
    } else {
        printf("Test 1 (Request read delegation): FAIL\\n");
        saved_deleg_id[0] = '\\0';
    }

    /* Test 2: Request write delegation on different file */
    if (request_delegation(&mgr, "client2", 200, ACCESS_WRITE, &deleg) == 0 &&
        deleg.delegation_type == DELEG_TYPE_WRITE) {
        printf("Test 2 (Request write delegation): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (Request write delegation): FAIL\\n");
    }

    /* Test 3: Multiple read delegations on same file */
    if (request_delegation(&mgr, "client3", 100, ACCESS_READ, &deleg) == 0 &&
        deleg.delegation_type == DELEG_TYPE_READ) {
        printf("Test 3 (Multiple read delegations): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (Multiple read delegations): FAIL\\n");
    }

    /* Test 4: Check access for write on file with read delegations */
    int access_result = check_access(&mgr, "client4", 100, ACCESS_WRITE, recall_id);
    if (access_result == -1 || strlen(recall_id) > 0) {
        printf("Test 4 (Check access conflict): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (Check access conflict): FAIL\\n");
    }

    /* Test 5: Recall delegation */
    if (saved_deleg_id[0] != '\\0' &&
        recall_delegation(&mgr, saved_deleg_id, RECALL_CONFLICTING_ACCESS) == 0) {
        delegation_t recalled_deleg;
        if (get_delegation(&mgr, saved_deleg_id, &recalled_deleg) == 0 &&
            recalled_deleg.recalled) {
            printf("Test 5 (Recall delegation): PASS\\n");
            passed++;
        } else {
            printf("Test 5 (Recall delegation): FAIL\\n");
        }
    } else {
        printf("Test 5 (Recall delegation): FAIL\\n");
    }

    /* Test 6: Return delegation */
    if (saved_deleg_id[0] != '\\0' &&
        return_delegation(&mgr, saved_deleg_id) == 0) {
        printf("Test 6 (Return delegation): PASS\\n");
        passed++;
    } else {
        printf("Test 6 (Return delegation): FAIL\\n");
    }

    /* Test 7: Get client delegations */
    int count = get_client_delegations(&mgr, "client2", delegations, MAX_DELEGATIONS);
    if (count == 1 && delegations[0].inode_num == 200) {
        printf("Test 7 (Get client delegations): PASS\\n");
        passed++;
    } else {
        printf("Test 7 (Get client delegations): FAIL\\n");
    }

    /* Test 8: Write delegation conflicts with read request */
    delegation_manager_t mgr2;
    delegation_manager_init(&mgr2, 30.0, 90.0);
    request_delegation(&mgr2, "clientA", 300, ACCESS_WRITE, &deleg);
    if (request_delegation(&mgr2, "clientB", 300, ACCESS_READ, &deleg) == -1 ||
        deleg.delegation_type == DELEG_TYPE_NONE) {
        printf("Test 8 (Write blocks read delegation): PASS\\n");
        passed++;
    } else {
        printf("Test 8 (Write blocks read delegation): FAIL\\n");
    }

    /* Test 9: Grace period and reclaim */
    delegation_manager_t mgr3;
    delegation_manager_init(&mgr3, 30.0, 0.5);  /* Short grace period */
    request_delegation(&mgr3, "clientX", 400, ACCESS_READ, &deleg);
    start_grace_period(&mgr3);
    if (is_grace_period_active(&mgr3)) {
        delegation_t reclaimed;
        if (reclaim_delegation(&mgr3, "clientX", 400, DELEG_TYPE_READ, &reclaimed) == 0) {
            printf("Test 9 (Grace period reclaim): PASS\\n");
            passed++;
        } else {
            printf("Test 9 (Grace period reclaim): FAIL\\n");
        }
    } else {
        printf("Test 9 (Grace period reclaim): FAIL - grace period not active\\n");
    }

    /* Test 10: Get file delegations */
    delegation_manager_t mgr4;
    delegation_manager_init(&mgr4, 30.0, 90.0);
    request_delegation(&mgr4, "c1", 500, ACCESS_READ, &deleg);
    request_delegation(&mgr4, "c2", 500, ACCESS_READ, &deleg);
    request_delegation(&mgr4, "c3", 500, ACCESS_READ, &deleg);
    count = get_file_delegations(&mgr4, 500, delegations, MAX_DELEGATIONS);
    if (count == 3) {
        printf("Test 10 (Get file delegations): PASS\\n");
        passed++;
    } else {
        printf("Test 10 (Get file delegations): FAIL\\n");
    }

    /* Test 11: Stress test - 50 clients with read delegations */
    delegation_manager_t mgr_stress;
    delegation_manager_init(&mgr_stress, 300.0, 600.0);
    int stress_ok = 1;
    for (int i = 0; i < 50; i++) {
        char cname[MAX_CLIENT_ID];
        snprintf(cname, MAX_CLIENT_ID, "stress_cli_%d", i);
        delegation_t stress_deleg;
        if (request_delegation(&mgr_stress, cname, 600, ACCESS_READ, &stress_deleg) != 0) {
            stress_ok = 0;
            break;
        }
    }
    /* Verify write delegation is blocked */
    delegation_t write_blocked;
    int write_result = request_delegation(&mgr_stress, "write_cli", 600, ACCESS_WRITE, &write_blocked);
    if (stress_ok && write_result != 0) {
        printf("Test 11 (50 read delegations stress): PASS\\n");
        passed++;
    } else {
        printf("Test 11 (50 read delegations stress): FAIL\\n");
    }

    /* Test 12: Multiple files with mixed delegations */
    delegation_manager_t mgr_multi;
    delegation_manager_init(&mgr_multi, 300.0, 600.0);
    /* Files 700-709: read delegations */
    for (int f = 700; f < 710; f++) {
        char cname[MAX_CLIENT_ID];
        snprintf(cname, MAX_CLIENT_ID, "read_cli_%d", f);
        delegation_t rd;
        request_delegation(&mgr_multi, cname, f, ACCESS_READ, &rd);
    }
    /* Files 710-714: write delegations */
    for (int f = 710; f < 715; f++) {
        char cname[MAX_CLIENT_ID];
        snprintf(cname, MAX_CLIENT_ID, "write_cli_%d", f);
        delegation_t wd;
        request_delegation(&mgr_multi, cname, f, ACCESS_WRITE, &wd);
    }
    /* Verify counts */
    int read_file_count = get_file_delegations(&mgr_multi, 705, delegations, MAX_DELEGATIONS);
    int write_file_count = get_file_delegations(&mgr_multi, 712, delegations, MAX_DELEGATIONS);
    if (read_file_count == 1 && write_file_count == 1) {
        printf("Test 12 (Multi-file mixed delegations): PASS\\n");
        passed++;
    } else {
        printf("Test 12 (Multi-file mixed delegations): FAIL\\n");
    }

    /* Test 13: Client delegation tracking */
    delegation_manager_t mgr_track;
    delegation_manager_init(&mgr_track, 300.0, 600.0);
    /* One client gets delegations on 5 files */
    for (int f = 800; f < 805; f++) {
        delegation_t td;
        request_delegation(&mgr_track, "multi_file_client", f, ACCESS_READ, &td);
    }
    int client_deleg_count = get_client_delegations(&mgr_track, "multi_file_client", delegations, MAX_DELEGATIONS);
    if (client_deleg_count == 5) {
        printf("Test 13 (Client delegation tracking): PASS\\n");
        passed++;
    } else {
        printf("Test 13 (Client delegation tracking): FAIL - count=%d\\n", client_deleg_count);
    }

    /* Test 14: Recall and return delegation */
    delegation_manager_t mgr_recall;
    delegation_manager_init(&mgr_recall, 30.0, 90.0);
    delegation_t recall_deleg;
    request_delegation(&mgr_recall, "recall_client", 900, ACCESS_WRITE, &recall_deleg);

    /* Recall the delegation */
    recall_delegation(&mgr_recall, recall_deleg.delegation_id, RECALL_CONFLICT);

    /* Check recalled flag */
    delegation_t check_deleg;
    get_delegation(&mgr_recall, recall_deleg.delegation_id, &check_deleg);

    if (check_deleg.recalled) {
        /* Return the delegation */
        return_delegation(&mgr_recall, recall_deleg.delegation_id);
        /* Verify recall is complete */
        if (is_recall_complete(&mgr_recall, recall_deleg.delegation_id) == 1) {
            printf("Test 14 (Recall and return): PASS\\n");
            passed++;
        } else {
            printf("Test 14 (Recall and return): FAIL - recall not complete\\n");
        }
    } else {
        printf("Test 14 (Recall and return): FAIL - not recalled\\n");
    }

    /* Test 15: Check access with conflict detection */
    delegation_manager_t mgr_access;
    delegation_manager_init(&mgr_access, 300.0, 600.0);
    delegation_t access_deleg;
    request_delegation(&mgr_access, "owner", 1000, ACCESS_WRITE, &access_deleg);

    char recall_id2[MAX_DELEGATION_ID];
    /* Another client trying to read should detect conflict */
    int access_result2 = check_access(&mgr_access, "other_client", 1000, ACCESS_READ, recall_id2);

    if (access_result2 == -1 && strlen(recall_id2) > 0 &&
        strcmp(recall_id2, access_deleg.delegation_id) == 0) {
        printf("Test 15 (Access conflict detection): PASS\\n");
        passed++;
    } else {
        printf("Test 15 (Access conflict detection): FAIL\\n");
    }

    printf("Score: %d/15\\n", passed);

    /* Performance test - use static allocation to avoid stack overflow */
    {
        static delegation_manager_t perf_mgr;
        static delegation_t perf_deleg;
        static delegation_t perf_delegs[MAX_DELEGATIONS];
        struct timespec perf_ts_start, perf_ts_end;

        delegation_manager_init(&perf_mgr, 300.0, 600.0);
        /* Pre-populate with delegations */
        for (int i = 0; i < 50; i++) {
            char cname[MAX_CLIENT_ID];
            snprintf(cname, MAX_CLIENT_ID, "perf_cli_%d", i);
            request_delegation(&perf_mgr, cname, 9000 + i, ACCESS_READ, &perf_deleg);
        }

        clock_gettime(CLOCK_MONOTONIC, &perf_ts_start);
        for (int i = 0; i < 20000; i++) {
            get_file_delegations(&perf_mgr, 9000 + (i % 50), perf_delegs, MAX_DELEGATIONS);
            get_client_delegations(&perf_mgr, "perf_cli_25", perf_delegs, MAX_DELEGATIONS);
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
