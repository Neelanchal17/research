#!/usr/bin/env python3
"""
Evaluation script for: RAID Adaptive Stripe Size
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

#define MIN_STRIPE_SIZE 4
#define MAX_STRIPE_SIZE 64
#define DEFAULT_STRIPE_SIZE 16
#define HISTORY_SIZE 16

typedef struct {
    int size;
    bool sequential;
    int last_block;
} IORecord;

typedef struct {
    int current_stripe_size;
    IORecord history[HISTORY_SIZE];
    int history_count;
    int sequential_count;
    int random_count;
    int total_ios;
    int size_changes;
} AdaptiveRAID;

__STUDENT_CODE__

int main() {
    AdaptiveRAID array;
    int passed = 0;

    /* Test 1: Default initialization */
    adaptive_init(&array);
    if (adaptive_current_size(&array) == DEFAULT_STRIPE_SIZE) {
        printf("Test 1 (init): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (init): FAIL\\n");
    }

    /* Test 2: Sequential workload recommends larger stripes */
    adaptive_init(&array);
    for (int i = 0; i < 10; i++) {
        adaptive_record_io(&array, i * 8, 8);  /* Sequential, large */
    }

    int rec = adaptive_recommend_size(&array);
    if (rec > DEFAULT_STRIPE_SIZE) {
        printf("Test 2 (seq -> larger stripe %d): PASS\\n", rec);
        passed++;
    } else {
        printf("Test 2 (seq -> larger stripe %d): FAIL\\n", rec);
    }

    /* Test 3: Random workload recommends smaller stripes */
    adaptive_init(&array);
    int blocks[] = {100, 5, 200, 10, 150, 25, 300, 8, 400, 2};
    for (int i = 0; i < 10; i++) {
        adaptive_record_io(&array, blocks[i], 1);  /* Random, small */
    }

    rec = adaptive_recommend_size(&array);
    if (rec < DEFAULT_STRIPE_SIZE) {
        printf("Test 3 (random -> smaller stripe %d): PASS\\n", rec);
        passed++;
    } else {
        printf("Test 3 (random -> smaller stripe %d): FAIL\\n", rec);
    }

    /* Test 4: Apply size changes current */
    adaptive_init(&array);
    for (int i = 0; i < 10; i++) {
        adaptive_record_io(&array, i * 8, 8);
    }
    adaptive_apply_size(&array);

    if (adaptive_current_size(&array) > DEFAULT_STRIPE_SIZE) {
        printf("Test 4 (apply size): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (apply size): FAIL\\n");
    }

    /* Test 5: Mixed workload keeps default size */
    adaptive_init(&array);
    /* Alternate between sequential and random */
    for (int i = 0; i < 5; i++) {
        adaptive_record_io(&array, i * 8, 8);       /* Sequential */
        adaptive_record_io(&array, 500 + i * 100, 2);  /* Random */
    }

    rec = adaptive_recommend_size(&array);
    if (rec >= MIN_STRIPE_SIZE && rec <= MAX_STRIPE_SIZE) {
        printf("Test 5 (mixed workload %d): PASS\\n", rec);
        passed++;
    } else {
        printf("Test 5 (mixed workload %d): FAIL\\n", rec);
    }

    /* Test 6: Sequential ratio calculation */
    adaptive_init(&array);
    for (int i = 0; i < 8; i++) {
        adaptive_record_io(&array, i * 8, 8);  /* All sequential */
    }
    for (int i = 0; i < 2; i++) {
        adaptive_record_io(&array, 1000 + i * 200, 2);  /* Some random */
    }

    int ratio = adaptive_seq_ratio(&array);
    if (ratio >= 70 && ratio <= 90) {  /* Should be ~80% sequential */
        printf("Test 6 (seq ratio %d%%): PASS\\n", ratio);
        passed++;
    } else {
        printf("Test 6 (seq ratio %d%%): FAIL\\n", ratio);
    }

    /* Test 7: Size changes are counted */
    adaptive_init(&array);
    for (int i = 0; i < 10; i++) {
        adaptive_record_io(&array, i * 8, 8);
    }
    adaptive_apply_size(&array);

    /* Now simulate random workload */
    adaptive_reset_stats(&array);
    int random_blocks[] = {100, 5, 200, 10, 150, 25, 300, 8, 400, 2};
    for (int i = 0; i < 10; i++) {
        adaptive_record_io(&array, random_blocks[i], 1);
    }
    adaptive_apply_size(&array);

    if (array.size_changes >= 2) {
        printf("Test 7 (size changes %d): PASS\\n", array.size_changes);
        passed++;
    } else {
        printf("Test 7 (size changes %d): FAIL\\n", array.size_changes);
    }

    /* Test 8: Stress test - 500 I/O operations */
    adaptive_init(&array);
    for (int i = 0; i < 500; i++) {
        /* Mostly sequential with some random */
        if (i % 10 < 8) {
            adaptive_record_io(&array, i * 4, 4);  /* Sequential */
        } else {
            adaptive_record_io(&array, (i * 97) % 10000, 2);  /* Random */
        }
    }

    /* With 80% sequential, should recommend larger stripe */
    rec = adaptive_recommend_size(&array);
    if (rec >= DEFAULT_STRIPE_SIZE) {
        printf("Test 8 (stress 500 I/Os): PASS\\n");
        passed++;
    } else {
        printf("Test 8 (stress 500 I/Os): FAIL\\n");
    }

    /* Test 9: Pure random workload */
    adaptive_init(&array);
    /* Completely random block addresses */
    for (int i = 0; i < 100; i++) {
        int block = (i * 137 + 97) % 5000;  /* Pseudo-random */
        adaptive_record_io(&array, block, 1);
    }

    rec = adaptive_recommend_size(&array);
    /* Random should give smaller stripe */
    if (rec <= DEFAULT_STRIPE_SIZE) {
        printf("Test 9 (pure random): PASS\\n");
        passed++;
    } else {
        printf("Test 9 (pure random): FAIL\\n");
    }

    /* Test 10: Boundary values for stripe size */
    adaptive_init(&array);
    /* Force conditions that might produce out-of-bounds values */
    for (int i = 0; i < 100; i++) {
        adaptive_record_io(&array, i * 100, 1);  /* Large gaps = random */
    }

    rec = adaptive_recommend_size(&array);
    bool bounds_ok = (rec >= MIN_STRIPE_SIZE && rec <= MAX_STRIPE_SIZE);

    adaptive_init(&array);
    for (int i = 0; i < 100; i++) {
        adaptive_record_io(&array, i, 1);  /* Sequential */
    }
    rec = adaptive_recommend_size(&array);
    bounds_ok = bounds_ok && (rec >= MIN_STRIPE_SIZE && rec <= MAX_STRIPE_SIZE);

    if (bounds_ok) {
        printf("Test 10 (size bounds): PASS\\n");
        passed++;
    } else {
        printf("Test 10 (size bounds): FAIL\\n");
    }

    /* Test 11: History tracking */
    adaptive_init(&array);
    /* Fill history buffer */
    for (int i = 0; i < HISTORY_SIZE * 2; i++) {
        adaptive_record_io(&array, i * 2, 2);
    }

    /* Should have counted all I/Os */
    if (array.total_ios == HISTORY_SIZE * 2) {
        printf("Test 11 (total I/O count): PASS\\n");
        passed++;
    } else {
        printf("Test 11 (total I/O count): FAIL (got %d)\\n", array.total_ios);
    }

    /* Test 12: Sequential ratio edge cases */
    /* All sequential */
    adaptive_init(&array);
    for (int i = 0; i < 20; i++) {
        adaptive_record_io(&array, i * 4, 4);
    }
    int ratio2 = adaptive_seq_ratio(&array);
    bool ratio_ok = (ratio2 >= 90);  /* Should be mostly sequential */

    /* All random */
    adaptive_init(&array);
    int scattered[] = {1000, 50, 3000, 100, 5000, 10, 7000, 500, 2000, 8000};
    for (int i = 0; i < 10; i++) {
        adaptive_record_io(&array, scattered[i], 1);
    }
    ratio2 = adaptive_seq_ratio(&array);
    ratio_ok = ratio_ok && (ratio2 <= 30);  /* Should be mostly random */

    if (ratio_ok) {
        printf("Test 12 (seq ratio accuracy): PASS\\n");
        passed++;
    } else {
        printf("Test 12 (seq ratio accuracy): FAIL\\n");
    }

    printf("Score: %d/12\\n", passed);

    /* Performance test */
    struct timespec perf_ts_start, perf_ts_end;
        clock_gettime(CLOCK_MONOTONIC, &perf_ts_start);
    for (int perf_iter = 0; perf_iter < 10000; perf_iter++) {
        AdaptiveRAID perf_array;
        adaptive_init(&perf_array);
        for (int i = 0; i < 100; i++) {
            adaptive_record_io(&perf_array, i * 4, 4);
        }
        adaptive_recommend_size(&perf_array);
        adaptive_apply_size(&perf_array);
        adaptive_current_size(&perf_array);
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
