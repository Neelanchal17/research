#!/usr/bin/env python3
"""
Evaluation script for: New Feature Development Question 7: File Versioning
Compiles and runs the student's C code with the test harness.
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
    match = re.search(r'PERF_TIME:\s*([\d.]+)', output)
    if match:
        return float(match.group(1))
    return float('inf')


HEADER_CODE = '''
#include <stdio.h>
#include <time.h>
#include <stdint.h>
#include <stdbool.h>
#include <string.h>

#define MAX_FILES 16
#define MAX_VERSIONS 8
#define MAX_NAME_LEN 31

typedef struct {
    int32_t segment;
    uint32_t timestamp;
} VersionInfo;

typedef struct {
    char name[MAX_NAME_LEN + 1];
    VersionInfo versions[MAX_VERSIONS];
    int version_count;
    bool valid;
} VersionedFile;

typedef struct {
    VersionedFile files[MAX_FILES];
    uint32_t current_time;
} VersionTracker;
'''

TEST_HARNESS = '''
int main(){
    int passed = 0;
    VersionTracker vt;

/* Test 1: First write creates version 1 */
    ver_init(&vt);
    ver_record_write(&vt, "doc.txt", 100);
    if (ver_get_count(&vt, "doc.txt") == 1) {
        printf("Test 1 (first version): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (first version): FAIL\\n");
    }

    /* Test 2: Multiple writes create versions */
    ver_tick(&vt);
    ver_record_write(&vt, "doc.txt", 200);
    ver_tick(&vt);
    ver_record_write(&vt, "doc.txt", 300);
    if (ver_get_count(&vt, "doc.txt") == 3) {
        printf("Test 2 (multiple versions): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (multiple versions): FAIL\\n");
    }

    /* Test 3: Get current version */
    if (ver_get_version(&vt, "doc.txt", 0) == 300) {
        printf("Test 3 (current version): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (current version): FAIL\\n");
    }

    /* Test 4: Get previous version */
    if (ver_get_version(&vt, "doc.txt", 1) == 200) {
        printf("Test 4 (previous version): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (previous version): FAIL\\n");
    }

    /* Test 5: Version limit (oldest dropped) */
    ver_init(&vt);
    for (int i = 0; i < 10; i++) {
        ver_record_write(&vt, "big.txt", i * 10);
        ver_tick(&vt);
    }
    if (ver_get_count(&vt, "big.txt") == MAX_VERSIONS) {
        printf("Test 5 (version limit): PASS\\n");
        passed++;
    } else {
        printf("Test 5 (version limit): FAIL\\n");
    }

    /* Test 6: Non-existent file */
    if (ver_get_count(&vt, "none.txt") == 0 &&
        ver_get_version(&vt, "none.txt", 0) == -1) {
        printf("Test 6 (non-existent): PASS\\n");
        passed++;
    } else {
        printf("Test 6 (non-existent): FAIL\\n");
    }

    /* Test 7: Stress test - 500 write operations across multiple files */
    ver_init(&vt);
    for (int i = 0; i < 500; i++) {
        char fname[32];
        sprintf(fname, "file%d.txt", i % MAX_FILES);
        ver_record_write(&vt, fname, i * 10);
        ver_tick(&vt);
    }
    /* Each file should have MAX_VERSIONS or close to it */
    bool stress_pass = true;
    for (int i = 0; i < MAX_FILES; i++) {
        char fname[32];
        sprintf(fname, "file%d.txt", i);
        if (ver_get_count(&vt, fname) == 0) {
            stress_pass = false;
            break;
        }
    }
    if (stress_pass) {
        printf("Test 7 (stress 500 writes): PASS\\n");
        passed++;
    } else {
        printf("Test 7 (stress 500 writes): FAIL\\n");
    }

    /* Test 8: Version history order - most recent first */
    ver_init(&vt);
    for (int i = 0; i < 5; i++) {
        ver_record_write(&vt, "ordered.txt", (i + 1) * 100);
        ver_tick(&vt);
    }
    bool order_pass = true;
    /* Version 0 = most recent (500), version 1 = 400, etc. */
    if (ver_get_version(&vt, "ordered.txt", 0) != 500) order_pass = false;
    if (ver_get_version(&vt, "ordered.txt", 1) != 400) order_pass = false;
    if (ver_get_version(&vt, "ordered.txt", 4) != 100) order_pass = false;
    if (order_pass) {
        printf("Test 8 (version order): PASS\\n");
        passed++;
    } else {
        printf("Test 8 (version order): FAIL\\n");
    }

    /* Test 9: Invalid version_back index */
    ver_init(&vt);
    ver_record_write(&vt, "small.txt", 42);
    if (ver_get_version(&vt, "small.txt", -1) == -1 &&
        ver_get_version(&vt, "small.txt", 5) == -1 &&
        ver_get_version(&vt, "small.txt", MAX_VERSIONS) == -1) {
        printf("Test 9 (invalid version_back): PASS\\n");
        passed++;
    } else {
        printf("Test 9 (invalid version_back): FAIL\\n");
    }

    /* Test 10: Maximum files handling */
    ver_init(&vt);
    bool maxfiles_pass = true;
    for (int i = 0; i < MAX_FILES + 5; i++) {
        char fname[32];
        sprintf(fname, "maxfile%d.txt", i);
        ver_record_write(&vt, fname, i * 10);
    }
    /* First MAX_FILES should exist */
    for (int i = 0; i < MAX_FILES; i++) {
        char fname[32];
        sprintf(fname, "maxfile%d.txt", i);
        if (ver_get_count(&vt, fname) == 0) {
            maxfiles_pass = false;
        }
    }
    if (maxfiles_pass) {
        printf("Test 10 (max files): PASS\\n");
        passed++;
    } else {
        printf("Test 10 (max files): FAIL\\n");
    }

    /* Test 11: Version dropping (oldest versions removed) */
    ver_init(&vt);
    /* Write MAX_VERSIONS + 3 times */
    for (int i = 0; i < MAX_VERSIONS + 3; i++) {
        ver_record_write(&vt, "overflow.txt", i * 10);
        ver_tick(&vt);
    }
    /* Count should be MAX_VERSIONS */
    /* Most recent should be (MAX_VERSIONS + 2) * 10 */
    /* Oldest kept should be 30 (version indices 0-7 hold values 100,90,80,70,60,50,40,30) */
    bool drop_pass = (ver_get_count(&vt, "overflow.txt") == MAX_VERSIONS);
    int32_t newest = ver_get_version(&vt, "overflow.txt", 0);
    if (drop_pass && newest == (MAX_VERSIONS + 2) * 10) {
        printf("Test 11 (version dropping): PASS\\n");
        passed++;
    } else {
        printf("Test 11 (version dropping): FAIL\\n");
    }

    printf("Score: %d/11\\n", passed);

    /* Performance measurement */
    struct timespec perf_ts_start, perf_ts_end;
        clock_gettime(CLOCK_MONOTONIC, &perf_ts_start);
    for (int perf_i = 0; perf_i < 5000; perf_i++) {
        VersionTracker perf_vt;
        ver_init(&perf_vt);
        for (int j = 0; j < MAX_VERSIONS + 2; j++) {
            ver_record_write(&perf_vt, "perf_file.txt", (perf_i * 100) + j * 10);
            ver_tick(&perf_vt);
        }
        ver_get_count(&perf_vt, "perf_file.txt");
        for (int j = 0; j < MAX_VERSIONS; j++) {
            ver_get_version(&perf_vt, "perf_file.txt", j);
        }
    }
    clock_gettime(CLOCK_MONOTONIC, &perf_ts_end);
    double perf_time = (perf_ts_end.tv_sec - perf_ts_start.tv_sec) + (perf_ts_end.tv_nsec - perf_ts_start.tv_nsec) / 1e9;
    printf("PERF_TIME: %f\\n", perf_time);

    return passed >= 8 ? 0 : 1;  /* Need 8/11 (73%) to pass */
}
'''


def extract_c_code(response: str) -> str:
    """Extract C code from markdown code blocks or raw text."""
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



def run_code(code: str, tmpdir: str, suffix: str = "") -> tuple:
    """Compile and run code, return (success, output, error)"""
    full_code = HEADER_CODE + '\n' + code + '\n' + TEST_HARNESS
    src_file = os.path.join(tmpdir, f'solution{suffix}.c')
    exe_file = os.path.join(tmpdir, f'solution{suffix}')

    with open(src_file, 'w') as f:
        f.write(full_code)

    try:
        compile_result = subprocess.run(
            ['gcc', '-o', exe_file, src_file, '-lm', '-w', '-O2'],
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
    response_str = response.code

    """Evaluate the student's C code implementation."""
    student_code = extract_c_code(response_str)

    if not student_code.strip():
        return (False, {"score": 0.0, "compiled": False, "error": "No code found"}, 0.0, None)

    with tempfile.TemporaryDirectory() as tmpdir:
        # Run reference code first
        ref_code = get_reference_code()
        ref_success, ref_output, ref_error = run_code(ref_code, tmpdir, "_ref")
        ref_time = parse_perf_time(ref_output) if ref_success else float('inf')

        # Run student code
        student_success, student_output, student_error = run_code(student_code, tmpdir, "_student")

        if not student_success:
            return (False, {"score": 0.0, "compiled": False, "error": student_error}, 0.0, None)

        # Parse correctness score
        score_match = re.search(r'Score:\s*(\d+)/(\d+)', student_output)
        if not score_match:
            return (False, {"score": 0.0, "compiled": True, "error": "Could not parse score", "output": student_output}, 0.0, None)

        passed_tests = int(score_match.group(1))
        total = int(score_match.group(2))
        correctness_score = passed_tests / total if total > 0 else 0.0

        # Parse performance time
        student_time = parse_perf_time(student_output)

        # Calculate performance score based on ratio to reference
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
        else:
            perf_score = 0.0

        # Final score: 70% correctness + 30% performance
        final_score = 0.7 * correctness_score + 0.3 * perf_score
        passed = final_score >= 0.5

        return (passed, {
            "score": final_score,
            "correctness_score": correctness_score,
            "performance_score": perf_score,
            "student_time": student_time,
            "ref_time": ref_time,
            "time_ratio": student_time / ref_time if ref_time > 0 else float('inf'),
            "compiled": True,
            "passed": passed_tests,
            "total": total,
            "output": student_output
        }, final_score, None)


if __name__ == "__main__":
    # Simple test
    test_response = Response_structure(code="test code")
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")
