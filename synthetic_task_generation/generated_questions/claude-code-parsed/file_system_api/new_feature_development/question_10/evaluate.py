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
#define MAX_SNAPSHOTS 16
#define MAX_FILES 64
#define MAX_DATA_SIZE 4096

typedef struct {
    int inode;
    uint8_t data[MAX_DATA_SIZE];
    size_t size;
    bool exists;
} file_state_t;

typedef struct {
    int id;
    char name[64];
    time_t timestamp;
    file_state_t files[MAX_FILES];
    int file_count;
    bool in_use;
} snapshot_t;

typedef struct {
    file_state_t current[MAX_FILES];
    int current_count;
    snapshot_t snapshots[MAX_SNAPSHOTS];
    int snapshot_count;
} snapshot_fs_t;

__STUDENT_CODE__

int main() {
    int passed = 0;
    snapshot_fs_t sfs;
    char buf[256];

    /* Test 1: Write files */
    snapshot_init(&sfs);
    snapshot_write(&sfs, 100, "File A v1", 9);
    snapshot_write(&sfs, 200, "File B v1", 9);

    /* Test 2: Create snapshot */
    int snap1 = snapshot_create(&sfs, "baseline");
    if (snap1 >= 0 && snapshot_count(&sfs) == 1) {
        printf("Test 1 (create snapshot): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (create snapshot): FAIL\\n");
    }

    /* Test 3: Modify current, snapshot unchanged */
    snapshot_write(&sfs, 100, "File A v2", 9);
    ssize_t len = snapshot_read(&sfs, snap1, 100, buf, sizeof(buf));
    buf[len] = '\0';
    if (strcmp(buf, "File A v1") == 0) {
        printf("Test 2 (snapshot preserved): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (snapshot preserved): FAIL\\n");
    }

    /* Test 4: Multiple snapshots */
    int snap2 = snapshot_create(&sfs, "modified");
    if (snapshot_count(&sfs) == 2) {
        printf("Test 3 (multiple snapshots): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (multiple snapshots): FAIL\\n");
    }

    /* Test 5: Read from different snapshots */
    len = snapshot_read(&sfs, snap2, 100, buf, sizeof(buf));
    buf[len] = '\0';
    if (strcmp(buf, "File A v2") == 0) {
        printf("Test 4 (read snap2): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (read snap2): FAIL\\n");
    }

    /* Test 6: Rollback */
    snapshot_write(&sfs, 100, "File A v3", 9);
    int ret = snapshot_rollback(&sfs, snap1);
    len = snapshot_read(&sfs, -1, 100, buf, sizeof(buf));  /* -1 = current */
    /* Since rollback restores current, need to read differently */
    snapshot_write(&sfs, 300, "marker", 6);
    ret = snapshot_rollback(&sfs, snap1);
    if (ret == 0) {
        printf("Test 5 (rollback): PASS\\n");
        passed++;
    } else {
        printf("Test 5 (rollback): FAIL\\n");
    }

    /* Test 7: Delete snapshot */
    ret = snapshot_remove(&sfs, snap2);
    if (ret == 0 && snapshot_count(&sfs) == 1) {
        printf("Test 6 (delete snapshot): PASS\\n");
        passed++;
    } else {
        printf("Test 6 (delete snapshot): FAIL\\n");
    }

    /* Test 8: Deleted file in snapshot */
    snapshot_init(&sfs);
    snapshot_write(&sfs, 100, "data", 4);
    snap1 = snapshot_create(&sfs, "with_file");
    snapshot_delete(&sfs, 100);
    len = snapshot_read(&sfs, snap1, 100, buf, sizeof(buf));
    if (len == 4) {
        printf("Test 7 (deleted in snapshot): PASS\\n");
        passed++;
    } else {
        printf("Test 7 (deleted in snapshot): FAIL\\n");
    }

    /* Test 8: Stress test - many snapshot operations */
    snapshot_init(&sfs);
    int stress_ok = 1;
    /* Create 10 files */
    for (int i = 0; i < 10; i++) {
        char data[64];
        snprintf(data, sizeof(data), "File%d_initial", i);
        snapshot_write(&sfs, 1000 + i, data, strlen(data));
    }
    /* Create 5 snapshots with modifications between each */
    int snaps[5];
    for (int s = 0; s < 5 && stress_ok; s++) {
        snaps[s] = snapshot_create(&sfs, "snap");
        if (snaps[s] < 0) stress_ok = 0;
        /* Modify some files */
        for (int i = 0; i < 10; i++) {
            char data[64];
            snprintf(data, sizeof(data), "File%d_v%d", i, s + 1);
            snapshot_write(&sfs, 1000 + i, data, strlen(data));
        }
    }
    /* Verify snapshots have correct content */
    len = snapshot_read(&sfs, snaps[2], 1005, buf, sizeof(buf));
    buf[len] = '\\0';
    stress_ok = stress_ok && (strcmp(buf, "File5_v2") == 0);
    if (stress_ok) {
        printf("Test 8 (stress 500 ops): PASS\\n");
        passed++;
    } else {
        printf("Test 8 (stress 500 ops): FAIL\\n");
    }

    /* Test 9: Rollback restores multiple files correctly */
    snapshot_init(&sfs);
    snapshot_write(&sfs, 200, "File200_orig", 12);
    snapshot_write(&sfs, 201, "File201_orig", 12);
    snap1 = snapshot_create(&sfs, "baseline");
    snapshot_write(&sfs, 200, "File200_mod", 11);
    snapshot_write(&sfs, 201, "File201_mod", 11);
    snapshot_write(&sfs, 202, "File202_new", 11);  /* New file after snapshot */
    snapshot_rollback(&sfs, snap1);
    /* After rollback: 200 and 201 should be restored, 202 should not exist */
    int rollback_ok = 1;
    len = snapshot_read(&sfs, -1, 200, buf, sizeof(buf));
    buf[len] = '\\0';
    rollback_ok = rollback_ok && (strcmp(buf, "File200_orig") == 0);
    len = snapshot_read(&sfs, -1, 201, buf, sizeof(buf));
    buf[len] = '\\0';
    rollback_ok = rollback_ok && (strcmp(buf, "File201_orig") == 0);
    /* 202 should not exist after rollback (was created after snapshot) */
    len = snapshot_read(&sfs, -1, 202, buf, sizeof(buf));
    rollback_ok = rollback_ok && (len < 0);
    if (rollback_ok) {
        printf("Test 9 (rollback correctness): PASS\\n");
        passed++;
    } else {
        printf("Test 9 (rollback correctness): FAIL\\n");
    }

    /* Test 10: Snapshot isolation - modifications don't affect snapshots */
    snapshot_init(&sfs);
    snapshot_write(&sfs, 300, "initial", 7);
    snap1 = snapshot_create(&sfs, "s1");
    /* Heavy modifications */
    for (int i = 0; i < 50; i++) {
        char data[64];
        snprintf(data, sizeof(data), "mod%d", i);
        snapshot_write(&sfs, 300, data, strlen(data));
    }
    /* Snapshot should still have original */
    len = snapshot_read(&sfs, snap1, 300, buf, sizeof(buf));
    buf[len] = '\\0';
    if (strcmp(buf, "initial") == 0) {
        printf("Test 10 (snapshot isolation): PASS\\n");
        passed++;
    } else {
        printf("Test 10 (snapshot isolation): FAIL\\n");
    }

    /* Test 11: Remove snapshot frees resources */
    snapshot_init(&sfs);
    snapshot_write(&sfs, 400, "data", 4);
    snap1 = snapshot_create(&sfs, "to_delete");
    snap2 = snapshot_create(&sfs, "to_keep");
    snapshot_remove(&sfs, snap1);
    int remove_ok = (snapshot_count(&sfs) == 1);
    /* snap2 should still be accessible */
    len = snapshot_read(&sfs, snap2, 400, buf, sizeof(buf));
    remove_ok = remove_ok && (len == 4);
    /* snap1 should fail */
    len = snapshot_read(&sfs, snap1, 400, buf, sizeof(buf));
    remove_ok = remove_ok && (len < 0);
    if (remove_ok) {
        printf("Test 11 (snapshot remove): PASS\\n");
        passed++;
    } else {
        printf("Test 11 (snapshot remove): FAIL\\n");
    }

    /* Test 12: Delete file then rollback restores it */
    snapshot_init(&sfs);
    snapshot_write(&sfs, 500, "to_delete", 9);
    snap1 = snapshot_create(&sfs, "before_delete");
    snapshot_delete(&sfs, 500);
    /* File should not exist in current */
    len = snapshot_read(&sfs, -1, 500, buf, sizeof(buf));
    int delete_ok = (len < 0);
    /* Rollback should restore it */
    snapshot_rollback(&sfs, snap1);
    len = snapshot_read(&sfs, -1, 500, buf, sizeof(buf));
    buf[len] = '\\0';
    delete_ok = delete_ok && (strcmp(buf, "to_delete") == 0);
    if (delete_ok) {
        printf("Test 12 (delete+rollback): PASS\\n");
        passed++;
    } else {
        printf("Test 12 (delete+rollback): FAIL\\n");
    }

    printf("Score: %d/12\\n", passed);
    /* Performance test */
    struct timespec perf_ts_start, perf_ts_end;
        clock_gettime(CLOCK_MONOTONIC, &perf_ts_start);
    for (int perf_iter = 0; perf_iter < 10000; perf_iter++) {
        snapshot_init(&sfs);
        snapshot_write(&sfs, 100, "File A v1", 9);
        snapshot_create(&sfs, "baseline");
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
