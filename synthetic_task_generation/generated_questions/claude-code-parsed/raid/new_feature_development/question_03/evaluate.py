#!/usr/bin/env python3
"""
Evaluation script for: RAID Scrubbing and Verification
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
#define BLOCK_SIZE 8
#define NUM_STRIPES 10

typedef struct {
    int stripe;
    int disk;
    bool corrected;
} ScrubError;

typedef struct {
    uint8_t disks[NUM_DISKS][NUM_STRIPES][BLOCK_SIZE];
    int current_stripe;
    int errors_found;
    int errors_corrected;
    ScrubError error_log[100];
    int log_count;
    bool scrub_in_progress;
} RAIDScrubber;

__STUDENT_CODE__

void setup_valid_parity(RAIDScrubber *scrubber) {
    for (int s = 0; s < NUM_STRIPES; s++) {
        for (int d = 0; d < NUM_DISKS - 1; d++) {
            for (int i = 0; i < BLOCK_SIZE; i++) {
                scrubber->disks[d][s][i] = (d * 10 + s + i) & 0xFF;
            }
        }
        /* Parity on last disk */
        memset(scrubber->disks[NUM_DISKS-1][s], 0, BLOCK_SIZE);
        for (int d = 0; d < NUM_DISKS - 1; d++) {
            for (int i = 0; i < BLOCK_SIZE; i++) {
                scrubber->disks[NUM_DISKS-1][s][i] ^= scrubber->disks[d][s][i];
            }
        }
    }
}

int main() {
    RAIDScrubber scrubber;
    int passed = 0;

    /* Test 1: Clean array passes scrub */
    scrub_init(&scrubber);
    setup_valid_parity(&scrubber);
    scrub_start(&scrubber);

    while (!scrub_is_complete(&scrubber)) {
        scrub_stripe(&scrubber);
    }

    if (scrub_errors_found(&scrubber) == 0) {
        printf("Test 1 (clean scrub): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (clean scrub): FAIL\\n");
    }

    /* Test 2: Detect injected error */
    scrub_init(&scrubber);
    setup_valid_parity(&scrubber);
    scrub_inject_error(&scrubber, 5, 2);
    scrub_start(&scrubber);

    while (!scrub_is_complete(&scrubber)) {
        scrub_stripe(&scrubber);
    }

    if (scrub_errors_found(&scrubber) >= 1) {
        printf("Test 2 (detect error): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (detect error): FAIL\\n");
    }

    /* Test 3: Progress tracking */
    scrub_init(&scrubber);
    setup_valid_parity(&scrubber);
    scrub_start(&scrubber);

    for (int i = 0; i < NUM_STRIPES / 2; i++) {
        scrub_stripe(&scrubber);
    }

    int prog = scrub_progress(&scrubber);
    if (prog >= 45 && prog <= 55) {
        printf("Test 3 (progress %d%%): PASS\\n", prog);
        passed++;
    } else {
        printf("Test 3 (progress %d%%): FAIL\\n", prog);
    }

    /* Test 4: Error correction */
    scrub_init(&scrubber);
    setup_valid_parity(&scrubber);
    scrub_inject_error(&scrubber, 3, 1);
    scrub_start(&scrubber);

    while (!scrub_is_complete(&scrubber)) {
        scrub_stripe(&scrubber);
    }

    if (scrub_errors_corrected(&scrubber) >= 1) {
        printf("Test 4 (error corrected): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (error corrected): FAIL\\n");
    }

    /* Test 5: Multiple errors in different stripes */
    scrub_init(&scrubber);
    setup_valid_parity(&scrubber);
    scrub_inject_error(&scrubber, 2, 0);
    scrub_inject_error(&scrubber, 7, 3);
    scrub_inject_error(&scrubber, 9, 1);
    scrub_start(&scrubber);

    while (!scrub_is_complete(&scrubber)) {
        scrub_stripe(&scrubber);
    }

    if (scrub_errors_found(&scrubber) >= 3) {
        printf("Test 5 (multiple errors): PASS\\n");
        passed++;
    } else {
        printf("Test 5 (multiple errors): FAIL (found %d)\\n", scrub_errors_found(&scrubber));
    }

    /* Test 6: Verify after correction maintains data integrity */
    scrub_init(&scrubber);
    setup_valid_parity(&scrubber);
    scrub_inject_error(&scrubber, 4, 2);
    scrub_start(&scrubber);

    while (!scrub_is_complete(&scrubber)) {
        scrub_stripe(&scrubber);
    }

    /* Re-scrub - should find no errors now */
    scrub_start(&scrubber);
    while (!scrub_is_complete(&scrubber)) {
        scrub_stripe(&scrubber);
    }

    if (scrub_errors_found(&scrubber) == 0) {
        printf("Test 6 (verify after correction): PASS\\n");
        passed++;
    } else {
        printf("Test 6 (verify after correction): FAIL\\n");
    }

    /* Test 7: Error logging captures details */
    scrub_init(&scrubber);
    setup_valid_parity(&scrubber);
    scrub_inject_error(&scrubber, 6, 1);
    scrub_start(&scrubber);

    while (!scrub_is_complete(&scrubber)) {
        scrub_stripe(&scrubber);
    }

    if (scrubber.log_count >= 1 && scrubber.error_log[0].stripe == 6) {
        printf("Test 7 (error logging): PASS\\n");
        passed++;
    } else {
        printf("Test 7 (error logging): FAIL\\n");
    }

    /* Test 8: Heavy scrubbing - all stripes have errors */
    scrub_init(&scrubber);
    setup_valid_parity(&scrubber);
    for (int s = 0; s < NUM_STRIPES; s++) {
        scrub_inject_error(&scrubber, s, s % (NUM_DISKS - 1));
    }
    scrub_start(&scrubber);

    while (!scrub_is_complete(&scrubber)) {
        scrub_stripe(&scrubber);
    }

    if (scrub_errors_found(&scrubber) == NUM_STRIPES &&
        scrub_errors_corrected(&scrubber) == NUM_STRIPES) {
        printf("Test 8 (all stripes error): PASS\\n");
        passed++;
    } else {
        printf("Test 8 (all stripes error): FAIL (found=%d, corrected=%d)\\n",
               scrub_errors_found(&scrubber), scrub_errors_corrected(&scrubber));
    }

    /* Test 9: Verify corrected data is actually valid */
    scrub_init(&scrubber);
    setup_valid_parity(&scrubber);
    scrub_inject_error(&scrubber, 3, 2);
    scrub_start(&scrubber);

    while (!scrub_is_complete(&scrubber)) {
        scrub_stripe(&scrubber);
    }

    /* Manually verify parity is now valid after correction */
    uint8_t computed[BLOCK_SIZE] = {0};
    for (int d = 0; d < NUM_DISKS; d++) {
        for (int i = 0; i < BLOCK_SIZE; i++) {
            computed[i] ^= scrubber.disks[d][3][i];
        }
    }
    bool parity_valid = true;
    for (int i = 0; i < BLOCK_SIZE; i++) {
        if (computed[i] != 0) {
            parity_valid = false;
            break;
        }
    }

    if (parity_valid) {
        printf("Test 9 (parity valid after correction): PASS\\n");
        passed++;
    } else {
        printf("Test 9 (parity valid after correction): FAIL\\n");
    }

    /* Test 10: Progress accuracy at different points */
    scrub_init(&scrubber);
    setup_valid_parity(&scrubber);
    scrub_start(&scrubber);

    bool progress_accurate = true;
    for (int i = 0; i < NUM_STRIPES; i++) {
        scrub_stripe(&scrubber);
        int expected = ((i + 1) * 100) / NUM_STRIPES;
        int actual = scrub_progress(&scrubber);
        if (actual != expected) {
            progress_accurate = false;
        }
    }

    if (progress_accurate) {
        printf("Test 10 (progress accuracy): PASS\\n");
        passed++;
    } else {
        printf("Test 10 (progress accuracy): FAIL\\n");
    }

    /* Test 11: Scrub detects multiple bit errors in same stripe */
    scrub_init(&scrubber);
    setup_valid_parity(&scrubber);
    /* Inject multiple bit errors in same stripe (corrupt multiple bytes) */
    scrubber.disks[0][8][0] ^= 0xFF;
    scrubber.disks[0][8][1] ^= 0xAA;
    scrubber.disks[0][8][2] ^= 0x55;
    scrub_start(&scrubber);

    while (!scrub_is_complete(&scrubber)) {
        scrub_stripe(&scrubber);
    }

    /* Should detect at least 1 error for the corrupted stripe */
    if (scrub_errors_found(&scrubber) >= 1) {
        printf("Test 11 (multi-bit corruption): PASS\\n");
        passed++;
    } else {
        printf("Test 11 (multi-bit corruption): FAIL\\n");
    }

    /* Test 12: Resumability - scrub can restart from beginning */
    scrub_init(&scrubber);
    setup_valid_parity(&scrubber);
    scrub_inject_error(&scrubber, 5, 1);
    scrub_start(&scrubber);

    /* Scrub halfway */
    for (int i = 0; i < NUM_STRIPES / 2; i++) {
        scrub_stripe(&scrubber);
    }

    /* Restart scrub */
    scrub_start(&scrubber);

    /* Should have reset counters */
    if (scrub_errors_found(&scrubber) == 0 && scrub_progress(&scrubber) == 0) {
        printf("Test 12 (scrub restart): PASS\\n");
        passed++;
    } else {
        printf("Test 12 (scrub restart): FAIL\\n");
    }

    printf("Score: %d/12\\n", passed);

    /* Performance test */
    struct timespec perf_ts_start, perf_ts_end;
        clock_gettime(CLOCK_MONOTONIC, &perf_ts_start);
    for (int perf_iter = 0; perf_iter < 1000; perf_iter++) {
        RAIDScrubber perf_scrubber;
        scrub_init(&perf_scrubber);
        setup_valid_parity(&perf_scrubber);
        scrub_start(&perf_scrubber);
        while (!scrub_is_complete(&perf_scrubber)) {
            scrub_stripe(&perf_scrubber);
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
