#!/usr/bin/env python3
"""
Evaluation script for: RAID Snapshot Support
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
    """Parse PERF_TIME from output."""
    match = re.search(r'PERF_TIME:\s*([\d.]+)', output)
    if match:
        return float(match.group(1))
    return float('inf')


TEST_HARNESS = '''
#include <stdio.h>
#include <stdint.h>
#include <stdbool.h>
#include <string.h>
#include <time.h>

#define BLOCK_SIZE 8
#define NUM_BLOCKS 10
#define MAX_SNAPSHOTS 4
#define MAX_COW_BLOCKS 32

typedef struct {
    int block_id;
    uint8_t data[BLOCK_SIZE];
} COWBlock;

typedef struct {
    int id;
    bool active;
    int cow_count;
    COWBlock cow_blocks[MAX_COW_BLOCKS];
} Snapshot;

typedef struct {
    uint8_t blocks[NUM_BLOCKS][BLOCK_SIZE];
    Snapshot snapshots[MAX_SNAPSHOTS];
    int snapshot_count;
    int next_snap_id;
} SnapshotRAID;

__STUDENT_CODE__

int main() {
    SnapshotRAID array;
    uint8_t data[BLOCK_SIZE];
    uint8_t output[BLOCK_SIZE];
    int passed = 0;

    /* Test 1: Create snapshot */
    snap_init(&array);
    int snap_id = snap_create(&array);

    if (snap_id >= 0 && array.snapshot_count == 1) {
        printf("Test 1 (create snapshot): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (create snapshot): FAIL\\n");
    }

    /* Test 2: COW on write after snapshot */
    snap_init(&array);
    memset(array.blocks[0], 0xAA, BLOCK_SIZE);
    snap_id = snap_create(&array);

    memset(data, 0xBB, BLOCK_SIZE);
    snap_write(&array, 0, data);

    if (snap_cow_count(&array, snap_id) == 1) {
        printf("Test 2 (COW on write): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (COW on write): FAIL\\n");
    }

    /* Test 3: Read from snapshot returns old data */
    snap_read_snapshot(&array, snap_id, 0, output);
    uint8_t expected[BLOCK_SIZE];
    memset(expected, 0xAA, BLOCK_SIZE);

    if (memcmp(output, expected, BLOCK_SIZE) == 0) {
        printf("Test 3 (snapshot read): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (snapshot read): FAIL\\n");
    }

    /* Test 4: Current read returns new data */
    snap_read(&array, 0, output);
    memset(expected, 0xBB, BLOCK_SIZE);

    if (memcmp(output, expected, BLOCK_SIZE) == 0) {
        printf("Test 4 (current read): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (current read): FAIL\\n");
    }

    /* Test 5: Multiple snapshots maintain separate COW */
    snap_init(&array);
    memset(array.blocks[0], 0x11, BLOCK_SIZE);
    memset(array.blocks[1], 0x22, BLOCK_SIZE);
    int snap1 = snap_create(&array);

    memset(data, 0x33, BLOCK_SIZE);
    snap_write(&array, 0, data);

    int snap2 = snap_create(&array);

    memset(data, 0x44, BLOCK_SIZE);
    snap_write(&array, 1, data);

    /* snap1 should have old value for block 0 */
    snap_read_snapshot(&array, snap1, 0, output);
    memset(expected, 0x11, BLOCK_SIZE);
    bool snap1_correct = (memcmp(output, expected, BLOCK_SIZE) == 0);

    /* snap2 should have 0x33 for block 0 (written after snap1, before snap2) */
    snap_read_snapshot(&array, snap2, 0, output);
    memset(expected, 0x33, BLOCK_SIZE);
    bool snap2_correct = (memcmp(output, expected, BLOCK_SIZE) == 0);

    if (snap1_correct && snap2_correct) {
        printf("Test 5 (multiple snapshots): PASS\\n");
        passed++;
    } else {
        printf("Test 5 (multiple snapshots): FAIL\\n");
    }

    /* Test 6: Multiple writes to same block only one COW */
    snap_init(&array);
    memset(array.blocks[2], 0x55, BLOCK_SIZE);
    int snap3 = snap_create(&array);

    for (int i = 0; i < 5; i++) {
        memset(data, 0x60 + i, BLOCK_SIZE);
        snap_write(&array, 2, data);
    }

    if (snap_cow_count(&array, snap3) == 1) {
        printf("Test 6 (single COW per block): PASS\\n");
        passed++;
    } else {
        printf("Test 6 (single COW per block): FAIL (cow=%d)\\n",
               snap_cow_count(&array, snap3));
    }

    /* Test 7: Read unmodified block from snapshot */
    snap_init(&array);
    memset(array.blocks[5], 0x77, BLOCK_SIZE);
    memset(array.blocks[6], 0x88, BLOCK_SIZE);
    int snap4 = snap_create(&array);

    /* Only modify block 5 */
    memset(data, 0x99, BLOCK_SIZE);
    snap_write(&array, 5, data);

    /* Read unmodified block 6 from snapshot should return current value */
    snap_read_snapshot(&array, snap4, 6, output);
    memset(expected, 0x88, BLOCK_SIZE);

    if (memcmp(output, expected, BLOCK_SIZE) == 0) {
        printf("Test 7 (unmodified block read): PASS\\n");
        passed++;
    } else {
        printf("Test 7 (unmodified block read): FAIL\\n");
    }

    /* Test 8: Stress test - many writes with snapshot */
    snap_init(&array);
    for (int i = 0; i < NUM_BLOCKS; i++) {
        memset(array.blocks[i], i, BLOCK_SIZE);
    }
    int stress_snap = snap_create(&array);

    /* Write to all blocks after snapshot */
    for (int i = 0; i < NUM_BLOCKS; i++) {
        memset(data, i + 0x80, BLOCK_SIZE);
        snap_write(&array, i, data);
    }

    /* Verify snapshot has original values */
    bool stress_ok = true;
    for (int i = 0; i < NUM_BLOCKS; i++) {
        snap_read_snapshot(&array, stress_snap, i, output);
        memset(expected, i, BLOCK_SIZE);
        if (memcmp(output, expected, BLOCK_SIZE) != 0) {
            stress_ok = false;
            break;
        }
    }

    if (stress_ok) {
        printf("Test 8 (stress all blocks): PASS\\n");
        passed++;
    } else {
        printf("Test 8 (stress all blocks): FAIL\\n");
    }

    /* Test 9: Max snapshots limit */
    snap_init(&array);
    bool max_snap_ok = true;
    for (int i = 0; i < MAX_SNAPSHOTS; i++) {
        int sid = snap_create(&array);
        if (sid < 0) {
            max_snap_ok = false;
            break;
        }
    }

    /* One more should fail */
    int extra_snap = snap_create(&array);
    if (extra_snap >= 0) {
        max_snap_ok = false;  /* Should have failed */
    }

    if (max_snap_ok) {
        printf("Test 9 (max snapshots): PASS\\n");
        passed++;
    } else {
        printf("Test 9 (max snapshots): FAIL\\n");
    }

    /* Test 10: Snapshot chain - 3 snapshots with different data */
    snap_init(&array);
    memset(array.blocks[0], 0x10, BLOCK_SIZE);
    int chain1 = snap_create(&array);

    memset(data, 0x20, BLOCK_SIZE);
    snap_write(&array, 0, data);
    int chain2 = snap_create(&array);

    memset(data, 0x30, BLOCK_SIZE);
    snap_write(&array, 0, data);
    int chain3 = snap_create(&array);

    memset(data, 0x40, BLOCK_SIZE);
    snap_write(&array, 0, data);

    /* Verify each snapshot */
    bool chain_ok = true;

    snap_read_snapshot(&array, chain1, 0, output);
    if (output[0] != 0x10) chain_ok = false;

    snap_read_snapshot(&array, chain2, 0, output);
    if (output[0] != 0x20) chain_ok = false;

    snap_read_snapshot(&array, chain3, 0, output);
    if (output[0] != 0x30) chain_ok = false;

    snap_read(&array, 0, output);
    if (output[0] != 0x40) chain_ok = false;

    if (chain_ok) {
        printf("Test 10 (snapshot chain): PASS\\n");
        passed++;
    } else {
        printf("Test 10 (snapshot chain): FAIL\\n");
    }

    /* Test 11: COW only happens once per block per snapshot */
    snap_init(&array);
    memset(array.blocks[3], 0xAA, BLOCK_SIZE);
    int cow_snap = snap_create(&array);

    /* Write multiple times to same block */
    for (int i = 0; i < 10; i++) {
        memset(data, 0xB0 + i, BLOCK_SIZE);
        snap_write(&array, 3, data);
    }

    /* Should still only have 1 COW block */
    if (snap_cow_count(&array, cow_snap) == 1) {
        printf("Test 11 (single COW per block): PASS\\n");
        passed++;
    } else {
        printf("Test 11 (single COW per block): FAIL\\n");
    }

    /* Test 12: Read from snapshot preserves original despite many current writes */
    snap_init(&array);
    memset(array.blocks[7], 0x55, BLOCK_SIZE);
    int preserve_snap = snap_create(&array);

    /* Heavy writes to same block */
    for (int i = 0; i < 100; i++) {
        memset(data, i, BLOCK_SIZE);
        snap_write(&array, 7, data);
    }

    /* Snapshot should still have original */
    snap_read_snapshot(&array, preserve_snap, 7, output);
    memset(expected, 0x55, BLOCK_SIZE);

    if (memcmp(output, expected, BLOCK_SIZE) == 0) {
        printf("Test 12 (preserve through heavy writes): PASS\\n");
        passed++;
    } else {
        printf("Test 12 (preserve through heavy writes): FAIL\\n");
    }

    printf("Score: %d/12\\n", passed);

    /* Performance test */
    struct timespec perf_ts_start, perf_ts_end;
        clock_gettime(CLOCK_MONOTONIC, &perf_ts_start);
    for (int perf_iter = 0; perf_iter < 10000; perf_iter++) {
        SnapshotRAID perf_array;
        uint8_t perf_data[BLOCK_SIZE];
        uint8_t perf_output[BLOCK_SIZE];
        snap_init(&perf_array);
        snap_create(&perf_array);
        for (int i = 0; i < NUM_BLOCKS; i++) {
            memset(perf_data, i, BLOCK_SIZE);
            snap_write(&perf_array, i, perf_data);
        }
        for (int i = 0; i < NUM_BLOCKS; i++) {
            snap_read(&perf_array, i, perf_output);
        }
    }
    clock_gettime(CLOCK_MONOTONIC, &perf_ts_end);
    double perf_time = (perf_ts_end.tv_sec - perf_ts_start.tv_sec) + (perf_ts_end.tv_nsec - perf_ts_start.tv_nsec) / 1e9;
    printf("PERF_TIME: %f\\n", perf_time);

    return passed == 12 ? 0 : 1;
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
    """Compile and run C code, return (success, output, error)."""
    src_file = os.path.join(tmpdir, f'solution{suffix}.c')
    exe_file = os.path.join(tmpdir, f'solution{suffix}')

    full_code = TEST_HARNESS.replace('__STUDENT_CODE__', code)

    with open(src_file, 'w') as f:
        f.write(full_code)

    try:
        compile_result = subprocess.run(
            ['gcc', '-O2', '-o', exe_file, src_file, '-lm'],
            capture_output=True,
            text=True,
            timeout=30
        )
        if compile_result.returncode != 0:
            return (False, None, compile_result.stderr)
    except subprocess.TimeoutExpired:
        return (False, None, "Compilation timed out")

    try:
        run_result = subprocess.run(
            [exe_file],
            capture_output=True,
            text=True,
            timeout=60
        )
        return (True, run_result.stdout, None)
    except subprocess.TimeoutExpired:
        return (False, None, "Execution timed out")
    except Exception as e:
        return (False, None, str(e))


def evaluate_llm_response(response: Response_structure) -> tuple:
    """Evaluate the student's C code implementation with performance comparison."""
    response_str = response.code
    student_code = extract_c_code(response_str)

    with tempfile.TemporaryDirectory() as tmpdir:
        # Run reference code first
        ref_code = get_reference_code()
        ref_success, ref_output, ref_error = run_code(ref_code, tmpdir, "_ref")
        ref_time = parse_perf_time(ref_output) if ref_success else float('inf')

        # Run student code
        student_success, student_output, student_error = run_code(student_code, tmpdir, "_student")

        if not student_success:
            _result = {
                "score": 0.0,
                "compiled": False,
                "error": student_error
            }
            return (False, _result, 0.0, None)

        # Parse correctness score
        score_match = re.search(r'Score:\s*(\d+)/(\d+)', student_output)
        if not score_match:
            _result = {
                "score": 0.0,
                "compiled": True,
                "error": "Could not parse score from output",
                "output": student_output
            }
            return (False, _result, 0.0, None)

        passed = int(score_match.group(1))
        total = int(score_match.group(2))
        correctness_score = passed / total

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

        _result = {
            "score": final_score,
            "correctness_score": correctness_score,
            "performance_score": perf_score,
            "passed": passed,
            "total": total,
            "compiled": True,
            "output": student_output,
            "student_time": student_time,
            "ref_time": ref_time,
            "time_ratio": student_time / ref_time if ref_time > 0 else float('inf')
        }

        _passed = final_score >= 0.5

        return (_passed, _result, final_score, None)



if __name__ == "__main__":
    # Simple test
    test_response = Response_structure(code="test")
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")
