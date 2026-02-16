#!/usr/bin/env python3
"""
Evaluation script for: RAID Online Disk Replacement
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

#define NUM_DISKS 5
#define NUM_STRIPES 10
#define BLOCK_SIZE 8

typedef enum {
    DISK_ONLINE,
    DISK_FAILED,
    DISK_REBUILDING,
    DISK_REMOVED
} DiskState;

typedef struct {
    uint8_t disks[NUM_DISKS][NUM_STRIPES][BLOCK_SIZE];
    DiskState disk_state[NUM_DISKS];
    int rebuild_disk;
    int rebuild_progress;
    bool rebuild_active;
} ReplaceableRAID;

__STUDENT_CODE__

void setup_valid_array(ReplaceableRAID *array) {
    for (int s = 0; s < NUM_STRIPES; s++) {
        for (int d = 0; d < NUM_DISKS - 1; d++) {
            for (int i = 0; i < BLOCK_SIZE; i++) {
                array->disks[d][s][i] = (d * 10 + s + i) & 0xFF;
            }
        }
        /* Compute parity */
        memset(array->disks[NUM_DISKS-1][s], 0, BLOCK_SIZE);
        for (int d = 0; d < NUM_DISKS - 1; d++) {
            for (int i = 0; i < BLOCK_SIZE; i++) {
                array->disks[NUM_DISKS-1][s][i] ^= array->disks[d][s][i];
            }
        }
    }
}

int main() {
    ReplaceableRAID array;
    uint8_t output[BLOCK_SIZE];
    int passed = 0;

    /* Test 1: Fail disk changes state */
    replace_init(&array);
    replace_fail_disk(&array, 2);

    if (array.disk_state[2] == DISK_FAILED) {
        printf("Test 1 (fail disk): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (fail disk): FAIL\\n");
    }

    /* Test 2: Start replacement begins rebuild */
    replace_init(&array);
    setup_valid_array(&array);
    replace_fail_disk(&array, 1);
    replace_start(&array, 1);

    if (array.disk_state[1] == DISK_REBUILDING && array.rebuild_active) {
        printf("Test 2 (start rebuild): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (start rebuild): FAIL\\n");
    }

    /* Test 3: Rebuild completes correctly */
    uint8_t original[BLOCK_SIZE];
    memcpy(original, array.disks[1][0], BLOCK_SIZE);

    /* Corrupt the failed disk data */
    memset(array.disks[1], 0xFF, sizeof(array.disks[1]));

    replace_start(&array, 1);
    while (!replace_is_complete(&array)) {
        replace_rebuild_stripe(&array);
    }

    if (array.disk_state[1] == DISK_ONLINE &&
        memcmp(array.disks[1][0], original, BLOCK_SIZE) == 0) {
        printf("Test 3 (rebuild complete): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (rebuild complete): FAIL\\n");
    }

    /* Test 4: Read during rebuild works */
    replace_init(&array);
    setup_valid_array(&array);
    memcpy(original, array.disks[2][5], BLOCK_SIZE);
    replace_fail_disk(&array, 2);
    memset(array.disks[2], 0xFF, sizeof(array.disks[2]));
    replace_start(&array, 2);

    /* Read before rebuild reaches stripe 5 */
    replace_read(&array, 5, 2, output);

    if (memcmp(output, original, BLOCK_SIZE) == 0) {
        printf("Test 4 (read during rebuild): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (read during rebuild): FAIL\\n");
    }

    /* Test 5: Progress tracking during rebuild */
    replace_init(&array);
    setup_valid_array(&array);
    replace_fail_disk(&array, 3);
    replace_start(&array, 3);

    /* Rebuild half */
    for (int i = 0; i < NUM_STRIPES / 2; i++) {
        replace_rebuild_stripe(&array);
    }

    int prog = replace_progress(&array);
    if (prog >= 45 && prog <= 55) {
        printf("Test 5 (rebuild progress %d%%): PASS\\n", prog);
        passed++;
    } else {
        printf("Test 5 (rebuild progress %d%%): FAIL\\n", prog);
    }

    /* Test 6: Cannot start rebuild on already rebuilding disk */
    replace_init(&array);
    setup_valid_array(&array);
    replace_fail_disk(&array, 0);
    replace_start(&array, 0);

    /* Try to start another rebuild while one is in progress */
    int ret = replace_start(&array, 0);
    if (array.rebuild_disk == 0 && array.rebuild_active) {
        printf("Test 6 (single rebuild): PASS\\n");
        passed++;
    } else {
        printf("Test 6 (single rebuild): FAIL\\n");
    }

    /* Test 7: Write during rebuild is handled */
    replace_init(&array);
    setup_valid_array(&array);
    replace_fail_disk(&array, 1);
    replace_start(&array, 1);

    /* Rebuild a few stripes */
    replace_rebuild_stripe(&array);
    replace_rebuild_stripe(&array);

    /* Read from a stripe not yet rebuilt */
    replace_read(&array, NUM_STRIPES - 1, 1, output);

    /* Complete rebuild */
    while (!replace_is_complete(&array)) {
        replace_rebuild_stripe(&array);
    }

    if (array.disk_state[1] == DISK_ONLINE) {
        printf("Test 7 (rebuild completion): PASS\\n");
        passed++;
    } else {
        printf("Test 7 (rebuild completion): FAIL\\n");
    }

    /* Test 8: Full rebuild data integrity */
    replace_init(&array);
    setup_valid_array(&array);

    /* Store original data for all stripes on disk 2 */
    uint8_t original_data[NUM_STRIPES][BLOCK_SIZE];
    for (int s = 0; s < NUM_STRIPES; s++) {
        memcpy(original_data[s], array.disks[2][s], BLOCK_SIZE);
    }

    /* Fail and corrupt disk 2 */
    replace_fail_disk(&array, 2);
    memset(array.disks[2], 0xFF, sizeof(array.disks[2]));

    /* Full rebuild */
    replace_start(&array, 2);
    while (!replace_is_complete(&array)) {
        replace_rebuild_stripe(&array);
    }

    /* Verify all data matches original */
    bool all_match = true;
    for (int s = 0; s < NUM_STRIPES; s++) {
        if (memcmp(array.disks[2][s], original_data[s], BLOCK_SIZE) != 0) {
            all_match = false;
            break;
        }
    }

    if (all_match && array.disk_state[2] == DISK_ONLINE) {
        printf("Test 8 (full rebuild integrity): PASS\\n");
        passed++;
    } else {
        printf("Test 8 (full rebuild integrity): FAIL\\n");
    }

    /* Test 9: Multiple reads during rebuild */
    replace_init(&array);
    setup_valid_array(&array);
    replace_fail_disk(&array, 3);
    replace_start(&array, 3);

    /* Read all stripes during rebuild */
    bool reads_ok = true;
    for (int s = 0; s < NUM_STRIPES; s++) {
        uint8_t expected[BLOCK_SIZE];
        /* Reconstruct expected value */
        memset(expected, 0, BLOCK_SIZE);
        for (int d = 0; d < NUM_DISKS; d++) {
            if (d != 3) {
                for (int i = 0; i < BLOCK_SIZE; i++) {
                    expected[i] ^= array.disks[d][s][i];
                }
            }
        }

        replace_read(&array, s, 3, output);
        if (memcmp(output, expected, BLOCK_SIZE) != 0) {
            reads_ok = false;
        }

        /* Advance rebuild between reads */
        if (!replace_is_complete(&array)) {
            replace_rebuild_stripe(&array);
        }
    }

    if (reads_ok) {
        printf("Test 9 (reads during rebuild): PASS\\n");
        passed++;
    } else {
        printf("Test 9 (reads during rebuild): FAIL\\n");
    }

    /* Test 10: Progress is accurate throughout rebuild */
    replace_init(&array);
    setup_valid_array(&array);
    replace_fail_disk(&array, 0);
    replace_start(&array, 0);

    bool progress_accurate = true;
    for (int s = 0; s < NUM_STRIPES && !replace_is_complete(&array); s++) {
        int expected_progress = (s * 100) / NUM_STRIPES;
        int actual = replace_progress(&array);
        if (actual != expected_progress) {
            progress_accurate = false;
        }
        replace_rebuild_stripe(&array);
    }

    if (progress_accurate) {
        printf("Test 10 (progress accuracy): PASS\\n");
        passed++;
    } else {
        printf("Test 10 (progress accuracy): FAIL\\n");
    }

    /* Test 11: Different disk failures */
    bool all_disks_ok = true;
    for (int failed_disk = 0; failed_disk < NUM_DISKS; failed_disk++) {
        replace_init(&array);
        setup_valid_array(&array);

        uint8_t orig[BLOCK_SIZE];
        memcpy(orig, array.disks[failed_disk][0], BLOCK_SIZE);

        replace_fail_disk(&array, failed_disk);
        memset(array.disks[failed_disk], 0xFF, sizeof(array.disks[failed_disk]));
        replace_start(&array, failed_disk);

        while (!replace_is_complete(&array)) {
            replace_rebuild_stripe(&array);
        }

        if (memcmp(array.disks[failed_disk][0], orig, BLOCK_SIZE) != 0) {
            all_disks_ok = false;
        }
    }

    if (all_disks_ok) {
        printf("Test 11 (all disk failures): PASS\\n");
        passed++;
    } else {
        printf("Test 11 (all disk failures): FAIL\\n");
    }

    /* Test 12: State transitions during rebuild */
    replace_init(&array);
    setup_valid_array(&array);

    bool states_ok = (array.disk_state[4] == DISK_ONLINE);
    replace_fail_disk(&array, 4);
    states_ok = states_ok && (array.disk_state[4] == DISK_FAILED);

    replace_start(&array, 4);
    states_ok = states_ok && (array.disk_state[4] == DISK_REBUILDING);
    states_ok = states_ok && (array.rebuild_active == true);

    while (!replace_is_complete(&array)) {
        replace_rebuild_stripe(&array);
    }
    states_ok = states_ok && (array.disk_state[4] == DISK_ONLINE);
    states_ok = states_ok && (array.rebuild_active == false);

    if (states_ok) {
        printf("Test 12 (state transitions): PASS\\n");
        passed++;
    } else {
        printf("Test 12 (state transitions): FAIL\\n");
    }

    printf("Score: %d/12\\n", passed);

    /* Performance test */
    struct timespec perf_ts_start, perf_ts_end;
        clock_gettime(CLOCK_MONOTONIC, &perf_ts_start);
    for (int perf_iter = 0; perf_iter < 10000; perf_iter++) {
        ReplaceableRAID perf_array;
        uint8_t perf_output[BLOCK_SIZE];
        replace_init(&perf_array);
        setup_valid_array(&perf_array);
        replace_fail_disk(&perf_array, 0);
        replace_start(&perf_array, 0);
        while (!replace_is_complete(&perf_array)) {
            replace_rebuild_stripe(&perf_array);
        }
        replace_read(&perf_array, 0, 0, perf_output);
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
