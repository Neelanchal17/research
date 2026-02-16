#!/usr/bin/env python3
"""
Evaluation script for: RAID-6 Double Parity Support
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

#define NUM_DATA_DISKS 4
#define BLOCK_SIZE 8
#define NUM_STRIPES 10

typedef struct {
    uint8_t data[NUM_DATA_DISKS][NUM_STRIPES][BLOCK_SIZE];
    uint8_t p_parity[NUM_STRIPES][BLOCK_SIZE];
    uint8_t q_parity[NUM_STRIPES][BLOCK_SIZE];
    int failed_disks[2];
    int num_failed;
} RAID6Array;

__STUDENT_CODE__

int main() {
    RAID6Array array;
    int passed = 0;
    uint8_t output[BLOCK_SIZE];

    /* Test 1: Initialize and write data */
    raid6_init(&array);
    uint8_t test_data[BLOCK_SIZE];
    for (int i = 0; i < BLOCK_SIZE; i++) test_data[i] = 0xAB;
    raid6_write(&array, 0, 0, test_data);

    if (memcmp(array.data[0][0], test_data, BLOCK_SIZE) == 0) {
        printf("Test 1 (write): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (write): FAIL\\n");
    }

    /* Test 2: Verify P parity */
    for (int d = 0; d < NUM_DATA_DISKS; d++) {
        for (int i = 0; i < BLOCK_SIZE; i++) {
            array.data[d][1][i] = d * 0x11 + i;
        }
    }
    raid6_compute_p(&array, 1);
    raid6_compute_q(&array, 1);

    if (raid6_verify_stripe(&array, 1)) {
        printf("Test 2 (parity verify): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (parity verify): FAIL\\n");
    }

    /* Test 3: Single disk reconstruction */
    uint8_t original[BLOCK_SIZE];
    memcpy(original, array.data[2][1], BLOCK_SIZE);
    raid6_fail_disk(&array, 2);

    raid6_reconstruct_single(&array, 1, 2, output);
    if (memcmp(output, original, BLOCK_SIZE) == 0) {
        printf("Test 3 (single reconstruct): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (single reconstruct): FAIL\\n");
    }

    /* Test 4: Double disk failure tolerance */
    raid6_init(&array);
    for (int d = 0; d < NUM_DATA_DISKS; d++) {
        for (int i = 0; i < BLOCK_SIZE; i++) {
            array.data[d][0][i] = (d + 1) * 0x10 + i;
        }
    }
    raid6_compute_p(&array, 0);
    raid6_compute_q(&array, 0);

    uint8_t orig0[BLOCK_SIZE], orig1[BLOCK_SIZE];
    memcpy(orig0, array.data[0][0], BLOCK_SIZE);
    memcpy(orig1, array.data[1][0], BLOCK_SIZE);

    raid6_fail_disk(&array, 0);
    raid6_fail_disk(&array, 1);

    uint8_t out0[BLOCK_SIZE], out1[BLOCK_SIZE];
    raid6_reconstruct_double(&array, 0, 0, 1, out0, out1);

    if (memcmp(out0, orig0, BLOCK_SIZE) == 0 &&
        memcmp(out1, orig1, BLOCK_SIZE) == 0) {
        printf("Test 4 (double reconstruct): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (double reconstruct): FAIL\\n");
    }

    /* Test 5: Parity check detects corruption */
    raid6_init(&array);
    for (int d = 0; d < NUM_DATA_DISKS; d++) {
        for (int i = 0; i < BLOCK_SIZE; i++) {
            array.data[d][2][i] = d * 0x11 + i;
        }
    }
    raid6_compute_p(&array, 2);
    raid6_compute_q(&array, 2);

    /* Corrupt a data byte */
    array.data[1][2][0] ^= 0xFF;

    if (!raid6_verify_stripe(&array, 2)) {
        printf("Test 5 (detect corruption): PASS\\n");
        passed++;
    } else {
        printf("Test 5 (detect corruption): FAIL\\n");
    }

    /* Test 6: Double disk failure on adjacent disks */
    raid6_init(&array);
    for (int d = 0; d < NUM_DATA_DISKS; d++) {
        for (int i = 0; i < BLOCK_SIZE; i++) {
            array.data[d][3][i] = (d + 2) * 0x20 + i;
        }
    }
    raid6_compute_p(&array, 3);
    raid6_compute_q(&array, 3);

    uint8_t orig2[BLOCK_SIZE], orig3[BLOCK_SIZE];
    memcpy(orig2, array.data[2][3], BLOCK_SIZE);
    memcpy(orig3, array.data[3][3], BLOCK_SIZE);

    raid6_fail_disk(&array, 2);
    raid6_fail_disk(&array, 3);

    uint8_t out2[BLOCK_SIZE], out3[BLOCK_SIZE];
    raid6_reconstruct_double(&array, 3, 2, 3, out2, out3);

    if (memcmp(out2, orig2, BLOCK_SIZE) == 0 &&
        memcmp(out3, orig3, BLOCK_SIZE) == 0) {
        printf("Test 6 (adjacent disk failures): PASS\\n");
        passed++;
    } else {
        printf("Test 6 (adjacent disk failures): FAIL\\n");
    }

    /* Test 7: Rebuild stripe after single failure and verify */
    raid6_init(&array);
    for (int d = 0; d < NUM_DATA_DISKS; d++) {
        for (int i = 0; i < BLOCK_SIZE; i++) {
            array.data[d][4][i] = (d + 5) * 0x15 + i;
        }
    }
    raid6_compute_p(&array, 4);
    raid6_compute_q(&array, 4);

    uint8_t orig_disk0[BLOCK_SIZE];
    memcpy(orig_disk0, array.data[0][4], BLOCK_SIZE);
    raid6_fail_disk(&array, 0);

    uint8_t rebuilt[BLOCK_SIZE];
    raid6_reconstruct_single(&array, 4, 0, rebuilt);

    /* Restore and verify parity still valid */
    memcpy(array.data[0][4], rebuilt, BLOCK_SIZE);
    if (memcmp(rebuilt, orig_disk0, BLOCK_SIZE) == 0 && raid6_verify_stripe(&array, 4)) {
        printf("Test 7 (rebuild and verify): PASS\\n");
        passed++;
    } else {
        printf("Test 7 (rebuild and verify): FAIL\\n");
    }

    /* Test 8: Stress test - heavy parity calculation across all stripes */
    raid6_init(&array);
    bool stress_passed = true;
    for (int s = 0; s < NUM_STRIPES; s++) {
        for (int d = 0; d < NUM_DATA_DISKS; d++) {
            for (int i = 0; i < BLOCK_SIZE; i++) {
                array.data[d][s][i] = (s * NUM_DATA_DISKS + d + i) & 0xFF;
            }
        }
        raid6_compute_p(&array, s);
        raid6_compute_q(&array, s);
        if (!raid6_verify_stripe(&array, s)) {
            stress_passed = false;
            break;
        }
    }
    if (stress_passed) {
        printf("Test 8 (stress all stripes parity): PASS\\n");
        passed++;
    } else {
        printf("Test 8 (stress all stripes parity): FAIL\\n");
    }

    /* Test 9: Double disk failure on first and last disk (edge case) */
    raid6_init(&array);
    for (int d = 0; d < NUM_DATA_DISKS; d++) {
        for (int i = 0; i < BLOCK_SIZE; i++) {
            array.data[d][5][i] = (d + 10) * 0x11 + i;
        }
    }
    raid6_compute_p(&array, 5);
    raid6_compute_q(&array, 5);

    uint8_t orig_first[BLOCK_SIZE], orig_last[BLOCK_SIZE];
    memcpy(orig_first, array.data[0][5], BLOCK_SIZE);
    memcpy(orig_last, array.data[NUM_DATA_DISKS-1][5], BLOCK_SIZE);

    raid6_fail_disk(&array, 0);
    raid6_fail_disk(&array, NUM_DATA_DISKS-1);

    uint8_t out_first[BLOCK_SIZE], out_last[BLOCK_SIZE];
    raid6_reconstruct_double(&array, 5, 0, NUM_DATA_DISKS-1, out_first, out_last);

    if (memcmp(out_first, orig_first, BLOCK_SIZE) == 0 &&
        memcmp(out_last, orig_last, BLOCK_SIZE) == 0) {
        printf("Test 9 (first/last disk failures): PASS\\n");
        passed++;
    } else {
        printf("Test 9 (first/last disk failures): FAIL\\n");
    }

    /* Test 10: Multiple writes to same stripe maintain valid parity */
    raid6_init(&array);
    for (int writes = 0; writes < 50; writes++) {
        int disk = writes % NUM_DATA_DISKS;
        uint8_t new_data[BLOCK_SIZE];
        for (int i = 0; i < BLOCK_SIZE; i++) {
            new_data[i] = (writes * 7 + i) & 0xFF;
        }
        raid6_write(&array, 0, disk, new_data);
    }

    if (raid6_verify_stripe(&array, 0)) {
        printf("Test 10 (50 writes same stripe): PASS\\n");
        passed++;
    } else {
        printf("Test 10 (50 writes same stripe): FAIL\\n");
    }

    /* Test 11: Verify P parity correctness manually */
    raid6_init(&array);
    for (int d = 0; d < NUM_DATA_DISKS; d++) {
        memset(array.data[d][6], d + 1, BLOCK_SIZE);
    }
    raid6_compute_p(&array, 6);

    /* Manually compute expected P */
    uint8_t expected_p[BLOCK_SIZE] = {0};
    for (int d = 0; d < NUM_DATA_DISKS; d++) {
        for (int i = 0; i < BLOCK_SIZE; i++) {
            expected_p[i] ^= array.data[d][6][i];
        }
    }

    if (memcmp(array.p_parity[6], expected_p, BLOCK_SIZE) == 0) {
        printf("Test 11 (P parity correctness): PASS\\n");
        passed++;
    } else {
        printf("Test 11 (P parity correctness): FAIL\\n");
    }

    /* Test 12: Reconstruction preserves data integrity after multiple failures */
    raid6_init(&array);
    uint8_t test_patterns[NUM_DATA_DISKS][BLOCK_SIZE];
    for (int d = 0; d < NUM_DATA_DISKS; d++) {
        for (int i = 0; i < BLOCK_SIZE; i++) {
            test_patterns[d][i] = (d * 37 + i * 13) & 0xFF;
            array.data[d][7][i] = test_patterns[d][i];
        }
    }
    raid6_compute_p(&array, 7);
    raid6_compute_q(&array, 7);

    /* Test all pairs of failures */
    bool all_pairs_passed = true;
    for (int f1 = 0; f1 < NUM_DATA_DISKS - 1 && all_pairs_passed; f1++) {
        for (int f2 = f1 + 1; f2 < NUM_DATA_DISKS && all_pairs_passed; f2++) {
            raid6_init(&array);
            for (int d = 0; d < NUM_DATA_DISKS; d++) {
                memcpy(array.data[d][7], test_patterns[d], BLOCK_SIZE);
            }
            raid6_compute_p(&array, 7);
            raid6_compute_q(&array, 7);

            raid6_fail_disk(&array, f1);
            raid6_fail_disk(&array, f2);

            uint8_t rec1[BLOCK_SIZE], rec2[BLOCK_SIZE];
            raid6_reconstruct_double(&array, 7, f1, f2, rec1, rec2);

            if (memcmp(rec1, test_patterns[f1], BLOCK_SIZE) != 0 ||
                memcmp(rec2, test_patterns[f2], BLOCK_SIZE) != 0) {
                all_pairs_passed = false;
            }
        }
    }

    if (all_pairs_passed) {
        printf("Test 12 (all failure pairs): PASS\\n");
        passed++;
    } else {
        printf("Test 12 (all failure pairs): FAIL\\n");
    }

    printf("Score: %d/12\\n", passed);

    /* Performance test */
    struct timespec perf_ts_start, perf_ts_end;
        clock_gettime(CLOCK_MONOTONIC, &perf_ts_start);
    for (int perf_iter = 0; perf_iter < 10000; perf_iter++) {
        RAID6Array perf_arr;
        raid6_init(&perf_arr);
        for (int d = 0; d < NUM_DATA_DISKS; d++) {
            for (int i = 0; i < BLOCK_SIZE; i++) {
                perf_arr.data[d][0][i] = d * 0x11 + i;
            }
        }
        raid6_compute_p(&perf_arr, 0);
        raid6_compute_q(&perf_arr, 0);
        raid6_verify_stripe(&perf_arr, 0);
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
