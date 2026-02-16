#!/usr/bin/env python3
"""
Evaluation script for: New Feature Development Question 1: Snapshot Support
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
#include <stdint.h>
#include <stdbool.h>
#include <string.h>
#include <time.h>

#define MAX_SNAPSHOTS 8
#define MAX_FILES 32
#define MAX_SEGMENTS 16
#define MAX_NAME_LEN 31

typedef struct {
    char name[MAX_NAME_LEN + 1];
    int32_t segment;
    int32_t version;
    bool valid;
} FileEntry;

typedef struct {
    char name[MAX_NAME_LEN + 1];
    FileEntry files[MAX_FILES];
    uint32_t protected_segments;
    bool valid;
} Snapshot;

typedef struct {
    FileEntry current_files[MAX_FILES];
    Snapshot snapshots[MAX_SNAPSHOTS];
    int num_snapshots;
    int current_segment;
} LFSSnapshot;
'''

TEST_HARNESS = '''
int main(){
    int passed = 0;
    LFSSnapshot lfs;

/* Test 1: Create snapshot and read old version */
    lfs_snap_init(&lfs);
    lfs_snap_write(&lfs, "file1.txt", 100);
    lfs_snap_create(&lfs, "snap1");
    lfs_snap_write(&lfs, "file1.txt", 200);
    if (lfs_snap_read(&lfs, "file1.txt", NULL) == 200 &&
        lfs_snap_read(&lfs, "file1.txt", "snap1") == 100) {
        printf("Test 1 (snapshot read): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (snapshot read): FAIL\\n");
    }

    /* Test 2: Multiple snapshots */
    lfs_snap_init(&lfs);
    lfs_snap_write(&lfs, "doc.txt", 1);
    lfs_snap_create(&lfs, "v1");
    lfs_snap_write(&lfs, "doc.txt", 2);
    lfs_snap_create(&lfs, "v2");
    lfs_snap_write(&lfs, "doc.txt", 3);
    if (lfs_snap_read(&lfs, "doc.txt", "v1") == 1 &&
        lfs_snap_read(&lfs, "doc.txt", "v2") == 2 &&
        lfs_snap_read(&lfs, "doc.txt", NULL) == 3) {
        printf("Test 2 (multiple snapshots): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (multiple snapshots): FAIL\\n");
    }

    /* Test 3: Duplicate snapshot name rejected */
    lfs_snap_init(&lfs);
    if (lfs_snap_create(&lfs, "dup") == true &&
        lfs_snap_create(&lfs, "dup") == false) {
        printf("Test 3 (duplicate rejected): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (duplicate rejected): FAIL\\n");
    }

    /* Test 4: Delete snapshot */
    lfs_snap_init(&lfs);
    lfs_snap_create(&lfs, "temp");
    if (lfs_snap_count(&lfs) == 1 &&
        lfs_snap_delete(&lfs, "temp") == true &&
        lfs_snap_count(&lfs) == 0) {
        printf("Test 4 (delete snapshot): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (delete snapshot): FAIL\\n");
    }

    /* Test 5: Protected segments tracking */
    lfs_snap_init(&lfs);
    int seg = lfs_snap_write(&lfs, "data.txt", 42);
    lfs_snap_create(&lfs, "snap");
    uint32_t prot = lfs_snap_get_protected(&lfs);
    if (prot & (1 << seg)) {
        printf("Test 5 (protected segments): PASS\\n");
        passed++;
    } else {
        printf("Test 5 (protected segments): FAIL\\n");
    }

    /* Test 6: Non-existent snapshot read */
    if (lfs_snap_read(&lfs, "data.txt", "nonexistent") == -1) {
        printf("Test 6 (nonexistent snapshot): PASS\\n");
        passed++;
    } else {
        printf("Test 6 (nonexistent snapshot): FAIL\\n");
    }

    /* Test 7: Maximum snapshots boundary */
    lfs_snap_init(&lfs);
    bool max_test_pass = true;
    for (int i = 0; i < MAX_SNAPSHOTS; i++) {
        char snapname[32];
        sprintf(snapname, "snap%d", i);
        if (!lfs_snap_create(&lfs, snapname)) {
            max_test_pass = false;
        }
    }
    /* One more should fail */
    if (lfs_snap_create(&lfs, "overflow") != false) {
        max_test_pass = false;
    }
    if (max_test_pass && lfs_snap_count(&lfs) == MAX_SNAPSHOTS) {
        printf("Test 7 (max snapshots boundary): PASS\\n");
        passed++;
    } else {
        printf("Test 7 (max snapshots boundary): FAIL\\n");
    }

    /* Test 8: Read non-existent file returns -1 */
    lfs_snap_init(&lfs);
    lfs_snap_create(&lfs, "empty_snap");
    if (lfs_snap_read(&lfs, "nofile.txt", NULL) == -1 &&
        lfs_snap_read(&lfs, "nofile.txt", "empty_snap") == -1) {
        printf("Test 8 (non-existent file read): PASS\\n");
        passed++;
    } else {
        printf("Test 8 (non-existent file read): FAIL\\n");
    }

    /* Test 9: Delete non-existent snapshot returns false */
    lfs_snap_init(&lfs);
    if (lfs_snap_delete(&lfs, "nonexistent") == false) {
        printf("Test 9 (delete non-existent): PASS\\n");
        passed++;
    } else {
        printf("Test 9 (delete non-existent): FAIL\\n");
    }

    /* Test 10: Stress test - 500 file operations with snapshots */
    lfs_snap_init(&lfs);
    bool stress_pass = true;
    for (int i = 0; i < 500; i++) {
        char fname[32];
        sprintf(fname, "file%d.txt", i % MAX_FILES);
        lfs_snap_write(&lfs, fname, i * 10);
        if (i % 100 == 99) {
            char snapname[32];
            sprintf(snapname, "snap%d", i / 100);
            if (lfs.num_snapshots < MAX_SNAPSHOTS) {
                lfs_snap_create(&lfs, snapname);
            }
        }
    }
    /* Verify we can still read from snapshots after stress */
    if (lfs_snap_read(&lfs, "file0.txt", NULL) >= 0) {
        printf("Test 10 (stress 500 ops): PASS\\n");
        passed++;
    } else {
        printf("Test 10 (stress 500 ops): FAIL\\n");
    }

    /* Test 11: Segment cleanup interaction - protected segments persist through operations */
    lfs_snap_init(&lfs);
    lfs_snap_write(&lfs, "protected.txt", 777);
    int prot_seg = lfs.current_segment == 0 ? MAX_SEGMENTS - 1 : lfs.current_segment - 1;
    lfs_snap_create(&lfs, "prot_snap");
    /* Overwrite file multiple times to use more segments */
    for (int i = 0; i < MAX_SEGMENTS * 2; i++) {
        lfs_snap_write(&lfs, "protected.txt", i + 1000);
    }
    /* Original snapshot value should still be readable */
    if (lfs_snap_read(&lfs, "protected.txt", "prot_snap") == 777) {
        printf("Test 11 (segment protection): PASS\\n");
        passed++;
    } else {
        printf("Test 11 (segment protection): FAIL\\n");
    }

    /* Test 12: Complex snapshot chain with deletes */
    lfs_snap_init(&lfs);
    lfs_snap_write(&lfs, "chain.txt", 1);
    lfs_snap_create(&lfs, "v1");
    lfs_snap_write(&lfs, "chain.txt", 2);
    lfs_snap_create(&lfs, "v2");
    lfs_snap_write(&lfs, "chain.txt", 3);
    lfs_snap_create(&lfs, "v3");
    lfs_snap_delete(&lfs, "v2");  /* Delete middle snapshot */
    /* v1 and v3 should still work, v2 should fail */
    bool chain_pass = (lfs_snap_read(&lfs, "chain.txt", "v1") == 1 &&
                       lfs_snap_read(&lfs, "chain.txt", "v2") == -1 &&
                       lfs_snap_read(&lfs, "chain.txt", "v3") == 3);
    if (chain_pass) {
        printf("Test 12 (snapshot chain delete): PASS\\n");
        passed++;
    } else {
        printf("Test 12 (snapshot chain delete): FAIL\\n");
    }

    /* Test 13: Protected segment bitmap correctness after multiple snapshots */
    lfs_snap_init(&lfs);
    uint32_t expected_prot = 0;
    for (int i = 0; i < 5; i++) {
        char fname[32], snapname[32];
        sprintf(fname, "multi%d.txt", i);
        int seg = lfs_snap_write(&lfs, fname, i * 100);
        expected_prot |= (1 << seg);
        sprintf(snapname, "multi_snap%d", i);
        lfs_snap_create(&lfs, snapname);
    }
    uint32_t actual_prot = lfs_snap_get_protected(&lfs);
    if ((actual_prot & expected_prot) == expected_prot) {
        printf("Test 13 (multi-snapshot protection): PASS\\n");
        passed++;
    } else {
        printf("Test 13 (multi-snapshot protection): FAIL\\n");
    }

    /* Test 14: Snapshot count consistency through create/delete cycles */
    lfs_snap_init(&lfs);
    bool count_pass = true;
    for (int i = 0; i < 3; i++) {
        for (int j = 0; j < MAX_SNAPSHOTS; j++) {
            char sname[32];
            sprintf(sname, "cycle%d_%d", i, j);
            lfs_snap_create(&lfs, sname);
        }
        if (lfs_snap_count(&lfs) != MAX_SNAPSHOTS) count_pass = false;
        for (int j = 0; j < MAX_SNAPSHOTS; j++) {
            char sname[32];
            sprintf(sname, "cycle%d_%d", i, j);
            lfs_snap_delete(&lfs, sname);
        }
        if (lfs_snap_count(&lfs) != 0) count_pass = false;
    }
    if (count_pass) {
        printf("Test 14 (create/delete cycles): PASS\\n");
        passed++;
    } else {
        printf("Test 14 (create/delete cycles): FAIL\\n");
    }

    printf("Score: %d/14\\n", passed);

    /* Performance test */
    struct timespec perf_ts_start, perf_ts_end;
        clock_gettime(CLOCK_MONOTONIC, &perf_ts_start);
    for (int iter = 0; iter < 5000; iter++) {
        lfs_snap_init(&lfs);
        lfs_snap_write(&lfs, "perf.txt", iter);
        lfs_snap_create(&lfs, "perfsnap");
        lfs_snap_write(&lfs, "perf.txt", iter + 1);
        lfs_snap_read(&lfs, "perf.txt", "perfsnap");
        lfs_snap_delete(&lfs, "perfsnap");
    }
    clock_gettime(CLOCK_MONOTONIC, &perf_ts_end);
    double perf_time = (perf_ts_end.tv_sec - perf_ts_start.tv_sec) + (perf_ts_end.tv_nsec - perf_ts_start.tv_nsec) / 1e9;
    printf("PERF_TIME: %f\\n", perf_time);

    return passed >= 10 ? 0 : 1;  /* Need 10/14 (71%) to pass */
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


def run_code_and_get_results(code: str):
    """Compile and run C code, return output and success status."""
    full_code = HEADER_CODE + '\n' + code + '\n' + TEST_HARNESS

    with tempfile.TemporaryDirectory() as tmpdir:
        src_file = os.path.join(tmpdir, 'solution.c')
        exe_file = os.path.join(tmpdir, 'solution')

        with open(src_file, 'w') as f:
            f.write(full_code)

        compile_result = subprocess.run(
            ['gcc', '-o', exe_file, src_file, '-lm', '-O2'],
            capture_output=True, text=True, timeout=30
        )

        if compile_result.returncode != 0:
            return None, None, compile_result.stderr

        try:
            run_result = subprocess.run(
                [exe_file], capture_output=True, text=True, timeout=60
            )
            return run_result.stdout, run_result.returncode, None
        except subprocess.TimeoutExpired:
            return None, None, "Timeout"
        except Exception as e:
            return None, None, str(e)


def evaluate_llm_response(response: Response_structure) -> tuple:
    response_str = response.code

    """Evaluate the student's C code implementation."""
    student_code = extract_c_code(response_str)

    # Run reference code first to get baseline performance
    ref_code = get_reference_code()
    ref_output, ref_rc, ref_err = run_code_and_get_results(ref_code)
    ref_time = parse_perf_time(ref_output) if ref_output else float('inf')

    # Run student code
    student_output, student_rc, student_err = run_code_and_get_results(student_code)

    if student_output is None:
        result_score = 0.0
        passed = result_score >= 0.5
        return (passed, {"score": result_score, "error": student_err}, result_score, None)

    # Parse correctness score
    score_match = re.search(r'Score:\s*(\d+)/(\d+)', student_output)
    if score_match:
        passed_tests = int(score_match.group(1))
        total_tests = int(score_match.group(2))
        correctness_score = passed_tests / total_tests
    else:
        correctness_score = 0.0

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
    result_score = 0.7 * correctness_score + 0.3 * perf_score
    passed = result_score >= 0.5

    return (passed, {
        "score": result_score,
        "correctness_score": correctness_score,
        "perf_score": perf_score,
        "student_time": student_time,
        "ref_time": ref_time,
        "ratio": student_time / ref_time if ref_time > 0 else float('inf')
    }, result_score, None)


if __name__ == "__main__":
    # Simple test
    test_response = Response_structure(code="test code")
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")
