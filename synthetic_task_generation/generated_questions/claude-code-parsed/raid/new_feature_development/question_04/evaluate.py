#!/usr/bin/env python3
"""
Evaluation script for: RAID Online Array Expansion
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
#define MAX_DISKS 8
#define MAX_STRIPES 10

typedef enum {
    EXPAND_IDLE,
    EXPAND_IN_PROGRESS,
    EXPAND_COMPLETE
} ExpansionState;

typedef struct {
    uint8_t disks[MAX_DISKS][MAX_STRIPES][BLOCK_SIZE];
    int num_disks;
    int num_stripes;
    ExpansionState state;
    int old_num_disks;
    int stripes_migrated;
} ExpandableRAID;

__STUDENT_CODE__

void setup_data(ExpandableRAID *array) {
    for (int s = 0; s < array->num_stripes; s++) {
        for (int d = 0; d < array->num_disks; d++) {
            for (int i = 0; i < BLOCK_SIZE; i++) {
                array->disks[d][s][i] = (s * 10 + d + i) & 0xFF;
            }
        }
    }
}

int main() {
    ExpandableRAID array;
    int passed = 0;

    /* Test 1: Initialize array */
    expand_init(&array, 4);
    if (array.num_disks == 4 && array.state == EXPAND_IDLE) {
        printf("Test 1 (init): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (init): FAIL\\n");
    }

    /* Test 2: Start expansion */
    expand_init(&array, 4);
    array.num_stripes = MAX_STRIPES;
    setup_data(&array);

    int ret = expand_start(&array);
    if (ret == 0 && array.state == EXPAND_IN_PROGRESS && array.num_disks == 5) {
        printf("Test 2 (start expand): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (start expand): FAIL\\n");
    }

    /* Test 3: Migration progress */
    expand_init(&array, 4);
    array.num_stripes = MAX_STRIPES;
    setup_data(&array);
    expand_start(&array);

    for (int i = 0; i < MAX_STRIPES / 2; i++) {
        expand_migrate_stripe(&array);
    }

    int prog = expand_progress(&array);
    if (prog >= 45 && prog <= 55) {
        printf("Test 3 (progress %d%%): PASS\\n", prog);
        passed++;
    } else {
        printf("Test 3 (progress %d%%): FAIL\\n", prog);
    }

    /* Test 4: Complete expansion */
    expand_init(&array, 4);
    array.num_stripes = MAX_STRIPES;
    setup_data(&array);
    expand_start(&array);

    while (!expand_is_complete(&array)) {
        expand_migrate_stripe(&array);
    }

    if (array.state == EXPAND_COMPLETE && array.num_disks == 5) {
        printf("Test 4 (complete): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (complete): FAIL\\n");
    }

    /* Test 5: Cannot expand beyond MAX_DISKS */
    expand_init(&array, MAX_DISKS);
    array.num_stripes = MAX_STRIPES;
    setup_data(&array);

    ret = expand_start(&array);
    if (ret != 0) {
        printf("Test 5 (max disks): PASS\\n");
        passed++;
    } else {
        printf("Test 5 (max disks): FAIL\\n");
    }

    /* Test 6: Read during migration from migrated stripe */
    expand_init(&array, 4);
    array.num_stripes = MAX_STRIPES;
    setup_data(&array);

    /* Store data from a non-parity disk position (disk 1, stripe 0) */
    /* Parity disk position changes during migration, but data disks should not */
    uint8_t expected_data[BLOCK_SIZE];
    memcpy(expected_data, array.disks[1][0], BLOCK_SIZE);

    expand_start(&array);
    /* Migrate first stripe */
    expand_migrate_stripe(&array);

    /* Read from migrated stripe - from a data disk that won't be parity */
    uint8_t output[BLOCK_SIZE];
    ret = expand_read(&array, 0, 1, output);
    if (ret == 0 && memcmp(output, expected_data, BLOCK_SIZE) == 0) {
        printf("Test 6 (read migrated stripe): PASS\\n");
        passed++;
    } else {
        printf("Test 6 (read migrated stripe): FAIL\\n");
    }

    /* Test 7: Multiple expansions */
    expand_init(&array, 3);
    array.num_stripes = MAX_STRIPES;
    setup_data(&array);
    expand_start(&array);
    while (!expand_is_complete(&array)) {
        expand_migrate_stripe(&array);
    }

    /* Reset state for second expansion */
    array.state = EXPAND_IDLE;
    array.stripes_migrated = 0;
    ret = expand_start(&array);

    if (ret == 0 && array.num_disks == 5) {
        printf("Test 7 (multiple expansions): PASS\\n");
        passed++;
    } else {
        printf("Test 7 (multiple expansions): FAIL\\n");
    }

    /* Test 8: Data integrity after full expansion */
    expand_init(&array, 4);
    array.num_stripes = MAX_STRIPES;

    /* Write unique data pattern to each stripe/disk */
    for (int s = 0; s < MAX_STRIPES; s++) {
        for (int d = 0; d < 4; d++) {
            for (int i = 0; i < BLOCK_SIZE; i++) {
                array.disks[d][s][i] = (s * 10 + d + i) & 0xFF;
            }
        }
    }

    /* Store expected values from positions that won't be parity after expansion to 5 disks */
    /* After expansion: parity_disk = stripe % 5 */
    /* For stripe 0: parity = disk 0, so check disk 1 */
    /* For stripe 6: parity = disk 1 (6 % 5), so check disk 3 */
    uint8_t expected_s0d1[BLOCK_SIZE];
    uint8_t expected_s6d3[BLOCK_SIZE];
    memcpy(expected_s0d1, array.disks[1][0], BLOCK_SIZE);
    memcpy(expected_s6d3, array.disks[3][6], BLOCK_SIZE);

    expand_start(&array);
    while (!expand_is_complete(&array)) {
        expand_migrate_stripe(&array);
    }

    /* Verify data integrity - check data positions that aren't parity */
    uint8_t read_data[BLOCK_SIZE];
    bool integrity_ok = true;

    ret = expand_read(&array, 0, 1, read_data);
    if (ret != 0 || memcmp(read_data, expected_s0d1, BLOCK_SIZE) != 0) {
        integrity_ok = false;
    }

    ret = expand_read(&array, 6, 3, read_data);
    if (ret != 0 || memcmp(read_data, expected_s6d3, BLOCK_SIZE) != 0) {
        integrity_ok = false;
    }

    if (integrity_ok) {
        printf("Test 8 (data integrity post-expansion): PASS\\n");
        passed++;
    } else {
        printf("Test 8 (data integrity post-expansion): FAIL\\n");
    }

    /* Test 9: Read during migration from non-migrated stripe */
    expand_init(&array, 4);
    array.num_stripes = MAX_STRIPES;
    for (int s = 0; s < MAX_STRIPES; s++) {
        for (int d = 0; d < 4; d++) {
            for (int i = 0; i < BLOCK_SIZE; i++) {
                array.disks[d][s][i] = (s + d) & 0xFF;
            }
        }
    }

    expand_start(&array);
    /* Only migrate first stripe */
    expand_migrate_stripe(&array);

    /* Read from last stripe (not yet migrated) */
    uint8_t expected_unmig[BLOCK_SIZE];
    for (int i = 0; i < BLOCK_SIZE; i++) {
        expected_unmig[i] = ((MAX_STRIPES - 1) + 2) & 0xFF;
    }

    ret = expand_read(&array, MAX_STRIPES - 1, 2, read_data);
    if (ret == 0 && memcmp(read_data, expected_unmig, BLOCK_SIZE) == 0) {
        printf("Test 9 (read non-migrated stripe): PASS\\n");
        passed++;
    } else {
        printf("Test 9 (read non-migrated stripe): FAIL\\n");
    }

    /* Test 10: Progress tracking is monotonic */
    expand_init(&array, 4);
    array.num_stripes = MAX_STRIPES;
    setup_data(&array);
    expand_start(&array);

    int last_progress = -1;
    bool monotonic = true;
    while (!expand_is_complete(&array)) {
        int current = expand_progress(&array);
        if (current < last_progress) {
            monotonic = false;
            break;
        }
        last_progress = current;
        expand_migrate_stripe(&array);
    }

    if (monotonic && expand_progress(&array) == 100) {
        printf("Test 10 (progress monotonic): PASS\\n");
        passed++;
    } else {
        printf("Test 10 (progress monotonic): FAIL\\n");
    }

    /* Test 11: Expansion state transitions */
    expand_init(&array, 4);
    array.num_stripes = MAX_STRIPES;
    setup_data(&array);

    bool state_ok = (array.state == EXPAND_IDLE);

    expand_start(&array);
    state_ok = state_ok && (array.state == EXPAND_IN_PROGRESS);

    while (!expand_is_complete(&array)) {
        expand_migrate_stripe(&array);
    }
    state_ok = state_ok && (array.state == EXPAND_COMPLETE);

    if (state_ok) {
        printf("Test 11 (state transitions): PASS\\n");
        passed++;
    } else {
        printf("Test 11 (state transitions): FAIL\\n");
    }

    /* Test 12: Cannot start expansion while in progress */
    expand_init(&array, 4);
    array.num_stripes = MAX_STRIPES;
    setup_data(&array);
    expand_start(&array);

    /* Try to start another expansion while in progress */
    ret = expand_start(&array);
    if (ret != 0) {
        printf("Test 12 (no double expansion): PASS\\n");
        passed++;
    } else {
        printf("Test 12 (no double expansion): FAIL\\n");
    }

    printf("Score: %d/12\\n", passed);

    /* Performance test */
    struct timespec perf_ts_start, perf_ts_end;
        clock_gettime(CLOCK_MONOTONIC, &perf_ts_start);
    for (int perf_iter = 0; perf_iter < 1000; perf_iter++) {
        ExpandableRAID perf_arr;
        expand_init(&perf_arr, 4);
        expand_start(&perf_arr);
        while (!expand_is_complete(&perf_arr)) {
            expand_migrate_stripe(&perf_arr);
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
