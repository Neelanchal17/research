#!/usr/bin/env python3
"""
Evaluation script for: Performance Optimizations Question 12: Deferred Scrubbing with Read Verification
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
    match = re.search(r'PERF_TIME:\s*([\d.]+)', output)
    if match:
        return float(match.group(1))
    return float('inf')


HEADER_CODE = '''
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <stdbool.h>
#include <string.h>
#include <time.h>
#include <math.h>

#define MAX_TRACKED_EXTENTS 256

typedef struct {
    uint64_t extent_start;
    uint64_t extent_len;
    uint64_t last_verified;
    bool valid;
} ExtentEntry;

typedef struct {
    ExtentEntry entries[MAX_TRACKED_EXTENTS];
    uint64_t scrub_interval_sec;
    int count;
} IntegratedScrubber;
'''

TEST_HARNESS = '''
int main() {
    int passed = 0;
    IntegratedScrubber scrub;

    /* Test 1: Init creates empty scrubber */
    scrubber_init(&scrub, 3600);  /* 1 hour interval */
    if (scrubber_get_tracked_count(&scrub) == 0) {
        printf("Test 1 (init empty): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (init empty): FAIL\\n");
    }

    /* Test 2: Record verification increases count */
    scrubber_record_verification(&scrub, 1000, 4096, 100);
    if (scrubber_get_tracked_count(&scrub) == 1) {
        printf("Test 2 (record increases count): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (record increases count): FAIL\\n");
    }

    /* Test 3: Recently verified does not need scrub */
    if (!scrubber_needs_scrub(&scrub, 1000, 200)) {
        printf("Test 3 (recent no scrub): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (recent no scrub): FAIL\\n");
    }

    /* Test 4: Old verification needs scrub */
    if (scrubber_needs_scrub(&scrub, 1000, 100 + 3601)) {
        printf("Test 4 (old needs scrub): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (old needs scrub): FAIL\\n");
    }

    /* Test 5: Unknown extent needs scrub */
    if (scrubber_needs_scrub(&scrub, 9999, 100)) {
        printf("Test 5 (unknown needs scrub): PASS\\n");
        passed++;
    } else {
        printf("Test 5 (unknown needs scrub): FAIL\\n");
    }

    /* Test 6: Update existing extent */
    scrubber_record_verification(&scrub, 1000, 4096, 5000);
    if (!scrubber_needs_scrub(&scrub, 1000, 5500) && scrubber_get_tracked_count(&scrub) == 1) {
        printf("Test 6 (update existing): PASS\\n");
        passed++;
    } else {
        printf("Test 6 (update existing): FAIL\\n");
    }

    /* Test 7: Multiple extents */
    scrubber_record_verification(&scrub, 2000, 4096, 5000);
    scrubber_record_verification(&scrub, 3000, 4096, 5000);
    if (scrubber_get_tracked_count(&scrub) == 3) {
        printf("Test 7 (multiple extents): PASS\\n");
        passed++;
    } else {
        printf("Test 7 (multiple extents): FAIL\\n");
    }

    /* Test 8: Clear old entries */
    scrubber_init(&scrub, 100);
    scrubber_record_verification(&scrub, 1000, 4096, 0);
    scrubber_record_verification(&scrub, 2000, 4096, 200);
    scrubber_clear_old_entries(&scrub, 350);  /* 2x interval = 200, entry at 0 is 350 old > 200, entry at 200 is 150 old < 200 */
    if (scrubber_get_tracked_count(&scrub) == 1) {
        printf("Test 8 (clear old): PASS\\n");
        passed++;
    } else {
        printf("Test 8 (clear old): FAIL (count=%d)\\n", scrubber_get_tracked_count(&scrub));
    }

    /* Test 9: Coverage ratio */
    scrubber_init(&scrub, 100);
    scrubber_record_verification(&scrub, 1000, 4096, 50);
    scrubber_record_verification(&scrub, 2000, 4096, 50);
    double ratio = scrubber_get_coverage_ratio(&scrub, 100);
    if (fabs(ratio - 1.0) < 0.01) {
        printf("Test 9 (coverage 100%%): PASS\\n");
        passed++;
    } else {
        printf("Test 9 (coverage): FAIL (ratio=%.2f)\\n", ratio);
    }

    /* Test 10: Partial coverage */
    scrubber_init(&scrub, 100);
    scrubber_record_verification(&scrub, 1000, 4096, 0);    /* old */
    scrubber_record_verification(&scrub, 2000, 4096, 150);  /* recent */
    ratio = scrubber_get_coverage_ratio(&scrub, 200);
    if (fabs(ratio - 0.5) < 0.01) {
        printf("Test 10 (coverage 50%%): PASS\\n");
        passed++;
    } else {
        printf("Test 10 (partial coverage): FAIL (ratio=%.2f)\\n", ratio);
    }

    printf("Score: %d/10\\n", passed);

    /* Performance measurement */
    struct timespec perf_ts_start, perf_ts_end;
        clock_gettime(CLOCK_MONOTONIC, &perf_ts_start);
    for (int iter = 0; iter < 10000; iter++) {
        IntegratedScrubber perf_scrub;
        scrubber_init(&perf_scrub, 3600);
        for (int i = 0; i < 50; i++) {
            scrubber_record_verification(&perf_scrub, i * 4096, 4096, iter);
        }
        for (int i = 0; i < 50; i++) {
            scrubber_needs_scrub(&perf_scrub, i * 4096, iter + 100);
        }
        scrubber_get_tracked_count(&perf_scrub);
        scrubber_get_coverage_ratio(&perf_scrub, iter + 100);
    }
    clock_gettime(CLOCK_MONOTONIC, &perf_ts_end);
    double perf_time = (perf_ts_end.tv_sec - perf_ts_start.tv_sec) + (perf_ts_end.tv_nsec - perf_ts_start.tv_nsec) / 1e9;
    printf("PERF_TIME: %f\\n", perf_time);

    return passed >= 7 ? 0 : 1;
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
    """Compile and run code, return (success, output, error)"""
    full_code = HEADER_CODE + '\n' + code + '\n' + TEST_HARNESS
    src_file = os.path.join(tmpdir, f'solution{suffix}.c')
    exe_file = os.path.join(tmpdir, f'solution{suffix}')

    with open(src_file, 'w') as f:
        f.write(full_code)

    try:
        compile_result = subprocess.run(
            ['gcc', '-o', exe_file, src_file, '-lm', '-w', '-O2'],
            capture_output=True, text=True, timeout=30
        )
    except subprocess.TimeoutExpired:
        return (False, "", "Compilation timed out")

    if compile_result.returncode != 0:
        return (False, "", compile_result.stderr[:500])

    try:
        run_result = subprocess.run([exe_file], capture_output=True, text=True, timeout=60)
        return (True, run_result.stdout, "")
    except subprocess.TimeoutExpired:
        return (False, "", "Execution timed out")
    except Exception as e:
        return (False, "", str(e))


def evaluate_llm_response(response: Response_structure) -> tuple:
    response_str = response.code

    """Evaluate the student's C code implementation."""
    student_code = extract_c_code(response_str)

    if not student_code.strip():
        return (False, {"score": 0.0, "compiled": False, "error": "No code found"}, 0.0, None)

    with tempfile.TemporaryDirectory() as tmpdir:
        # Run reference code first
        ref_code = get_reference_code()
        ref_success, ref_output, ref_error = run_code(ref_code, tmpdir, "_ref")
        ref_time = parse_perf_time(ref_output) if ref_success else float('inf')

        # Run student code
        student_success, student_output, student_error = run_code(student_code, tmpdir, "_student")

        if not student_success:
            return (False, {"score": 0.0, "compiled": False, "error": student_error}, 0.0, None)

        # Parse correctness score
        score_match = re.search(r'Score:\s*(\d+)/(\d+)', student_output)
        if not score_match:
            return (False, {"score": 0.0, "compiled": True, "error": "Could not parse score", "output": student_output}, 0.0, None)

        passed_tests = int(score_match.group(1))
        total = int(score_match.group(2))
        correctness_score = passed_tests / total if total > 0 else 0.0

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
        passed = final_score >= 0.5

        return (passed, {
            "score": final_score,
            "correctness_score": correctness_score,
            "performance_score": perf_score,
            "student_time": student_time,
            "ref_time": ref_time,
            "time_ratio": student_time / ref_time if ref_time > 0 else float('inf'),
            "compiled": True,
            "passed": passed_tests,
            "total": total,
            "output": student_output
        }, final_score, None)


if __name__ == "__main__":
    # Simple test
    test_response = Response_structure(code="test code")
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")
