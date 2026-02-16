#!/usr/bin/env python3
"""
Evaluation script for Add Negative Lookup Caching.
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
#define MAX_CACHE_ENTRIES 256
#define MAX_PATH_LEN 256

/* Cache entry for lookup results */
typedef struct {
    char path[MAX_PATH_LEN];
    int file_handle;      /* -1 for negative cache (file not found) */
    double expires_at;
    bool is_negative;     /* true if this is a negative cache entry */
    bool in_use;
} cache_entry_t;

/* Server file entry */
typedef struct {
    char path[MAX_PATH_LEN];
    int file_handle;
    bool in_use;
} server_file_t;

/* Lookup manager with caching */
typedef struct {
    double server_latency_ms;
    double positive_cache_timeout;
    double negative_cache_timeout;
    int lookup_count;          /* Number of server lookups performed */
    int next_fh;               /* Next file handle to assign */
    server_file_t server_files[MAX_FILES];
    cache_entry_t cache[MAX_CACHE_ENTRIES];
} lookup_manager_t;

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

/* Provided API: Perform server lookup */
static int server_lookup(lookup_manager_t *mgr, const char *path) {
    apply_latency(mgr->server_latency_ms);
    mgr->lookup_count++;

    for (int i = 0; i < MAX_FILES; i++) {
        if (mgr->server_files[i].in_use &&
            strcmp(mgr->server_files[i].path, path) == 0) {
            return mgr->server_files[i].file_handle;
        }
    }
    return -1;  /* Not found */
}

"""

TEST_HARNESS = """

int main() {
    int passed = 0;
    lookup_manager_t mgr;

    /* Test 1: Basic lookup functionality */
    lookup_manager_init(&mgr, 1.0, 30.0, 10.0);
    int fh = create_file(&mgr, "/test.txt");
    int result = lookup(&mgr, "/test.txt");
    if (result == fh && fh > 0) {
        printf("Test 1 (Basic lookup): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (Basic lookup): FAIL - Got %d, expected %d\\n", result, fh);
    }

    /* Test 2: Negative caching reduces lookups */
    lookup_manager_t mgr2;
    lookup_manager_init(&mgr2, 1.0, 30.0, 10.0);
    /* First lookup - contacts server */
    lookup(&mgr2, "/nonexistent.txt");
    int initial = get_lookup_count(&mgr2);

    /* 10 more lookups - should hit negative cache */
    for (int i = 0; i < 10; i++) {
        lookup(&mgr2, "/nonexistent.txt");
    }

    int final = get_lookup_count(&mgr2);
    int new_lookups = final - initial;

    if (new_lookups == 0) {
        printf("Test 2 (Negative cache): PASS - No new lookups for cached negative\\n");
        passed++;
    } else {
        printf("Test 2 (Negative cache): FAIL - %d lookups (expected 0)\\n", new_lookups);
    }

    /* Test 3: Create invalidates negative cache */
    lookup_manager_t mgr3;
    lookup_manager_init(&mgr3, 1.0, 30.0, 60.0);
    lookup(&mgr3, "/will_create.txt");  /* Cache negative */
    create_file(&mgr3, "/will_create.txt");
    result = lookup(&mgr3, "/will_create.txt");

    if (result > 0) {
        printf("Test 3 (Invalidate on create): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (Invalidate on create): FAIL - Create did not invalidate negative cache\\n");
    }

    /* Test 4: Negative cache expires */
    lookup_manager_t mgr4;
    lookup_manager_init(&mgr4, 1.0, 30.0, 0.1);  /* 100ms negative timeout */
    lookup(&mgr4, "/expire.txt");
    int lookups_before = get_lookup_count(&mgr4);
    usleep(150000);  /* Sleep 150ms */
    lookup(&mgr4, "/expire.txt");
    int lookups_after = get_lookup_count(&mgr4);

    if (lookups_after > lookups_before) {
        printf("Test 4 (Expiration): PASS - Negative cache expired\\n");
        passed++;
    } else {
        printf("Test 4 (Expiration): FAIL - Negative cache did not expire\\n");
    }

    /* Test 5: Performance - 75% reduction */
    lookup_manager_t mgr5;
    lookup_manager_init(&mgr5, 1.0, 30.0, 60.0);

    /* Lookup 10 different non-existent files */
    for (int i = 0; i < 10; i++) {
        char path[64];
        sprintf(path, "/missing%d.txt", i);
        lookup(&mgr5, path);
    }
    initial = get_lookup_count(&mgr5);

    /* Repeat each lookup 10 times */
    for (int j = 0; j < 10; j++) {
        for (int i = 0; i < 10; i++) {
            char path[64];
            sprintf(path, "/missing%d.txt", i);
            lookup(&mgr5, path);
        }
    }

    final = get_lookup_count(&mgr5);
    /* Without cache: 10 + 100 = 110 lookups
       With cache: 10 lookups (initial only) */
    double reduction = (110.0 - final) / 110.0;

    if (reduction >= 0.75) {
        printf("Test 5 (Performance): PASS - %.1f%% reduction\\n", reduction * 100);
        passed++;
    } else {
        printf("Test 5 (Performance): FAIL - %.1f%% reduction (need 75%%)\\n", reduction * 100);
    }

    printf("Score: %d/5\\n", passed);

    /* Performance test */
    {
        lookup_manager_t perf_mgr;
        struct timespec perf_ts_start, perf_ts_end;

        lookup_manager_init(&perf_mgr, 0.0, 100.0, 100.0);

        for (int i = 0; i < 50; i++) {
            char path[64];
            sprintf(path, "/perf%d.txt", i);
            create_file(&perf_mgr, path);
        }

        clock_gettime(CLOCK_MONOTONIC, &perf_ts_start);
        for (int i = 0; i < 50000; i++) {
            char path[64];
            sprintf(path, "/perf%d.txt", i % 50);
            lookup(&perf_mgr, path);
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
