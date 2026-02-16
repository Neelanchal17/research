#!/usr/bin/env python3
"""
Evaluation script for Optimize Path Traversal with Directory Entry Caching.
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

#define MAX_PATH_LEN 256
#define MAX_PATHS 256
#define MAX_CACHE_ENTRIES 512

/* Server filesystem entry: stores path -> (is_dir, file_handle) mapping */
typedef struct {
    char path[MAX_PATH_LEN];
    bool is_dir;
    int file_handle;
    bool in_use;
} server_entry_t;

/* Dentry cache entry */
typedef struct {
    char path[MAX_PATH_LEN];
    int file_handle;      /* -1 for negative cache */
    bool is_dir;
    double expires_at;
    bool is_negative;
    bool in_use;
} dentry_cache_entry_t;

/* NFS path manager with dentry cache */
typedef struct {
    double server_latency_ms;
    double cache_timeout_sec;
    double negative_cache_timeout_sec;
    int lookup_count;
    int next_fh;
    server_entry_t server_fs[MAX_PATHS];
    dentry_cache_entry_t dentry_cache[MAX_CACHE_ENTRIES];
} nfs_path_manager_t;

/* Helper function to get current time as double */
static inline double get_current_time(void) {
    struct timespec ts;
    clock_gettime(CLOCK_REALTIME, &ts);
    return ts.tv_sec + ts.tv_nsec / 1e9;
}

/* Provided API: Find server entry by path */
static server_entry_t* find_server_entry(nfs_path_manager_t *mgr, const char *path) {
    for (int i = 0; i < MAX_PATHS; i++) {
        if (mgr->server_fs[i].in_use && strcmp(mgr->server_fs[i].path, path) == 0) {
            return &mgr->server_fs[i];
        }
    }
    return NULL;
}

/* Provided API: Find or create server entry */
static server_entry_t* get_or_create_server_entry(nfs_path_manager_t *mgr, const char *path, bool is_dir) {
    server_entry_t *entry = find_server_entry(mgr, path);
    if (entry) return entry;

    /* Find empty slot */
    for (int i = 0; i < MAX_PATHS; i++) {
        if (!mgr->server_fs[i].in_use) {
            entry = &mgr->server_fs[i];
            strncpy(entry->path, path, MAX_PATH_LEN - 1);
            entry->path[MAX_PATH_LEN - 1] = '\\0';
            entry->is_dir = is_dir;
            entry->file_handle = mgr->next_fh++;
            entry->in_use = true;
            return entry;
        }
    }
    return NULL;
}

/* Provided API: Server LOOKUP RPC - looks up path on server */
static int server_lookup(nfs_path_manager_t *mgr, const char *full_path,
                                   bool *is_dir_out, int *fh_out) {
    usleep((useconds_t)(mgr->server_latency_ms * 1000));
    mgr->lookup_count++;

    server_entry_t *entry = find_server_entry(mgr, full_path);
    if (entry) {
        if (is_dir_out) *is_dir_out = entry->is_dir;
        if (fh_out) *fh_out = entry->file_handle;
        return 0;
    }
    return -1;
}

"""

TEST_HARNESS = """

int main() {
    int passed = 0;
    nfs_path_manager_t mgr;
    int fh;

    /* Test 1: Basic path resolution */
    path_manager_init(&mgr, 1.0, 30.0, 5.0);
    create_path(&mgr, "/home/user/file.txt", false);
    if (resolve_path(&mgr, "/home/user/file.txt", &fh) == 0 && fh >= 0) {
        printf("Test 1 (Basic path resolution): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (Basic path resolution): FAIL\\n");
    }

    /* Test 2: Caching reduces lookups */
    nfs_path_manager_t mgr2;
    path_manager_init(&mgr2, 1.0, 10.0, 5.0);
    create_path(&mgr2, "/a/b/c/d/file.txt", false);
    resolve_path(&mgr2, "/a/b/c/d/file.txt", &fh);
    int initial_lookups = get_lookup_count(&mgr2);

    for (int i = 0; i < 10; i++) {
        resolve_path(&mgr2, "/a/b/c/d/file.txt", &fh);
    }

    int final_lookups = get_lookup_count(&mgr2);
    int new_lookups = final_lookups - initial_lookups;

    if (new_lookups == 0) {
        printf("Test 2 (Caching reduces lookups): PASS - No new lookups for cached path\\n");
        passed++;
    } else {
        printf("Test 2 (Caching reduces lookups): FAIL - %d lookups for cached path\\n", new_lookups);
    }

    /* Test 3: Negative caching */
    nfs_path_manager_t mgr3;
    path_manager_init(&mgr3, 1.0, 30.0, 10.0);
    create_path(&mgr3, "/exists", false);
    resolve_path(&mgr3, "/notexists/file.txt", &fh);  /* Should cache negative */
    int lookups_before = get_lookup_count(&mgr3);
    resolve_path(&mgr3, "/notexists/file.txt", &fh);  /* Should hit negative cache */
    int lookups_after = get_lookup_count(&mgr3);

    if (lookups_after == lookups_before) {
        printf("Test 3 (Negative caching): PASS - Negative cache works\\n");
        passed++;
    } else {
        printf("Test 3 (Negative caching): FAIL - Negative lookup not cached\\n");
    }

    /* Test 4: Directory invalidation */
    nfs_path_manager_t mgr4;
    path_manager_init(&mgr4, 1.0, 60.0, 5.0);
    create_path(&mgr4, "/dir/subdir/file.txt", false);
    resolve_path(&mgr4, "/dir/subdir/file.txt", &fh);
    lookups_before = get_lookup_count(&mgr4);
    invalidate_directory(&mgr4, "/dir");
    resolve_path(&mgr4, "/dir/subdir/file.txt", &fh);
    lookups_after = get_lookup_count(&mgr4);

    if (lookups_after > lookups_before) {
        printf("Test 4 (Directory invalidation): PASS - Invalidation forces re-lookup\\n");
        passed++;
    } else {
        printf("Test 4 (Directory invalidation): FAIL - Invalidation did not work\\n");
    }

    /* Test 5: Performance - 70% reduction */
    nfs_path_manager_t mgr5;
    path_manager_init(&mgr5, 1.0, 60.0, 5.0);
    create_path(&mgr5, "/deep/path/to/some/file.txt", false);

    /* First resolve populates cache */
    resolve_path(&mgr5, "/deep/path/to/some/file.txt", &fh);
    int baseline_lookups = get_lookup_count(&mgr5);

    /* 20 more accesses */
    for (int i = 0; i < 20; i++) {
        resolve_path(&mgr5, "/deep/path/to/some/file.txt", &fh);
    }

    int total_lookups = get_lookup_count(&mgr5);
    /* Without cache: 21 * 5 = 105 lookups */
    /* With cache: 5 lookups (first access only) */
    int expected_without_cache = baseline_lookups * 21;
    double reduction = (double)(expected_without_cache - total_lookups) / expected_without_cache;

    if (reduction >= 0.70) {
        printf("Test 5 (Performance): PASS - %.1f%% reduction\\n", reduction * 100);
        passed++;
    } else {
        printf("Test 5 (Performance): FAIL - %.1f%% reduction (need 70%%)\\n", reduction * 100);
    }

    printf("Score: %d/5\\n", passed);

    /* Performance test */
    {
        nfs_path_manager_t perf_mgr;
        int perf_fh;
        struct timespec perf_ts_start, perf_ts_end;

        path_manager_init(&perf_mgr, 0.0, 100.0, 10.0);  /* No latency for perf test */
        create_path(&perf_mgr, "/a/b/c/d/e/f/g/file.txt", false);

        clock_gettime(CLOCK_MONOTONIC, &perf_ts_start);
        for (int i = 0; i < 50000; i++) {
            resolve_path(&perf_mgr, "/a/b/c/d/e/f/g/file.txt", &perf_fh);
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
