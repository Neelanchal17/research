#!/usr/bin/env python3
"""
Evaluation script for Optimize NFS Attribute Cache Lookup.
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

#define MAX_FILES 256
#define MAX_PATH_LEN 256

/* File attributes structure */
typedef struct {
    uint64_t size;
    double mtime;      /* modification time */
    double atime;      /* access time */
    int mode;          /* permissions */
    int uid;
    int gid;
} file_attributes_t;

/* Cache entry structure */
typedef struct {
    char path[MAX_PATH_LEN];
    file_attributes_t attrs;
    double expires_at;
    bool in_use;
} cache_entry_t;

/* Server file entry (server-side storage) */
typedef struct {
    char path[MAX_PATH_LEN];
    file_attributes_t attrs;
    bool in_use;
} server_file_t;

/* NFS Attribute Manager structure */
typedef struct {
    double server_latency_ms;
    double cache_timeout_sec;
    int getattr_count;
    server_file_t server_files[MAX_FILES];    /* Server storage */
    cache_entry_t cache[MAX_FILES];           /* Client-side cache */
} nfs_attr_manager_t;

/* Helper function to get current time as double */
static inline double get_current_time(void) {
    struct timespec ts;
    clock_gettime(CLOCK_REALTIME, &ts);
    return ts.tv_sec + ts.tv_nsec / 1e9;
}

/* Helper function to apply network latency */
static inline void apply_latency(double ms) {
    usleep((useconds_t)(ms * 1000));
}

/* Provided API: Server GETATTR RPC - fetches attributes from server storage */
static int server_getattr(nfs_attr_manager_t *mgr, const char *path, file_attributes_t *attrs_out) {
    apply_latency(mgr->server_latency_ms);
    mgr->getattr_count++;

    /* Find the file on the server */
    for (int i = 0; i < MAX_FILES; i++) {
        if (mgr->server_files[i].in_use && strcmp(mgr->server_files[i].path, path) == 0) {
            if (attrs_out) {
                *attrs_out = mgr->server_files[i].attrs;
            }
            return 0;
        }
    }
    return -1;  /* Not found */
}

/* Provided API: Server SETATTR RPC - stores attributes on server storage */
static void server_setattr(nfs_attr_manager_t *mgr, const char *path, const file_attributes_t *attrs) {
    apply_latency(mgr->server_latency_ms);

    /* Find existing or empty slot */
    int empty_slot = -1;
    for (int i = 0; i < MAX_FILES; i++) {
        if (mgr->server_files[i].in_use && strcmp(mgr->server_files[i].path, path) == 0) {
            mgr->server_files[i].attrs = *attrs;
            return;
        }
        if (!mgr->server_files[i].in_use && empty_slot < 0) {
            empty_slot = i;
        }
    }

    /* Create new entry */
    if (empty_slot >= 0) {
        strncpy(mgr->server_files[empty_slot].path, path, MAX_PATH_LEN - 1);
        mgr->server_files[empty_slot].path[MAX_PATH_LEN - 1] = '\\0';
        mgr->server_files[empty_slot].attrs = *attrs;
        mgr->server_files[empty_slot].in_use = true;
    }
}

"""

TEST_HARNESS = """

int main() {
    int passed = 0;
    nfs_attr_manager_t mgr;
    file_attributes_t attrs;

    /* Test 1: Basic functionality */
    nfs_manager_init(&mgr, 1.0, 1.0);
    nfs_create_file(&mgr, "/test.txt", 100, 0644, 1000, 1000);
    if (nfs_get_attributes(&mgr, "/test.txt", &attrs) == 0 && attrs.size == 100) {
        printf("Test 1 (Basic functionality): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (Basic functionality): FAIL\\n");
    }

    /* Test 2: Cache reduces calls */
    nfs_attr_manager_t mgr2;
    nfs_manager_init(&mgr2, 1.0, 5.0);
    nfs_create_file(&mgr2, "/cached.txt", 200, 0644, 1000, 1000);
    int initial_calls = nfs_get_getattr_count(&mgr2);

    /* Access 10 times rapidly */
    for (int i = 0; i < 10; i++) {
        nfs_get_attributes(&mgr2, "/cached.txt", &attrs);
    }

    int final_calls = nfs_get_getattr_count(&mgr2);
    int new_calls = final_calls - initial_calls;

    /* Should have at most 2 calls (initial + maybe one more) */
    if (new_calls <= 2) {
        printf("Test 2 (Cache reduces calls): PASS - %d calls for 10 accesses\\n", new_calls);
        passed++;
    } else {
        printf("Test 2 (Cache reduces calls): FAIL - %d calls for 10 accesses (expected <= 2)\\n", new_calls);
    }

    /* Test 3: Cache expiration */
    nfs_attr_manager_t mgr3;
    nfs_manager_init(&mgr3, 1.0, 0.1);  /* 100ms timeout */
    nfs_create_file(&mgr3, "/expire.txt", 300, 0644, 1000, 1000);
    nfs_get_attributes(&mgr3, "/expire.txt", &attrs);
    int calls_before = nfs_get_getattr_count(&mgr3);
    usleep(150000);  /* Wait 150ms for cache to expire */
    nfs_get_attributes(&mgr3, "/expire.txt", &attrs);
    int calls_after = nfs_get_getattr_count(&mgr3);

    if (calls_after > calls_before) {
        printf("Test 3 (Cache expiration): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (Cache expiration): FAIL\\n");
    }

    /* Test 4: Invalidation */
    nfs_attr_manager_t mgr4;
    nfs_manager_init(&mgr4, 1.0, 10.0);
    nfs_create_file(&mgr4, "/inval.txt", 400, 0644, 1000, 1000);
    nfs_get_attributes(&mgr4, "/inval.txt", &attrs);
    calls_before = nfs_get_getattr_count(&mgr4);
    nfs_invalidate(&mgr4, "/inval.txt");
    nfs_get_attributes(&mgr4, "/inval.txt", &attrs);
    calls_after = nfs_get_getattr_count(&mgr4);

    if (calls_after > calls_before) {
        printf("Test 4 (Invalidation): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (Invalidation): FAIL\\n");
    }

    /* Test 5: Performance improvement (80% reduction) */
    nfs_attr_manager_t mgr5;
    nfs_manager_init(&mgr5, 5.0, 5.0);
    nfs_create_file(&mgr5, "/perf.txt", 500, 0644, 1000, 1000);

    /* Reset counter by noting initial value */
    int perf_initial = nfs_get_getattr_count(&mgr5);

    for (int i = 0; i < 20; i++) {
        nfs_get_attributes(&mgr5, "/perf.txt", &attrs);
    }

    int optimized_calls = nfs_get_getattr_count(&mgr5) - perf_initial;

    /* Without cache, would need 20 calls. With cache, should have much fewer */
    int expected_no_cache_calls = 20;
    double reduction = (double)(expected_no_cache_calls - optimized_calls) / expected_no_cache_calls;

    if (reduction >= 0.80) {
        printf("Test 5 (Performance): PASS - %.1f%% reduction in calls\\n", reduction * 100);
        passed++;
    } else {
        printf("Test 5 (Performance): FAIL - Only %.1f%% reduction (need 80%%)\\n", reduction * 100);
    }

    printf("Score: %d/5\\n", passed);

    /* Performance test */
    {
        nfs_attr_manager_t perf_mgr;
        file_attributes_t perf_attrs;
        struct timespec perf_ts_start, perf_ts_end;

        nfs_manager_init(&perf_mgr, 0.0, 100.0);  /* No latency for perf test, long timeout */
        nfs_create_file(&perf_mgr, "/perf_test.txt", 1024, 0644, 1000, 1000);

        clock_gettime(CLOCK_MONOTONIC, &perf_ts_start);
        for (int i = 0; i < 50000; i++) {
            nfs_get_attributes(&perf_mgr, "/perf_test.txt", &perf_attrs);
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
