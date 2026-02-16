#!/usr/bin/env python3
"""
Evaluation script for: RAID-4/5 Subtractive Parity Update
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

#define BLOCK_SIZE 64
#define NUM_DATA_DISKS 4

typedef struct {
    uint8_t data[NUM_DATA_DISKS][BLOCK_SIZE];
    uint8_t parity[BLOCK_SIZE];
} RAIDStripe;

typedef struct {
    int reads;
    int writes;
} IOStats;

/* Student implementation */
__STUDENT_CODE__

int main() {
    RAIDStripe stripe;
    int passed = 0;
    IOStats stats;

    /* Initialize test data */
    uint8_t initial_data[NUM_DATA_DISKS][BLOCK_SIZE];
    for (int d = 0; d < NUM_DATA_DISKS; d++) {
        for (int i = 0; i < BLOCK_SIZE; i++) {
            initial_data[d][i] = (uint8_t)(d * 64 + i);
        }
    }

    /* Test 1: Initial parity computation */
    stripe_init(&stripe, initial_data);
    if (stripe_verify_parity(&stripe)) {
        printf("Test 1 (initial parity): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (initial parity): FAIL\\n");
    }

    /* Test 2: Subtractive update maintains correct parity */
    uint8_t new_data[BLOCK_SIZE];
    memset(new_data, 0xAB, BLOCK_SIZE);
    stripe_update_block_subtractive(&stripe, 0, new_data);
    if (stripe_verify_parity(&stripe)) {
        printf("Test 2 (subtractive parity): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (subtractive parity): FAIL\\n");
    }

    /* Test 3: Data block actually updated */
    if (memcmp(stripe.data[0], new_data, BLOCK_SIZE) == 0) {
        printf("Test 3 (data updated): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (data updated): FAIL\\n");
    }

    /* Test 4: Subtractive uses 2 reads + 2 writes */
    stripe_init(&stripe, initial_data);
    stats = stripe_update_block_subtractive(&stripe, 2, new_data);
    if (stats.reads == 2 && stats.writes == 2) {
        printf("Test 4 (subtractive IO count): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (subtractive IO count): FAIL (r=%d, w=%d)\\n",
               stats.reads, stats.writes);
    }

    /* Test 5: Additive uses N-1 reads + 2 writes */
    stripe_init(&stripe, initial_data);
    stats = stripe_update_block_additive(&stripe, 1, new_data);
    if (stats.reads == NUM_DATA_DISKS - 1 && stats.writes == 2) {
        printf("Test 5 (additive IO count): PASS\\n");
        passed++;
    } else {
        printf("Test 5 (additive IO count): FAIL (r=%d, w=%d)\\n",
               stats.reads, stats.writes);
    }

    /* Test 6: Additive also produces correct parity */
    if (stripe_verify_parity(&stripe)) {
        printf("Test 6 (additive parity): PASS\\n");
        passed++;
    } else {
        printf("Test 6 (additive parity): FAIL\\n");
    }

    /* Test 7: Multiple consecutive updates to same block */
    stripe_init(&stripe, initial_data);
    uint8_t data1[BLOCK_SIZE], data2[BLOCK_SIZE], data3[BLOCK_SIZE];
    memset(data1, 0x11, BLOCK_SIZE);
    memset(data2, 0x22, BLOCK_SIZE);
    memset(data3, 0x33, BLOCK_SIZE);

    stripe_update_block_subtractive(&stripe, 0, data1);
    stripe_update_block_subtractive(&stripe, 0, data2);
    stripe_update_block_subtractive(&stripe, 0, data3);

    if (stripe_verify_parity(&stripe) && memcmp(stripe.data[0], data3, BLOCK_SIZE) == 0) {
        printf("Test 7 (consecutive updates): PASS\\n");
        passed++;
    } else {
        printf("Test 7 (consecutive updates): FAIL\\n");
    }

    /* Test 8: Updates to all data disks maintains parity */
    stripe_init(&stripe, initial_data);
    for (int d = 0; d < NUM_DATA_DISKS; d++) {
        uint8_t update[BLOCK_SIZE];
        memset(update, 0xF0 + d, BLOCK_SIZE);
        stripe_update_block_subtractive(&stripe, d, update);
    }

    if (stripe_verify_parity(&stripe)) {
        printf("Test 8 (all disks update): PASS\\n");
        passed++;
    } else {
        printf("Test 8 (all disks update): FAIL\\n");
    }

    /* Test 9: Additive method after subtractive maintains parity */
    stripe_init(&stripe, initial_data);
    memset(new_data, 0xCC, BLOCK_SIZE);
    stripe_update_block_subtractive(&stripe, 0, new_data);

    memset(new_data, 0xDD, BLOCK_SIZE);
    stripe_update_block_additive(&stripe, 1, new_data);

    if (stripe_verify_parity(&stripe)) {
        printf("Test 9 (mixed methods): PASS\\n");
        passed++;
    } else {
        printf("Test 9 (mixed methods): FAIL\\n");
    }

    /* Test 10: Stress test - 200 random updates maintain parity */
    stripe_init(&stripe, initial_data);
    bool stress_passed = true;
    for (int i = 0; i < 200; i++) {
        int disk = i % NUM_DATA_DISKS;
        uint8_t stress_data[BLOCK_SIZE];
        for (int j = 0; j < BLOCK_SIZE; j++) {
            stress_data[j] = (i * 7 + j * 13) & 0xFF;
        }
        if (i % 2 == 0) {
            stripe_update_block_subtractive(&stripe, disk, stress_data);
        } else {
            stripe_update_block_additive(&stripe, disk, stress_data);
        }
        if (!stripe_verify_parity(&stripe)) {
            stress_passed = false;
            break;
        }
    }

    if (stress_passed) {
        printf("Test 10 (200 random updates): PASS\\n");
        passed++;
    } else {
        printf("Test 10 (200 random updates): FAIL\\n");
    }

    /* Test 11: Parity correctness with all-zero data */
    uint8_t zero_data[NUM_DATA_DISKS][BLOCK_SIZE];
    memset(zero_data, 0, sizeof(zero_data));
    stripe_init(&stripe, zero_data);

    /* Parity of all zeros should be zero */
    bool all_zero_parity = true;
    for (int i = 0; i < BLOCK_SIZE; i++) {
        if (stripe.parity[i] != 0) {
            all_zero_parity = false;
            break;
        }
    }

    if (all_zero_parity && stripe_verify_parity(&stripe)) {
        printf("Test 11 (zero data parity): PASS\\n");
        passed++;
    } else {
        printf("Test 11 (zero data parity): FAIL\\n");
    }

    /* Test 12: Parity correctness with all-0xFF data */
    uint8_t ff_data[NUM_DATA_DISKS][BLOCK_SIZE];
    memset(ff_data, 0xFF, sizeof(ff_data));
    stripe_init(&stripe, ff_data);

    /* XOR of even number of 0xFF bytes is 0x00 */
    uint8_t expected_ff_parity = (NUM_DATA_DISKS % 2 == 0) ? 0x00 : 0xFF;
    bool ff_parity_correct = true;
    for (int i = 0; i < BLOCK_SIZE; i++) {
        if (stripe.parity[i] != expected_ff_parity) {
            ff_parity_correct = false;
            break;
        }
    }

    if (ff_parity_correct && stripe_verify_parity(&stripe)) {
        printf("Test 12 (0xFF data parity): PASS\\n");
        passed++;
    } else {
        printf("Test 12 (0xFF data parity): FAIL\\n");
    }

    /* Test 13: IO efficiency - subtractive should always be 2R/2W */
    stripe_init(&stripe, initial_data);
    bool io_efficient = true;
    for (int i = 0; i < 50; i++) {
        uint8_t eff_data[BLOCK_SIZE];
        memset(eff_data, i, BLOCK_SIZE);
        stats = stripe_update_block_subtractive(&stripe, i % NUM_DATA_DISKS, eff_data);
        if (stats.reads != 2 || stats.writes != 2) {
            io_efficient = false;
            break;
        }
    }

    if (io_efficient) {
        printf("Test 13 (IO efficiency 50 ops): PASS\\n");
        passed++;
    } else {
        printf("Test 13 (IO efficiency 50 ops): FAIL\\n");
    }

    /* Test 14: Data block contains correct updated value */
    stripe_init(&stripe, initial_data);
    uint8_t verify_data[BLOCK_SIZE];
    for (int i = 0; i < BLOCK_SIZE; i++) verify_data[i] = 0xBE + i;
    stripe_update_block_subtractive(&stripe, 2, verify_data);

    if (memcmp(stripe.data[2], verify_data, BLOCK_SIZE) == 0 &&
        stripe_verify_parity(&stripe)) {
        printf("Test 14 (data correctness): PASS\\n");
        passed++;
    } else {
        printf("Test 14 (data correctness): FAIL\\n");
    }

    printf("Score: %d/14\\n", passed);

    /* Performance test */
    struct timespec perf_ts_start, perf_ts_end;
        clock_gettime(CLOCK_MONOTONIC, &perf_ts_start);
    for (int perf_iter = 0; perf_iter < 10000; perf_iter++) {
        RAIDStripe perf_stripe;
        uint8_t perf_data[NUM_DATA_DISKS][BLOCK_SIZE];
        uint8_t perf_update[BLOCK_SIZE];
        for (int d = 0; d < NUM_DATA_DISKS; d++) {
            for (int i = 0; i < BLOCK_SIZE; i++) {
                perf_data[d][i] = d * 16 + i + perf_iter;
            }
        }
        memset(perf_update, 0x55, BLOCK_SIZE);
        stripe_init(&perf_stripe, perf_data);
        for (int u = 0; u < 10; u++) {
            stripe_update_block_subtractive(&perf_stripe, u % NUM_DATA_DISKS, perf_update);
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
