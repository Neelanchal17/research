#!/usr/bin/env python3
"""
Evaluation script for: RAID-1 Mirrored Write Operations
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
#include <stdlib.h>
#include <string.h>
#include <stdbool.h>
#include <stdint.h>
#include <stddef.h>
#include <time.h>

#define MAX_MIRRORS 4
#define MAX_BLOCKS 1000

typedef struct {
    int num_mirrors;
    int disk_size;
    uint8_t disks[MAX_MIRRORS][MAX_BLOCKS][64];
    bool disk_failed[MAX_MIRRORS];
    bool block_written[MAX_MIRRORS][MAX_BLOCKS];
} RAID1Mirror;

typedef struct {
    bool success;
    int mirrors_written[MAX_MIRRORS];
    int num_mirrors_written;
} WriteResult;

typedef struct {
    int num_mirrors;
    int failed_disks[MAX_MIRRORS];
    int num_failed;
    int healthy_disks[MAX_MIRRORS];
    int num_healthy;
} RAID1Status;

/* Student implementation */
__STUDENT_CODE__

int main() {
    RAID1Mirror raid;
    int passed = 0;
    
    /* Test 1: Write to both mirrors */
    raid1_init(&raid, 2, 100);
    uint8_t test_data[] = "test data";
    WriteResult result = raid1_write(&raid, 0, test_data, sizeof(test_data));
    if (result.success && result.num_mirrors_written == 2) {
        printf("Test 1 (write to both mirrors): PASS");
        passed++;
    } else {
        printf("Test 1 (write to both mirrors): FAIL");
    }
    
    /* Test 2: Read from mirror */
    uint8_t *data = raid1_read(&raid, 0, -1);
    if (data != NULL && memcmp(data, test_data, sizeof(test_data)) == 0) {
        printf("Test 2 (read from mirror): PASS");
        passed++;
    } else {
        printf("Test 2 (read from mirror): FAIL");
    }
    
    /* Test 3: Write survives single disk failure */
    raid1_mark_disk_failed(&raid, 0);
    uint8_t new_data[] = "after failure";
    result = raid1_write(&raid, 1, new_data, sizeof(new_data));
    bool found_mirror_1 = false;
    for (int i = 0; i < result.num_mirrors_written; i++) {
        if (result.mirrors_written[i] == 1) found_mirror_1 = true;
    }
    if (result.success && found_mirror_1) {
        printf("Test 3 (write after failure): PASS");
        passed++;
    } else {
        printf("Test 3 (write after failure): FAIL");
    }
    
    /* Test 4: Read from surviving mirror */
    data = raid1_read(&raid, 1, -1);
    if (data != NULL && memcmp(data, new_data, sizeof(new_data)) == 0) {
        printf("Test 4 (read from surviving mirror): PASS");
        passed++;
    } else {
        printf("Test 4 (read from surviving mirror): FAIL");
    }
    
    /* Test 5: Read old data from surviving mirror */
    data = raid1_read(&raid, 0, -1);
    if (data != NULL && memcmp(data, test_data, sizeof(test_data)) == 0) {
        printf("Test 5 (read old data): PASS");
        passed++;
    } else {
        printf("Test 5 (read old data): FAIL");
    }
    
    /* Test 6: Status reporting */
    RAID1Status status = raid1_get_status(&raid);
    bool disk0_failed = false, disk1_healthy = false;
    for (int i = 0; i < status.num_failed; i++) {
        if (status.failed_disks[i] == 0) disk0_failed = true;
    }
    for (int i = 0; i < status.num_healthy; i++) {
        if (status.healthy_disks[i] == 1) disk1_healthy = true;
    }
    if (disk0_failed && disk1_healthy) {
        printf("Test 6 (status reporting): PASS");
        passed++;
    } else {
        printf("Test 6 (status reporting): FAIL");
    }
    
    /* Test 7: All mirrors fail - write should fail */
    raid1_init(&raid, 2, 100);
    raid1_mark_disk_failed(&raid, 0);
    raid1_mark_disk_failed(&raid, 1);
    result = raid1_write(&raid, 0, test_data, sizeof(test_data));
    if (!result.success && result.num_mirrors_written == 0) {
        printf("Test 7 (all mirrors failed write): PASS");
        passed++;
    } else {
        printf("Test 7 (all mirrors failed write): FAIL");
    }

    /* Test 8: Read from completely failed array returns NULL */
    data = raid1_read(&raid, 0, -1);
    if (data == NULL) {
        printf("Test 8 (read all failed): PASS");
        passed++;
    } else {
        printf("Test 8 (read all failed): FAIL");
    }

    /* Test 9: Four-way mirror with two failures */
    RAID1Mirror raid4;
    raid1_init(&raid4, 4, 100);
    uint8_t four_data[] = "four mirror test";
    result = raid1_write(&raid4, 0, four_data, sizeof(four_data));
    if (result.success && result.num_mirrors_written == 4) {
        raid1_mark_disk_failed(&raid4, 0);
        raid1_mark_disk_failed(&raid4, 2);
        data = raid1_read(&raid4, 0, -1);
        if (data != NULL && memcmp(data, four_data, sizeof(four_data)) == 0) {
            printf("Test 9 (4-way mirror 2 failures): PASS");
            passed++;
        } else {
            printf("Test 9 (4-way mirror 2 failures): FAIL");
        }
    } else {
        printf("Test 9 (4-way mirror 2 failures): FAIL");
    }

    /* Test 10: Stress test - 500 sequential writes with verification */
    RAID1Mirror stress_raid;
    raid1_init(&stress_raid, 4, MAX_BLOCKS);
    bool stress_passed = true;
    for (int b = 0; b < 500; b++) {
        uint8_t stress_data[64];
        for (int i = 0; i < 64; i++) stress_data[i] = (b + i) & 0xFF;
        result = raid1_write(&stress_raid, b, stress_data, 64);
        if (!result.success || result.num_mirrors_written != 4) {
            stress_passed = false;
            break;
        }
    }
    /* Verify random samples */
    if (stress_passed) {
        for (int b = 0; b < 500; b += 50) {
            data = raid1_read(&stress_raid, b, -1);
            if (data == NULL || data[0] != (b & 0xFF)) {
                stress_passed = false;
                break;
            }
        }
    }
    if (stress_passed) {
        printf("Test 10 (stress 500 writes): PASS");
        passed++;
    } else {
        printf("Test 10 (stress 500 writes): FAIL");
    }

    /* Test 11: Degraded mode with heavy I/O - 100 writes after disk failure */
    raid1_init(&stress_raid, 4, MAX_BLOCKS);
    raid1_mark_disk_failed(&stress_raid, 1);
    bool degraded_passed = true;
    for (int b = 0; b < 100; b++) {
        uint8_t deg_data[64];
        memset(deg_data, b + 0x40, 64);
        result = raid1_write(&stress_raid, b, deg_data, 64);
        if (!result.success || result.num_mirrors_written != 3) {
            degraded_passed = false;
            break;
        }
    }
    /* Verify data after heavy degraded writes */
    if (degraded_passed) {
        for (int b = 0; b < 100; b++) {
            data = raid1_read(&stress_raid, b, -1);
            if (data == NULL || data[0] != ((b + 0x40) & 0xFF)) {
                degraded_passed = false;
                break;
            }
        }
    }
    if (degraded_passed) {
        printf("Test 11 (degraded mode 100 I/Os): PASS");
        passed++;
    } else {
        printf("Test 11 (degraded mode 100 I/Os): FAIL");
    }

    /* Test 12: Sequential disk failures with continuous operation */
    raid1_init(&stress_raid, 4, MAX_BLOCKS);
    uint8_t seq_data[64] = {0};
    bool seq_fail_passed = true;

    /* Write with all disks */
    memset(seq_data, 0xAA, 64);
    raid1_write(&stress_raid, 0, seq_data, 64);

    /* Fail disk 0, write more */
    raid1_mark_disk_failed(&stress_raid, 0);
    memset(seq_data, 0xBB, 64);
    result = raid1_write(&stress_raid, 1, seq_data, 64);
    if (result.num_mirrors_written != 3) seq_fail_passed = false;

    /* Fail disk 1, write more */
    raid1_mark_disk_failed(&stress_raid, 1);
    memset(seq_data, 0xCC, 64);
    result = raid1_write(&stress_raid, 2, seq_data, 64);
    if (result.num_mirrors_written != 2) seq_fail_passed = false;

    /* Fail disk 2, should still work with 1 disk */
    raid1_mark_disk_failed(&stress_raid, 2);
    memset(seq_data, 0xDD, 64);
    result = raid1_write(&stress_raid, 3, seq_data, 64);
    if (result.num_mirrors_written != 1) seq_fail_passed = false;

    /* Verify all data still accessible */
    data = raid1_read(&stress_raid, 0, -1);
    if (data == NULL || data[0] != 0xAA) seq_fail_passed = false;
    data = raid1_read(&stress_raid, 1, -1);
    if (data == NULL || data[0] != 0xBB) seq_fail_passed = false;
    data = raid1_read(&stress_raid, 2, -1);
    if (data == NULL || data[0] != 0xCC) seq_fail_passed = false;
    data = raid1_read(&stress_raid, 3, -1);
    if (data == NULL || data[0] != 0xDD) seq_fail_passed = false;

    if (seq_fail_passed) {
        printf("Test 12 (sequential failures): PASS");
        passed++;
    } else {
        printf("Test 12 (sequential failures): FAIL");
    }

    /* Test 13: Preferred mirror selection */
    raid1_init(&stress_raid, 4, MAX_BLOCKS);
    memset(seq_data, 0xEE, 64);
    raid1_write(&stress_raid, 0, seq_data, 64);

    /* Modify only mirror 2's copy to verify preferred selection works */
    stress_raid.disks[2][0][0] = 0xFF;  /* Corrupt one copy */

    /* Read with preferred_mirror = 0, should get 0xEE */
    data = raid1_read(&stress_raid, 0, 0);
    bool pref_passed = (data != NULL && data[0] == 0xEE);

    /* Read with preferred_mirror = 2, should get 0xFF (the modified copy) */
    data = raid1_read(&stress_raid, 0, 2);
    pref_passed = pref_passed && (data != NULL && data[0] == 0xFF);

    if (pref_passed) {
        printf("Test 13 (preferred mirror): PASS");
        passed++;
    } else {
        printf("Test 13 (preferred mirror): FAIL");
    }

    /* Test 14: Boundary conditions - write to last valid block */
    raid1_init(&stress_raid, 2, 100);
    memset(seq_data, 0x99, 64);
    result = raid1_write(&stress_raid, 99, seq_data, 64);  /* Last valid block */
    bool boundary_passed = result.success;

    /* Try invalid block */
    result = raid1_write(&stress_raid, 100, seq_data, 64);  /* Out of bounds */
    boundary_passed = boundary_passed && !result.success;

    result = raid1_write(&stress_raid, -1, seq_data, 64);  /* Negative */
    boundary_passed = boundary_passed && !result.success;

    if (boundary_passed) {
        printf("Test 14 (boundary conditions): PASS");
        passed++;
    } else {
        printf("Test 14 (boundary conditions): FAIL");
    }

    printf("Score: %d/14\\n", passed);

    /* Performance test */
    struct timespec perf_ts_start, perf_ts_end;
        clock_gettime(CLOCK_MONOTONIC, &perf_ts_start);
    for (int perf_iter = 0; perf_iter < 10000; perf_iter++) {
        RAID1Mirror perf_raid;
        raid1_init(&perf_raid, 4, 100);
        uint8_t perf_data[64];
        for (int b = 0; b < 50; b++) {
            memset(perf_data, b, 64);
            raid1_write(&perf_raid, b, perf_data, 64);
        }
        for (int b = 0; b < 50; b++) {
            raid1_read(&perf_raid, b, -1);
        }
    }
    clock_gettime(CLOCK_MONOTONIC, &perf_ts_end);
    double perf_time = (perf_ts_end.tv_sec - perf_ts_start.tv_sec) + (perf_ts_end.tv_nsec - perf_ts_start.tv_nsec) / 1e9;
    printf("PERF_TIME: %f\\n", perf_time);

    return passed == 14 ? 0 : 1;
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
