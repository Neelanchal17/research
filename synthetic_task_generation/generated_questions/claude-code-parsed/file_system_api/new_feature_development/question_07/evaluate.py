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

import resource

# Set unlimited stack size for large struct allocations
try:
    resource.setrlimit(resource.RLIMIT_STACK, (resource.RLIM_INFINITY, resource.RLIM_INFINITY))
except (ValueError, resource.error):
    pass  # Ignore if we can't set unlimited stack

TEST_HARNESS = """
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdbool.h>
#include <stdint.h>
#include <time.h>
#include <sys/types.h>


/* Kernel-style types */
typedef uint8_t u8;
typedef uint16_t u16;
typedef uint32_t u32;
typedef uint64_t u64;
typedef int8_t s8;
typedef int16_t s16;
typedef int32_t s32;
typedef int64_t s64;
#define MAX_VERSIONS 32
#define MAX_FILES 64
#define MAX_DATA_SIZE 4096

typedef struct {
    int version_num;
    time_t timestamp;
    size_t size;
    uint8_t data[MAX_DATA_SIZE];
} file_version_t;

typedef struct {
    int inode;
    file_version_t versions[MAX_VERSIONS];
    int version_count;
    int current_version;
    bool in_use;
} versioned_file_t;

typedef struct {
    versioned_file_t files[MAX_FILES];
    int file_count;
    int max_versions;
} version_system_t;

__STUDENT_CODE__

int main() {
    int passed = 0;
    version_system_t vs;
    char buf[256];

    /* Test 1: Create first version */
    version_init(&vs, 10);
    int v1 = version_create(&vs, 100, "Version 1 content", 17);
    if (v1 == 1 && version_count(&vs, 100) == 1) {
        printf("Test 1 (create version): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (create version): FAIL\\n");
    }

    /* Test 2: Create multiple versions */
    int v2 = version_create(&vs, 100, "Version 2", 9);
    int v3 = version_create(&vs, 100, "Version 3 is longer", 19);
    if (v2 == 2 && v3 == 3 && version_count(&vs, 100) == 3) {
        printf("Test 2 (multiple versions): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (multiple versions): FAIL\\n");
    }

    /* Test 3: Get specific version */
    ssize_t len = version_get(&vs, 100, 1, buf, sizeof(buf));
    buf[len] = '\0';
    if (len == 17 && strcmp(buf, "Version 1 content") == 0) {
        printf("Test 3 (get version): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (get version): FAIL\\n");
    }

    /* Test 4: Current version */
    if (version_current(&vs, 100) == 3) {
        printf("Test 4 (current version): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (current version): FAIL\\n");
    }

    /* Test 5: Revert to old version */
    int ret = version_revert(&vs, 100, 1);
    len = version_get(&vs, 100, version_current(&vs, 100), buf, sizeof(buf));
    buf[len] = '\0';
    if (ret == 0 && strcmp(buf, "Version 1 content") == 0) {
        printf("Test 5 (revert): PASS\\n");
        passed++;
    } else {
        printf("Test 5 (revert): FAIL\\n");
    }

    /* Test 6: Prune old versions */
    version_create(&vs, 100, "V4", 2);
    version_create(&vs, 100, "V5", 2);
    int pruned = version_prune(&vs, 100, 4);
    if (pruned >= 2 && version_count(&vs, 100) <= 3) {
        printf("Test 6 (prune): PASS\\n");
        passed++;
    } else {
        printf("Test 6 (prune): FAIL (pruned=%d, count=%d)\\n", pruned, version_count(&vs, 100));
    }

    /* Test 7: Different files independent */
    version_create(&vs, 200, "File 2 data", 11);
    if (version_count(&vs, 200) == 1 && version_count(&vs, 100) > 1) {
        printf("Test 7 (independent files): PASS\\n");
        passed++;
    } else {
        printf("Test 7 (independent files): FAIL\\n");
    }

    /* Test 8: Stress test - many version operations */
    version_init(&vs, 20);
    int stress_ok = 1;
    /* Create 10 files with 5 versions each */
    for (int f = 0; f < 10 && stress_ok; f++) {
        for (int v = 0; v < 5 && stress_ok; v++) {
            char data[64];
            snprintf(data, sizeof(data), "File%d_v%d", f, v);
            int ver = version_create(&vs, 1000 + f, data, strlen(data));
            if (ver < 0) stress_ok = 0;
        }
    }
    /* Verify random samples */
    char verify_buf[256];
    ssize_t vlen = version_get(&vs, 1005, 3, verify_buf, sizeof(verify_buf));
    verify_buf[vlen] = '\\0';
    if (stress_ok && strcmp(verify_buf, "File5_v2") == 0) {
        printf("Test 8 (stress 500 ops): PASS\\n");
        passed++;
    } else {
        printf("Test 8 (stress 500 ops): FAIL\\n");
    }

    /* Test 9: Revert creates new version with old content */
    version_init(&vs, 10);
    version_create(&vs, 300, "Original", 8);
    version_create(&vs, 300, "Modified", 8);
    version_create(&vs, 300, "Changed", 7);
    version_revert(&vs, 300, 1);  /* Revert to "Original" */
    /* Current should be version 4, content should be "Original" */
    int ver_num = version_current(&vs, 300);
    int revert_ok = (ver_num == 4);
    vlen = version_get(&vs, 300, ver_num, verify_buf, sizeof(verify_buf));
    verify_buf[vlen] = '\\0';
    revert_ok = revert_ok && (strcmp(verify_buf, "Original") == 0);
    /* Old versions should still be accessible */
    vlen = version_get(&vs, 300, 2, verify_buf, sizeof(verify_buf));
    verify_buf[vlen] = '\\0';
    revert_ok = revert_ok && (strcmp(verify_buf, "Modified") == 0);
    if (revert_ok) {
        printf("Test 9 (revert semantics): PASS\\n");
        passed++;
    } else {
        printf("Test 9 (revert semantics): FAIL\\n");
    }

    /* Test 10: Prune keeps only recent versions */
    version_init(&vs, 20);
    for (int i = 1; i <= 10; i++) {
        char data[32];
        snprintf(data, sizeof(data), "Version%d", i);
        version_create(&vs, 400, data, strlen(data));
    }
    /* Prune versions before 8 */
    pruned = version_prune(&vs, 400, 8);
    int prune_ok = (pruned >= 7);  /* Should prune 1-7 */
    prune_ok = prune_ok && (version_count(&vs, 400) == 3);  /* Keep 8, 9, 10 */
    /* Version 7 should not exist */
    vlen = version_get(&vs, 400, 7, verify_buf, sizeof(verify_buf));
    prune_ok = prune_ok && (vlen < 0);
    /* Version 8 should exist */
    vlen = version_get(&vs, 400, 8, verify_buf, sizeof(verify_buf));
    prune_ok = prune_ok && (vlen > 0);
    if (prune_ok) {
        printf("Test 10 (prune correctness): PASS\\n");
        passed++;
    } else {
        printf("Test 10 (prune correctness): FAIL\\n");
    }

    /* Test 11: Version number continuity after operations */
    version_init(&vs, 10);
    int va = version_create(&vs, 500, "A", 1);
    int vb = version_create(&vs, 500, "B", 1);
    int vc = version_create(&vs, 500, "C", 1);
    version_prune(&vs, 500, 2);  /* Remove v1 */
    int vd = version_create(&vs, 500, "D", 1);
    /* Version numbers should still be sequential */
    int cont_ok = (va == 1 && vb == 2 && vc == 3 && vd == 4);
    cont_ok = cont_ok && (version_current(&vs, 500) == 4);
    if (cont_ok) {
        printf("Test 11 (version continuity): PASS\\n");
        passed++;
    } else {
        printf("Test 11 (version continuity): FAIL\\n");
    }

    /* Test 12: Get non-existent version */
    version_init(&vs, 10);
    version_create(&vs, 600, "data", 4);
    vlen = version_get(&vs, 600, 999, verify_buf, sizeof(verify_buf));
    if (vlen < 0) {
        printf("Test 12 (non-existent version): PASS\\n");
        passed++;
    } else {
        printf("Test 12 (non-existent version): FAIL\\n");
    }

    printf("Score: %d/12\\n", passed);
    /* Performance test */
    struct timespec perf_ts_start, perf_ts_end;
        clock_gettime(CLOCK_MONOTONIC, &perf_ts_start);
    for (int perf_iter = 0; perf_iter < 10000; perf_iter++) {
        version_init(&vs, 10);
        version_create(&vs, 100, "Version 1 content", 17);
        version_count(&vs, 100);
        version_current(&vs, 100);
    }
    clock_gettime(CLOCK_MONOTONIC, &perf_ts_end);
    double perf_time = (perf_ts_end.tv_sec - perf_ts_start.tv_sec) + (perf_ts_end.tv_nsec - perf_ts_start.tv_nsec) / 1e9;
    printf("PERF_TIME: %f\\n", perf_time);

    return passed == 12 ? 0 : 1;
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
