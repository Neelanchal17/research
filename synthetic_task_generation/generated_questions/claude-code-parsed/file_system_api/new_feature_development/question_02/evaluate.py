#!/usr/bin/env python3
"""
Evaluation script - transformed for test_eval_unified.py
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from output_structure import Response_structure

import re
import subprocess
import tempfile

def get_reference_code():
    """Load reference code from ref_answer.py"""
    ref_answer_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'ref_answer', 'ref_answer.py')
    import importlib.util
    spec = importlib.util.spec_from_file_location("ref_answer", ref_answer_path)
    ref_module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(ref_module)
    return ref_module.get_reference_answer()


def parse_perf_time(output: str) -> float:
    """Parse performance time from output."""
    match = re.search(r'PERF_TIME:\s*([\d.]+)', output)
    if match:
        return float(match.group(1))
    return float('inf')


TEST_HARNESS = """
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdbool.h>
#include <stdint.h>
#include <sys/types.h>
#include <time.h>


/* Kernel-style types */
typedef uint8_t u8;
typedef uint16_t u16;
typedef uint32_t u32;
typedef uint64_t u64;
typedef int8_t s8;
typedef int16_t s16;
typedef int32_t s32;
typedef int64_t s64;
#define MAX_XATTR_NAME 256
#define MAX_XATTR_VALUE 4096
#define MAX_XATTRS 64
#define MAX_FILES 100

typedef struct {
    char name[MAX_XATTR_NAME];
    uint8_t value[MAX_XATTR_VALUE];
    size_t value_len;
    bool in_use;
} xattr_entry_t;

typedef struct {
    int inode;
    xattr_entry_t attrs[MAX_XATTRS];
    int count;
} file_xattrs_t;

typedef struct {
    file_xattrs_t files[MAX_FILES];
    int file_count;
} xattr_system_t;

__STUDENT_CODE__

int main() {
    int passed = 0;
    xattr_system_t *xs = (xattr_system_t *)malloc(sizeof(xattr_system_t));
    if (!xs) { printf("Score: 0/7\\n"); return 1; }
    char buf[256];

    /* Test 1: Set and get xattr */
    xattr_init(xs);
    int ret = xattr_set(xs, 100, "user.comment", "test value", 10);
    ssize_t len = xattr_get(xs, 100, "user.comment", buf, sizeof(buf));
    if (ret == 0 && len == 10 && memcmp(buf, "test value", 10) == 0) {
        printf("Test 1 (set/get xattr): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (set/get xattr): FAIL\\n");
    }

    /* Test 2: Update existing xattr */
    xattr_set(xs, 100, "user.comment", "new value", 9);
    len = xattr_get(xs, 100, "user.comment", buf, sizeof(buf));
    if (len == 9 && memcmp(buf, "new value", 9) == 0) {
        printf("Test 2 (update xattr): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (update xattr): FAIL\\n");
    }

    /* Test 3: Multiple xattrs */
    xattr_set(xs, 100, "user.author", "john", 4);
    xattr_set(xs, 100, "user.date", "2024-01-01", 10);
    if (xattr_count(xs, 100) == 3) {
        printf("Test 3 (multiple xattrs): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (multiple xattrs): FAIL (count=%d)\\n", xattr_count(xs, 100));
    }

    /* Test 4: Remove xattr */
    ret = xattr_remove(xs, 100, "user.author");
    len = xattr_get(xs, 100, "user.author", buf, sizeof(buf));
    if (ret == 0 && len < 0 && xattr_count(xs, 100) == 2) {
        printf("Test 4 (remove xattr): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (remove xattr): FAIL\\n");
    }

    /* Test 5: List xattrs */
    char list_buf[1024];
    ssize_t list_len = xattr_list(xs, 100, list_buf, sizeof(list_buf));
    if (list_len > 0) {
        printf("Test 5 (list xattrs): PASS\\n");
        passed++;
    } else {
        printf("Test 5 (list xattrs): FAIL\\n");
    }

    /* Test 6: Non-existent xattr */
    len = xattr_get(xs, 100, "user.nonexistent", buf, sizeof(buf));
    if (len  < 0) {
        printf("Test 6 (non-existent): PASS\\n");
        passed++;
    } else {
        printf("Test 6 (non-existent): FAIL\\n");
    }

    /* Test 7: Different files */
    xattr_set(xs, 200, "user.type", "image", 5);
    len = xattr_get(xs, 200, "user.type", buf, sizeof(buf));
    ssize_t other = xattr_get(xs, 100, "user.type", buf, sizeof(buf));
    if (len == 5 && other  < 0) {
        printf("Test 7 (different files): PASS\\n");
        passed++;
    } else {
        printf("Test 7 (different files): FAIL\\n");
    }

    /* Test 8: Remove non-existent xattr */
    ret = xattr_remove(xs, 100, "user.nonexistent_attr");
    if (ret < 0) {
        printf("Test 8 (remove non-existent): PASS\\n");
        passed++;
    } else {
        printf("Test 8 (remove non-existent): FAIL\\n");
    }

    /* Test 9: Get xattr on non-existent inode */
    len = xattr_get(xs, 9999, "user.test", buf, sizeof(buf));
    if (len < 0) {
        printf("Test 9 (non-existent inode): PASS\\n");
        passed++;
    } else {
        printf("Test 9 (non-existent inode): FAIL\\n");
    }

    /* Test 10: Zero-length value */
    ret = xattr_set(xs, 300, "user.empty", "", 0);
    len = xattr_get(xs, 300, "user.empty", buf, sizeof(buf));
    if (ret == 0 && len == 0) {
        printf("Test 10 (zero-length value): PASS\\n");
        passed++;
    } else {
        printf("Test 10 (zero-length value): FAIL\\n");
    }

    /* Test 11: Stress test - 500 set/get operations across multiple files */
    xattr_init(xs);
    int stress_ok = 1;
    for (int f = 0; f < 50 && stress_ok; f++) {
        for (int a = 0; a < 10 && stress_ok; a++) {
            char name[64], value[64];
            snprintf(name, sizeof(name), "user.attr%d", a);
            snprintf(value, sizeof(value), "value_%d_%d", f, a);
            if (xattr_set(xs, 1000 + f, name, value, strlen(value)) != 0) {
                stress_ok = 0;
            }
        }
    }
    /* Verify random samples */
    len = xattr_get(xs, 1025, "user.attr5", buf, sizeof(buf));
    if (stress_ok && len == strlen("value_25_5") && memcmp(buf, "value_25_5", len) == 0) {
        printf("Test 11 (stress 500 ops): PASS\\n");
        passed++;
    } else {
        printf("Test 11 (stress 500 ops): FAIL\\n");
    }

    /* Test 12: State consistency - interleaved set/remove/update */
    xattr_init(xs);
    xattr_set(xs, 500, "user.a", "A", 1);
    xattr_set(xs, 500, "user.b", "B", 1);
    xattr_set(xs, 500, "user.c", "C", 1);
    xattr_remove(xs, 500, "user.b");
    xattr_set(xs, 500, "user.d", "D", 1);
    xattr_set(xs, 500, "user.a", "AA", 2);  /* Update */
    int state_ok = (xattr_count(xs, 500) == 3);
    len = xattr_get(xs, 500, "user.a", buf, sizeof(buf));
    state_ok = state_ok && (len == 2 && memcmp(buf, "AA", 2) == 0);
    len = xattr_get(xs, 500, "user.b", buf, sizeof(buf));
    state_ok = state_ok && (len < 0);  /* Should not exist */
    len = xattr_get(xs, 500, "user.c", buf, sizeof(buf));
    state_ok = state_ok && (len == 1 && buf[0] == 'C');
    len = xattr_get(xs, 500, "user.d", buf, sizeof(buf));
    state_ok = state_ok && (len == 1 && buf[0] == 'D');
    if (state_ok) {
        printf("Test 12 (state consistency): PASS\\n");
        passed++;
    } else {
        printf("Test 12 (state consistency): FAIL\\n");
    }

    /* Test 13: Max xattrs per file boundary */
    xattr_init(xs);
    int max_ok = 1;
    for (int i = 0; i < MAX_XATTRS && max_ok; i++) {
        char name[64];
        snprintf(name, sizeof(name), "user.max%d", i);
        if (xattr_set(xs, 600, name, "x", 1) != 0) max_ok = 0;
    }
    /* One more should fail or succeed depending on impl */
    int extra = xattr_set(xs, 600, "user.overflow", "x", 1);
    if (max_ok && xattr_count(xs, 600) >= MAX_XATTRS - 1) {
        printf("Test 13 (max xattrs boundary): PASS\\n");
        passed++;
    } else {
        printf("Test 13 (max xattrs boundary): FAIL\\n");
    }

    /* Test 14: Large value handling */
    xattr_init(xs);
    char large_val[MAX_XATTR_VALUE];
    memset(large_val, 'X', MAX_XATTR_VALUE);
    ret = xattr_set(xs, 700, "user.large", large_val, MAX_XATTR_VALUE);
    char large_buf[MAX_XATTR_VALUE + 100];
    len = xattr_get(xs, 700, "user.large", large_buf, sizeof(large_buf));
    int large_ok = (ret == 0 && len == MAX_XATTR_VALUE);
    for (int i = 0; i < MAX_XATTR_VALUE && large_ok; i++) {
        if (large_buf[i] != 'X') large_ok = 0;
    }
    if (large_ok) {
        printf("Test 14 (large value): PASS\\n");
        passed++;
    } else {
        printf("Test 14 (large value): FAIL\\n");
    }

    /* Test 15: List correctness with additions and removals */
    xattr_init(xs);
    xattr_set(xs, 800, "user.first", "1", 1);
    xattr_set(xs, 800, "user.second", "2", 1);
    xattr_set(xs, 800, "user.third", "3", 1);
    xattr_remove(xs, 800, "user.second");
    xattr_set(xs, 800, "user.fourth", "4", 1);
    char list_buf2[1024];
    ssize_t list_len2 = xattr_list(xs, 800, list_buf2, sizeof(list_buf2));
    /* List should contain first, third, fourth (not second) */
    int list_ok = (list_len2 > 0);
    /* Check that list contains expected names */
    if (list_ok) {
        int found_first = 0, found_third = 0, found_fourth = 0, found_second = 0;
        char *p = list_buf2;
        while (p < list_buf2 + list_len2) {
            if (strcmp(p, "user.first") == 0) found_first = 1;
            if (strcmp(p, "user.second") == 0) found_second = 1;
            if (strcmp(p, "user.third") == 0) found_third = 1;
            if (strcmp(p, "user.fourth") == 0) found_fourth = 1;
            p += strlen(p) + 1;
        }
        list_ok = found_first && found_third && found_fourth && !found_second;
    }
    if (list_ok) {
        printf("Test 15 (list after remove): PASS\\n");
        passed++;
    } else {
        printf("Test 15 (list after remove): FAIL\\n");
    }

    free(xs);
    printf("Score: %d/15\\n", passed);
    /* Performance test */
    struct timespec perf_ts_start, perf_ts_end;
        clock_gettime(CLOCK_MONOTONIC, &perf_ts_start);
    for (int perf_iter = 0; perf_iter < 10000; perf_iter++) {
        sizeof(xattr_system_t);
        if (!xs);
    }
    clock_gettime(CLOCK_MONOTONIC, &perf_ts_end);
    double perf_time = (perf_ts_end.tv_sec - perf_ts_start.tv_sec) + (perf_ts_end.tv_nsec - perf_ts_start.tv_nsec) / 1e9;
    printf("PERF_TIME: %f\\n", perf_time);

    return passed == 15 ? 0 : 1;
}
"""

def extract_c_code(response: str) -> str:
    """Extract C code from response."""
    # Try to find code in ```c blocks
    pattern = r'```c\s*(.*?)```'
    matches = re.findall(pattern, response, re.DOTALL)
    if matches:
        return '\n'.join(matches)
    # Try generic code blocks
    pattern = r'```\s*(.*?)```'
    matches = re.findall(pattern, response, re.DOTALL)
    if matches:
        return '\n'.join(matches)
    # Return raw response as fallback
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




def compile_and_run(code: str, tmpdir: str, prefix: str = "solution") -> tuple:
    """Compile and run C code, return (success, output, error)."""
    src_file = os.path.join(tmpdir, f'{prefix}.c')
    exe_file = os.path.join(tmpdir, prefix)

    with open(src_file, 'w') as f:
        f.write(code)

    try:
        compile_result = subprocess.run(
            ['gcc', '-o', exe_file, src_file, '-lm', '-w'],
            capture_output=True, text=True, timeout=30
        )
    except subprocess.TimeoutExpired:
        return (False, "", "Compilation timed out")

    if compile_result.returncode != 0:
        return (False, "", compile_result.stderr[:500])

    try:
        run_result = subprocess.run(
            [exe_file],
            capture_output=True,
            text=True,
            timeout=60
        )
        return (True, run_result.stdout, "")
    except subprocess.TimeoutExpired:
        return (False, "", "Execution timed out")
    except Exception as e:
        return (False, "", str(e))

def evaluate_llm_response(response: Response_structure) -> tuple:
    """Evaluate the response and return a tuple (passed, details, score, None)."""
    response_str = response.code

    student_code = extract_c_code(response_str)

    if not student_code.strip():
        details = {"score": 0.0, "compiled": False, "error": "No code found in response_str"}
        score = details["score"]
        passed = score >= 0.5
        return (passed, details, score, None)

    # Get reference code (also extract C code in case it has markdown fences)
    ref_code_raw = get_reference_code()
    ref_code = extract_c_code(ref_code_raw)

    with tempfile.TemporaryDirectory() as tmpdir:
        # Run reference code first
        ref_full_code = TEST_HARNESS.replace("__STUDENT_CODE__", ref_code)
        ref_success, ref_output, ref_error = compile_and_run(ref_full_code, tmpdir, "reference")

        ref_time = float('inf')
        if ref_success:
            ref_time = parse_perf_time(ref_output)

        # Run student code
        student_full_code = TEST_HARNESS.replace("__STUDENT_CODE__", student_code)
        student_success, student_output, student_error = compile_and_run(student_full_code, tmpdir, "student")

        if not student_success:
            details = {"score": 0.0, "compiled": False, "error": student_error}
            score = details["score"]
            passed = score >= 0.5
            return (passed, details, score, None)

        # Parse correctness score
        score_match = re.search(r'Score:\s*(\d+)/(\d+)', student_output)
        if not score_match:
            details = {
                "score": 0.0,
                "compiled": True,
                "error": "Could not parse score from output",
                "output": student_output
            }
            score = details["score"]
            passed = score >= 0.5
            return (passed, details, score, None)

        passed_count = int(score_match.group(1))
        total = int(score_match.group(2))
        correctness_score = passed_count / total if total > 0 else 0.0

        # Parse performance time
        student_time = parse_perf_time(student_output)

        # Calculate performance score based on ratio
        perf_score = 0.0
        ratio = float('inf')
        if ref_time > 0 and student_time < float('inf'):
            ratio = student_time / ref_time
            if ratio <= 1.5:
                perf_score = 1.0
            elif ratio <= 2.0:
                perf_score = 0.75
            elif ratio <= 3.0:
                perf_score = 0.5
            else:
                perf_score = 0.0

        # Combined score: 70% correctness + 30% performance
        final_score = 0.7 * correctness_score + 0.3 * perf_score

        test_results = parse_test_results(student_output)

        details = {
            "score": final_score,
            "compiled": True,
            "tests_passed": passed_count,
            "tests_total": total,
            "passed_tests": test_results["passed_tests"],
            "failed_tests": test_results["failed_tests"],
            "correctness_score": correctness_score,
            "performance_score": perf_score,
            "student_time": student_time,
            "reference_time": ref_time,
            "performance_ratio": ratio,
            "output": student_output
        }

        passed = final_score >= 0.5
        return (passed, details, final_score, None)


if __name__ == "__main__":
    test_response = Response_structure(code="test")
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")
