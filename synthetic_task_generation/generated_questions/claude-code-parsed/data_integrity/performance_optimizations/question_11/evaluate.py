#!/usr/bin/env python3
"""
Evaluation script for: Performance Optimizations Question 11: Probabilistic Verification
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

#define BURST_COUNT 100

typedef struct {
    int sample_rate_percent;
    uint32_t rand_state;
    int burst_remaining;
} ProbVerifier;
'''

TEST_HARNESS = '''
int main() {
    int passed = 0;
    ProbVerifier pv;

    /* Test 1: Initial state - not in burst mode */
    prob_verifier_init(&pv, 10, 12345);
    if (!prob_is_burst_mode(&pv)) {
        printf("Test 1 (init no burst): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (init no burst): FAIL\\n");
    }

    /* Test 2: Get sample rate */
    if (prob_get_sample_rate(&pv) == 10) {
        printf("Test 2 (get rate): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (get rate): FAIL\\n");
    }

    /* Test 3: Set sample rate with clamping */
    prob_set_sample_rate(&pv, 150);
    if (prob_get_sample_rate(&pv) == 100) {
        printf("Test 3 (set rate clamp high): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (set rate clamp high): FAIL\\n");
    }

    prob_set_sample_rate(&pv, -10);
    if (prob_get_sample_rate(&pv) == 0) {
        printf("Test 4 (set rate clamp low): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (set rate clamp low): FAIL\\n");
    }

    /* Test 5: 100% sample rate always verifies */
    prob_verifier_init(&pv, 100, 12345);
    int verify_count = 0;
    for (int i = 0; i < 100; i++) {
        if (prob_should_verify(&pv, i)) verify_count++;
    }
    if (verify_count == 100) {
        printf("Test 5 (100%% rate): PASS\\n");
        passed++;
    } else {
        printf("Test 5 (100%% rate): FAIL (got %d)\\n", verify_count);
    }

    /* Test 6: 0% sample rate never verifies (unless burst) */
    prob_verifier_init(&pv, 0, 12345);
    verify_count = 0;
    for (int i = 0; i < 100; i++) {
        if (prob_should_verify(&pv, i)) verify_count++;
    }
    if (verify_count == 0) {
        printf("Test 6 (0%% rate): PASS\\n");
        passed++;
    } else {
        printf("Test 6 (0%% rate): FAIL (got %d)\\n", verify_count);
    }

    /* Test 7: Failure triggers burst mode */
    prob_verifier_init(&pv, 10, 12345);
    prob_record_failure(&pv);
    if (prob_is_burst_mode(&pv)) {
        printf("Test 7 (failure triggers burst): PASS\\n");
        passed++;
    } else {
        printf("Test 7 (failure triggers burst): FAIL\\n");
    }

    /* Test 8: Burst mode verifies all */
    verify_count = 0;
    for (int i = 0; i < 50; i++) {
        if (prob_should_verify(&pv, i)) {
            verify_count++;
            prob_record_success(&pv);
        }
    }
    if (verify_count == 50) {
        printf("Test 8 (burst verifies all): PASS\\n");
        passed++;
    } else {
        printf("Test 8 (burst verifies all): FAIL (got %d)\\n", verify_count);
    }

    /* Test 9: Burst mode ends after BURST_COUNT */
    prob_verifier_init(&pv, 0, 12345);
    prob_record_failure(&pv);
    for (int i = 0; i < BURST_COUNT; i++) {
        prob_should_verify(&pv, i);
        prob_record_success(&pv);
    }
    if (!prob_is_burst_mode(&pv)) {
        printf("Test 9 (burst ends): PASS\\n");
        passed++;
    } else {
        printf("Test 9 (burst ends): FAIL\\n");
    }

    /* Test 10: Probabilistic sampling (10% should give ~10 out of 100) */
    prob_verifier_init(&pv, 10, 42);
    verify_count = 0;
    for (int i = 0; i < 1000; i++) {
        if (prob_should_verify(&pv, i)) verify_count++;
    }
    /* Allow reasonable variance: 5% to 20% */
    if (verify_count >= 50 && verify_count <= 200) {
        printf("Test 10 (10%% sampling ~%d/1000): PASS\\n", verify_count);
        passed++;
    } else {
        printf("Test 10 (10%% sampling): FAIL (got %d)\\n", verify_count);
    }

    printf("Score: %d/10\\n", passed);

    /* Performance measurement */
    struct timespec perf_ts_start, perf_ts_end;
        clock_gettime(CLOCK_MONOTONIC, &perf_ts_start);
    for (int iter = 0; iter < 100000; iter++) {
        ProbVerifier perf_pv;
        prob_verifier_init(&perf_pv, 10, iter);
        for (int i = 0; i < 20; i++) {
            prob_should_verify(&perf_pv, i);
        }
        prob_record_failure(&perf_pv);
        prob_is_burst_mode(&perf_pv);
        prob_record_success(&perf_pv);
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
