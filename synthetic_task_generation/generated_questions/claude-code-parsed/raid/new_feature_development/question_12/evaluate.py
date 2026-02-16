#!/usr/bin/env python3
"""
Evaluation script for: RAID Deferred Parity Update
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
#define MAX_PENDING 16

typedef struct {
    int stripe;
    int disk;
    uint8_t data[BLOCK_SIZE];
} PendingWrite;

typedef struct {
    uint8_t disks[NUM_DISKS][NUM_STRIPES][BLOCK_SIZE];
    PendingWrite pending[MAX_PENDING];
    int pending_count;
    bool stripe_dirty[NUM_STRIPES];
    int parity_updates_saved;
    int total_writes;
} DeferredRAID;

__STUDENT_CODE__

bool verify_parity(DeferredRAID *array, int stripe) {
    uint8_t xor_all[BLOCK_SIZE] = {0};
    for (int d = 0; d < NUM_DISKS; d++) {
        for (int i = 0; i < BLOCK_SIZE; i++) {
            xor_all[i] ^= array->disks[d][stripe][i];
        }
    }
    for (int i = 0; i < BLOCK_SIZE; i++) {
        if (xor_all[i] != 0) return false;
    }
    return true;
}

int main() {
    DeferredRAID array;
    uint8_t data[BLOCK_SIZE];
    int passed = 0;

    /* Test 1: Write marks stripe as dirty */
    deferred_init(&array);
    memset(data, 0xAA, BLOCK_SIZE);
    deferred_write(&array, 0, 0, data);

    if (!deferred_parity_valid(&array, 0)) {
        printf("Test 1 (write marks dirty): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (write marks dirty): FAIL\\n");
    }

    /* Test 2: Multiple writes to same stripe batched */
    deferred_init(&array);
    for (int d = 0; d < NUM_DISKS - 1; d++) {
        memset(data, d + 1, BLOCK_SIZE);
        deferred_write(&array, 0, d, data);
    }

    if (deferred_pending_count(&array, 0) == NUM_DISKS - 1) {
        printf("Test 2 (batched writes): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (batched writes): FAIL (pending=%d)\\n",
               deferred_pending_count(&array, 0));
    }

    /* Test 3: Flush computes valid parity */
    deferred_flush_stripe(&array, 0);

    if (deferred_parity_valid(&array, 0) && verify_parity(&array, 0)) {
        printf("Test 3 (flush parity): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (flush parity): FAIL\\n");
    }

    /* Test 4: Batching saves parity updates */
    deferred_init(&array);

    /* Write all data disks in stripe 0 */
    for (int d = 0; d < NUM_DISKS - 1; d++) {
        memset(data, d + 1, BLOCK_SIZE);
        deferred_write(&array, 0, d, data);
    }
    deferred_flush_stripe(&array, 0);

    /* Should have saved (N-1 - 1) = N-2 parity updates */
    int saved = deferred_updates_saved(&array);
    if (saved >= NUM_DISKS - 2) {
        printf("Test 4 (updates saved %d): PASS\\n", saved);
        passed++;
    } else {
        printf("Test 4 (updates saved %d): FAIL\\n", saved);
    }

    /* Test 5: Multiple stripes can have pending writes */
    deferred_init(&array);
    memset(data, 0xBB, BLOCK_SIZE);
    deferred_write(&array, 0, 0, data);
    deferred_write(&array, 1, 0, data);
    deferred_write(&array, 2, 0, data);

    bool s0_dirty = !deferred_parity_valid(&array, 0);
    bool s1_dirty = !deferred_parity_valid(&array, 1);
    bool s2_dirty = !deferred_parity_valid(&array, 2);

    if (s0_dirty && s1_dirty && s2_dirty) {
        printf("Test 5 (multiple dirty stripes): PASS\\n");
        passed++;
    } else {
        printf("Test 5 (multiple dirty stripes): FAIL\\n");
    }

    /* Test 6: Flush all updates all stripes */
    deferred_flush_all(&array);

    bool s0_valid = deferred_parity_valid(&array, 0) && verify_parity(&array, 0);
    bool s1_valid = deferred_parity_valid(&array, 1) && verify_parity(&array, 1);
    bool s2_valid = deferred_parity_valid(&array, 2) && verify_parity(&array, 2);

    if (s0_valid && s1_valid && s2_valid) {
        printf("Test 6 (flush all): PASS\\n");
        passed++;
    } else {
        printf("Test 6 (flush all): FAIL\\n");
    }

    /* Test 7: Updates to same disk multiple times */
    deferred_init(&array);
    for (int i = 0; i < 5; i++) {
        memset(data, 0xC0 + i, BLOCK_SIZE);
        deferred_write(&array, 3, 0, data);  /* Same stripe, same disk */
    }

    /* Should only have 1 pending write (overwritten) */
    if (deferred_pending_count(&array, 3) == 1) {
        printf("Test 7 (overwrite pending): PASS\\n");
        passed++;
    } else {
        printf("Test 7 (overwrite pending): FAIL (count=%d)\\n",
               deferred_pending_count(&array, 3));
    }

    /* Test 8: Stress test - many writes across stripes */
    deferred_init(&array);
    for (int s = 0; s < NUM_STRIPES; s++) {
        for (int d = 0; d < NUM_DISKS - 1; d++) {
            memset(data, s * 10 + d, BLOCK_SIZE);
            deferred_write(&array, s, d, data);
        }
    }
    deferred_flush_all(&array);

    /* Verify all parities are valid */
    bool all_valid = true;
    for (int s = 0; s < NUM_STRIPES; s++) {
        if (!deferred_parity_valid(&array, s)) {
            all_valid = false;
        }
        if (!verify_parity(&array, s)) {
            all_valid = false;
        }
    }

    if (all_valid) {
        printf("Test 8 (stress all stripes): PASS\\n");
        passed++;
    } else {
        printf("Test 8 (stress all stripes): FAIL\\n");
    }

    /* Test 9: Parity update savings are maximized */
    deferred_init(&array);
    /* Write to all data disks in one stripe */
    for (int d = 0; d < NUM_DISKS - 1; d++) {
        memset(data, d + 0x10, BLOCK_SIZE);
        deferred_write(&array, 4, d, data);
    }
    deferred_flush_stripe(&array, 4);

    int saved2 = deferred_updates_saved(&array);
    /* With N-1 writes batched, we save N-2 parity updates */
    int expected_saved = NUM_DISKS - 2;
    if (saved2 >= expected_saved) {
        printf("Test 9 (max savings %d): PASS\\n", saved2);
        passed++;
    } else {
        printf("Test 9 (max savings %d): FAIL\\n", saved2);
    }

    /* Test 10: Data integrity after flush */
    deferred_init(&array);
    uint8_t test_pattern[BLOCK_SIZE];
    for (int i = 0; i < BLOCK_SIZE; i++) test_pattern[i] = 0xAB + i;

    deferred_write(&array, 5, 2, test_pattern);
    deferred_flush_stripe(&array, 5);

    /* Verify the data is actually written */
    if (memcmp(array.disks[2][5], test_pattern, BLOCK_SIZE) == 0) {
        printf("Test 10 (data integrity): PASS\\n");
        passed++;
    } else {
        printf("Test 10 (data integrity): FAIL\\n");
    }

    /* Test 11: Pending count for different stripes */
    deferred_init(&array);
    deferred_write(&array, 0, 0, data);
    deferred_write(&array, 0, 1, data);
    deferred_write(&array, 1, 0, data);
    deferred_write(&array, 2, 0, data);
    deferred_write(&array, 2, 1, data);
    deferred_write(&array, 2, 2, data);

    bool counts_ok = (deferred_pending_count(&array, 0) == 2 &&
                      deferred_pending_count(&array, 1) == 1 &&
                      deferred_pending_count(&array, 2) == 3);

    if (counts_ok) {
        printf("Test 11 (pending per stripe): PASS\\n");
        passed++;
    } else {
        printf("Test 11 (pending per stripe): FAIL\\n");
    }

    /* Test 12: Flush one stripe doesn't affect others */
    /* Continue from Test 11 */
    deferred_flush_stripe(&array, 0);

    /* Stripe 0 should be clean, others still dirty */
    bool partial_ok = (deferred_parity_valid(&array, 0) &&
                       !deferred_parity_valid(&array, 1) &&
                       !deferred_parity_valid(&array, 2));

    /* Pending counts for non-flushed stripes unchanged */
    partial_ok = partial_ok && (deferred_pending_count(&array, 1) == 1);
    partial_ok = partial_ok && (deferred_pending_count(&array, 2) == 3);

    if (partial_ok) {
        printf("Test 12 (partial flush): PASS\\n");
        passed++;
    } else {
        printf("Test 12 (partial flush): FAIL\\n");
    }

    printf("Score: %d/12\\n", passed);

    /* Performance test */
    struct timespec perf_ts_start, perf_ts_end;
        clock_gettime(CLOCK_MONOTONIC, &perf_ts_start);
    for (int perf_iter = 0; perf_iter < 10000; perf_iter++) {
        DeferredRAID perf_arr;
        uint8_t perf_data[BLOCK_SIZE];
        deferred_init(&perf_arr);
        for (int d = 0; d < NUM_DISKS - 1; d++) {
            memset(perf_data, d + 1, BLOCK_SIZE);
            deferred_write(&perf_arr, 0, d, perf_data);
        }
        deferred_flush_stripe(&perf_arr, 0);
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
