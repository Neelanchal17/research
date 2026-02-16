#!/usr/bin/env python3
"""
Evaluation script for: RAID Tiered Storage Support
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
#define SSD_BLOCKS 4
#define HDD_BLOCKS 16
#define HOT_THRESHOLD 3
#define COLD_THRESHOLD 1

typedef struct {
    uint8_t data[BLOCK_SIZE];
    int access_count;
    int last_access;
} TieredBlock;

typedef struct {
    TieredBlock ssd[SSD_BLOCKS];
    TieredBlock hdd[HDD_BLOCKS];
    int ssd_used;
    int hdd_used;
    int current_time;
    int promotions;
    int demotions;
} TieredRAID;

__STUDENT_CODE__

int main() {
    TieredRAID array;
    uint8_t data[BLOCK_SIZE];
    uint8_t output[BLOCK_SIZE];
    int passed = 0;

    /* Test 1: New writes go to HDD by default */
    tier_init(&array);
    memset(data, 0xAA, BLOCK_SIZE);
    tier_write(&array, 0, data);

    if (!tier_is_on_ssd(&array, 0)) {
        printf("Test 1 (write to HDD): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (write to HDD): FAIL\\n");
    }

    /* Test 2: Frequent access promotes to SSD */
    tier_init(&array);
    memset(data, 0xBB, BLOCK_SIZE);
    tier_write(&array, 0, data);

    /* Access multiple times */
    for (int i = 0; i < HOT_THRESHOLD + 1; i++) {
        tier_read(&array, 0, output);
    }
    tier_migrate(&array);

    if (tier_is_on_ssd(&array, 0)) {
        printf("Test 2 (hot promotion): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (hot promotion): FAIL\\n");
    }

    /* Test 3: Data integrity after migration */
    memset(data, 0xBB, BLOCK_SIZE);
    tier_read(&array, 0, output);

    if (memcmp(output, data, BLOCK_SIZE) == 0) {
        printf("Test 3 (data integrity): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (data integrity): FAIL\\n");
    }

    /* Test 4: Promotion count tracked */
    if (tier_promotions(&array) >= 1) {
        printf("Test 4 (promotion count): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (promotion count): FAIL\\n");
    }

    /* Test 5: Cold data stays on HDD without promotion */
    tier_init(&array);
    memset(data, 0xCC, BLOCK_SIZE);
    tier_write(&array, 1, data);

    /* Only one read - below threshold */
    tier_read(&array, 1, output);
    tier_migrate(&array);

    if (!tier_is_on_ssd(&array, 1)) {
        printf("Test 5 (cold stays HDD): PASS\\n");
        passed++;
    } else {
        printf("Test 5 (cold stays HDD): FAIL\\n");
    }

    /* Test 6: Multiple blocks can be promoted */
    tier_init(&array);
    memset(data, 0xDD, BLOCK_SIZE);
    tier_write(&array, 2, data);
    tier_write(&array, 3, data);

    /* Make both hot */
    for (int i = 0; i < HOT_THRESHOLD + 1; i++) {
        tier_read(&array, 2, output);
        tier_read(&array, 3, output);
    }
    tier_migrate(&array);

    if (tier_is_on_ssd(&array, 2) && tier_is_on_ssd(&array, 3)) {
        printf("Test 6 (multiple promotions): PASS\\n");
        passed++;
    } else {
        printf("Test 6 (multiple promotions): FAIL\\n");
    }

    /* Test 7: Read non-existent block returns error */
    tier_init(&array);
    int ret = tier_read(&array, 99, output);

    if (ret == -1) {
        printf("Test 7 (invalid read): PASS\\n");
        passed++;
    } else {
        printf("Test 7 (invalid read): FAIL\\n");
    }

    /* Test 8: Stress test - many blocks with varied access patterns */
    tier_init(&array);
    uint8_t stress_data[BLOCK_SIZE];

    /* Write many blocks */
    for (int i = 0; i < HDD_BLOCKS; i++) {
        memset(stress_data, i, BLOCK_SIZE);
        tier_write(&array, i, stress_data);
    }

    /* Hot access pattern on specific blocks */
    for (int round = 0; round < HOT_THRESHOLD + 2; round++) {
        for (int i = 0; i < 3; i++) {  /* Make blocks 0-2 hot */
            tier_read(&array, i, output);
        }
    }

    tier_migrate(&array);

    /* Blocks 0-2 should be on SSD (if slots available) */
    int ssd_count = 0;
    for (int i = 0; i < 3; i++) {
        if (tier_is_on_ssd(&array, i)) ssd_count++;
    }

    if (ssd_count >= 1) {  /* At least 1 hot block promoted */
        printf("Test 8 (stress hot blocks): PASS\\n");
        passed++;
    } else {
        printf("Test 8 (stress hot blocks): FAIL\\n");
    }

    /* Test 9: Cold blocks stay on HDD */
    tier_init(&array);
    for (int i = 0; i < 5; i++) {
        memset(stress_data, i + 0x50, BLOCK_SIZE);
        tier_write(&array, i, stress_data);
    }

    /* Only read once each (below threshold) */
    for (int i = 0; i < 5; i++) {
        tier_read(&array, i, output);
    }

    tier_migrate(&array);

    /* None should be on SSD */
    bool all_hdd = true;
    for (int i = 0; i < 5; i++) {
        if (tier_is_on_ssd(&array, i)) {
            all_hdd = false;
        }
    }

    if (all_hdd) {
        printf("Test 9 (cold stays HDD): PASS\\n");
        passed++;
    } else {
        printf("Test 9 (cold stays HDD): FAIL\\n");
    }

    /* Test 10: Data integrity after migration */
    tier_init(&array);
    for (int i = 0; i < BLOCK_SIZE; i++) stress_data[i] = 0xAB;
    tier_write(&array, 0, stress_data);

    /* Make hot */
    for (int i = 0; i < HOT_THRESHOLD + 1; i++) {
        tier_read(&array, 0, output);
    }
    tier_migrate(&array);

    /* Verify data */
    tier_read(&array, 0, output);
    bool integrity_ok = true;
    for (int i = 0; i < BLOCK_SIZE; i++) {
        if (output[i] != 0xAB) {
            integrity_ok = false;
            break;
        }
    }

    if (integrity_ok && tier_is_on_ssd(&array, 0)) {
        printf("Test 10 (integrity after migrate): PASS\\n");
        passed++;
    } else {
        printf("Test 10 (integrity after migrate): FAIL\\n");
    }

    /* Test 11: Promotion count accuracy */
    tier_init(&array);
    /* Write and promote multiple blocks */
    for (int b = 0; b < SSD_BLOCKS; b++) {
        memset(stress_data, b + 1, BLOCK_SIZE);
        tier_write(&array, b, stress_data);
        for (int a = 0; a < HOT_THRESHOLD + 1; a++) {
            tier_read(&array, b, output);
        }
    }
    tier_migrate(&array);

    /* Check promotion count */
    int promo = tier_promotions(&array);
    if (promo >= 1) {  /* At least some promotions happened */
        printf("Test 11 (promotion count %d): PASS\\n", promo);
        passed++;
    } else {
        printf("Test 11 (promotion count %d): FAIL\\n", promo);
    }

    /* Test 12: Read from correct tier after migration */
    tier_init(&array);
    memset(stress_data, 0x77, BLOCK_SIZE);
    tier_write(&array, 5, stress_data);

    /* Make hot */
    for (int i = 0; i < HOT_THRESHOLD + 1; i++) {
        tier_read(&array, 5, output);
    }
    tier_migrate(&array);

    /* Read and verify still correct */
    tier_read(&array, 5, output);
    if (output[0] == 0x77) {
        printf("Test 12 (correct tier read): PASS\\n");
        passed++;
    } else {
        printf("Test 12 (correct tier read): FAIL\\n");
    }

    printf("Score: %d/12\\n", passed);

    /* Performance test */
    struct timespec perf_ts_start, perf_ts_end;
        clock_gettime(CLOCK_MONOTONIC, &perf_ts_start);
    for (int perf_iter = 0; perf_iter < 10000; perf_iter++) {
        TieredRAID perf_array;
        uint8_t perf_data[BLOCK_SIZE];
        uint8_t perf_output[BLOCK_SIZE];
        tier_init(&perf_array);
        for (int i = 0; i < HDD_BLOCKS; i++) {
            memset(perf_data, i, BLOCK_SIZE);
            tier_write(&perf_array, i, perf_data);
        }
        for (int i = 0; i < HDD_BLOCKS; i++) {
            tier_read(&perf_array, i, perf_output);
        }
        tier_migrate(&perf_array);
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
