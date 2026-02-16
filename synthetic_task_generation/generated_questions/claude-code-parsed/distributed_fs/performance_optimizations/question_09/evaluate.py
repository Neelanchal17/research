#!/usr/bin/env python3
"""
Evaluation script for Implement Lazy Attribute Fetching.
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

#define MAX_FILES 256
#define MAX_PATH_LEN 256

/* Attribute groups */
#define ATTR_GROUP_SIZE       0
#define ATTR_GROUP_MODE       1
#define ATTR_GROUP_OWNERSHIP  2
#define ATTR_GROUP_TIMESTAMPS 3
#define NUM_ATTR_GROUPS       4

/* Full attributes structure (stored on server) */
typedef struct {
    int64_t size;
    int mode;
    int uid;
    int gid;
    double atime;
    double mtime;
    double ctime;
    int nlink;
    int blocks;
} full_attributes_t;

/* Server file entry */
typedef struct {
    char path[MAX_PATH_LEN];
    full_attributes_t attrs;
    bool in_use;
} server_file_t;

/* Cached attributes entry */
typedef struct {
    char path[MAX_PATH_LEN];
    full_attributes_t attrs;
    bool fetched_groups[NUM_ATTR_GROUPS];  /* Which groups have been fetched */
    double expires_at;
    bool in_use;
} cached_attrs_t;

/* Lazy attribute manager */
typedef struct {
    double server_latency_ms;
    double cache_timeout_sec;
    int attr_fetch_count;
    int file_count;
    server_file_t server_files[MAX_FILES];
    cached_attrs_t cache[MAX_FILES];
} lazy_attr_manager_t;

/* Helper function to get current time as double */
static inline double get_current_time(void) {
    struct timespec ts;
    clock_gettime(CLOCK_REALTIME, &ts);
    return ts.tv_sec + ts.tv_nsec / 1e9;
}

/* Apply server latency */
static inline void apply_latency(double ms) {
    usleep((useconds_t)(ms * 1000));
}

/* Provided API: Find a server file by path */
static int find_server_file(lazy_attr_manager_t *mgr, const char *path) {
    for (int i = 0; i < MAX_FILES; i++) {
        if (mgr->server_files[i].in_use &&
            strcmp(mgr->server_files[i].path, path) == 0) {
            return i;
        }
    }
    return -1;
}

/* Provided API: Fetch attributes from server for a specific group */
static full_attributes_t* fetch_attr_group(lazy_attr_manager_t *mgr, const char *path, int group) {
    int server_idx = find_server_file(mgr, path);
    if (server_idx < 0) {
        return NULL;
    }

    apply_latency(mgr->server_latency_ms);
    mgr->attr_fetch_count++;

    return &mgr->server_files[server_idx].attrs;
}

"""

TEST_HARNESS = """

int main() {
    int passed = 0;
    lazy_attr_manager_t mgr;
    int64_t size_out;
    int mode_out;
    double mtime_out;

    /* Test 1: Basic functionality */
    lazy_attr_manager_init(&mgr, 1.0, 60.0);
    if (create_file(&mgr, "/test.txt") == 0) {
        if (get_size(&mgr, "/test.txt", &size_out) == 0 && size_out == 0) {
            printf("Test 1 (Basic functionality): PASS\\n");
            passed++;
        } else {
            printf("Test 1 (Basic functionality): FAIL - Could not get size\\n");
        }
    } else {
        printf("Test 1 (Basic functionality): FAIL - Could not create file\\n");
    }

    /* Test 2: Lazy fetching - only fetch what's needed */
    lazy_attr_manager_t mgr2;
    lazy_attr_manager_init(&mgr2, 1.0, 60.0);
    for (int i = 0; i < 10; i++) {
        char path[32];
        snprintf(path, sizeof(path), "/file%d.txt", i);
        create_file(&mgr2, path);
    }

    /* Only access size for each file */
    for (int i = 0; i < 10; i++) {
        char path[32];
        snprintf(path, sizeof(path), "/file%d.txt", i);
        get_size(&mgr2, path, &size_out);
    }

    int fetch_count = get_attr_fetch_count(&mgr2);
    /* Should be ~10 fetches (one per file for size only) */
    if (fetch_count <= 15) {
        printf("Test 2 (Lazy fetching): PASS - %d fetches\\n", fetch_count);
        passed++;
    } else {
        printf("Test 2 (Lazy fetching): FAIL - %d fetches (expected <= 15)\\n", fetch_count);
    }

    /* Test 3: Caching - repeated access doesn't refetch */
    lazy_attr_manager_t mgr3;
    lazy_attr_manager_init(&mgr3, 1.0, 60.0);
    create_file(&mgr3, "/cached.txt");
    get_size(&mgr3, "/cached.txt", &size_out);
    int fetches_before = get_attr_fetch_count(&mgr3);

    for (int i = 0; i < 10; i++) {
        get_size(&mgr3, "/cached.txt", &size_out);
    }

    int fetches_after = get_attr_fetch_count(&mgr3);
    if (fetches_after == fetches_before) {
        printf("Test 3 (Caching): PASS - No refetch for cached\\n");
        passed++;
    } else {
        printf("Test 3 (Caching): FAIL - Refetched %d times\\n", fetches_after - fetches_before);
    }

    /* Test 4: Invalidation works */
    lazy_attr_manager_t mgr4;
    lazy_attr_manager_init(&mgr4, 1.0, 60.0);
    create_file(&mgr4, "/inval.txt");
    get_size(&mgr4, "/inval.txt", &size_out);
    fetches_before = get_attr_fetch_count(&mgr4);
    invalidate(&mgr4, "/inval.txt");
    get_size(&mgr4, "/inval.txt", &size_out);
    fetches_after = get_attr_fetch_count(&mgr4);

    if (fetches_after > fetches_before) {
        printf("Test 4 (Invalidation): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (Invalidation): FAIL - Invalidation didn't force refetch\\n");
    }

    /* Test 5: Performance - reduction when accessing subset */
    lazy_attr_manager_t mgr5;
    lazy_attr_manager_init(&mgr5, 1.0, 60.0);
    for (int i = 0; i < 20; i++) {
        char path[32];
        snprintf(path, sizeof(path), "/p%d.txt", i);
        create_file(&mgr5, path);
    }

    /* Access only size for all files, then size again */
    for (int i = 0; i < 20; i++) {
        char path[32];
        snprintf(path, sizeof(path), "/p%d.txt", i);
        get_size(&mgr5, path, &size_out);
    }
    for (int i = 0; i < 20; i++) {
        char path[32];
        snprintf(path, sizeof(path), "/p%d.txt", i);
        get_size(&mgr5, path, &size_out);
    }

    fetch_count = get_attr_fetch_count(&mgr5);
    /* Without caching: 40 fetches
       With caching: ~20 fetches (first access only) */
    double reduction = (40.0 - fetch_count) / 40.0;

    if (reduction >= 0.40) {  /* At least 40% reduction */
        printf("Test 5 (Performance): PASS - %.1f%% reduction\\n", reduction * 100);
        passed++;
    } else {
        printf("Test 5 (Performance): FAIL - %.1f%% reduction\\n", reduction * 100);
    }

    printf("Score: %d/5\\n", passed);

    /* Performance test */
    {
        lazy_attr_manager_t perf_mgr;
        int64_t perf_size;
        struct timespec perf_ts_start, perf_ts_end;

        lazy_attr_manager_init(&perf_mgr, 0.0, 100.0);
        for (int i = 0; i < 50; i++) {
            char path[32];
            snprintf(path, sizeof(path), "/pf%d.txt", i);
            create_file(&perf_mgr, path);
        }

        clock_gettime(CLOCK_MONOTONIC, &perf_ts_start);
        for (int i = 0; i < 20000; i++) {
            char path[32];
            snprintf(path, sizeof(path), "/pf%d.txt", i % 50);
            get_size(&perf_mgr, path, &perf_size);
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
