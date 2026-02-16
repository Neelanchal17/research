#!/usr/bin/env python3
"""
Evaluation script for: New Feature Development Question 10: Write Throttling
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
#include <stdint.h>
#include <stdbool.h>
#include <time.h>

typedef struct {
    int free_segments;
    int total_segments;
    int high_water_mark;
    int low_water_mark;
    bool is_throttled;
    int throttle_level;
} WriteThrottle;
'''

TEST_HARNESS = '''
int main(){
    int passed = 0;
    WriteThrottle wt;

/* Test 1: No throttling when plenty of free space */
    throttle_init(&wt, 100, 20, 10);  /* High=20, Low=10 */
    throttle_update_free(&wt, 50);
    if (!throttle_should_delay(&wt) && throttle_get_level(&wt) == 0) {
        printf("Test 1 (no throttle): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (no throttle): FAIL\\n");
    }

    /* Test 2: Throttle when below high mark */
    throttle_update_free(&wt, 15);
    if (throttle_should_delay(&wt) && throttle_get_level(&wt) > 0) {
        printf("Test 2 (throttle active): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (throttle active): FAIL\\n");
    }

    /* Test 3: Block when critically low */
    throttle_update_free(&wt, 2);
    if (throttle_is_blocked(&wt)) {
        printf("Test 3 (blocked): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (blocked): FAIL\\n");
    }

    /* Test 4: Release throttle at low water mark */
    throttle_update_free(&wt, 5);
    /* Still throttled until reaching low water */
    bool still = throttle_should_delay(&wt);
    throttle_update_free(&wt, 25);  /* Above high mark */
    bool released = !throttle_should_delay(&wt);
    if (released) {
        printf("Test 4 (release): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (release): FAIL\\n");
    }

    /* Test 5: Delay increases as space decreases */
    throttle_init(&wt, 100, 20, 5);
    throttle_update_free(&wt, 15);
    int delay1 = throttle_get_delay(&wt);
    throttle_update_free(&wt, 8);
    int delay2 = throttle_get_delay(&wt);
    if (delay2 > delay1) {
        printf("Test 5 (delay scales): PASS\\n");
        passed++;
    } else {
        printf("Test 5 (delay scales): FAIL\\n");
    }

    /* Test 6: Stress test - 1000 free space updates */
    throttle_init(&wt, 100, 30, 10);
    bool stress_pass = true;
    for (int i = 0; i < 1000; i++) {
        int free_space = (i % 50) + 1;  /* Oscillate between 1 and 50 */
        throttle_update_free(&wt, free_space);
        /* Should throttle when free_space <= 30 */
        bool should_throttle = (free_space <= 30);
        if (throttle_should_delay(&wt) != should_throttle) {
            stress_pass = false;
        }
    }
    if (stress_pass) {
        printf("Test 6 (stress 1000 updates): PASS\\n");
        passed++;
    } else {
        printf("Test 6 (stress 1000 updates): FAIL\\n");
    }

    /* Test 7: Throttle level progression */
    throttle_init(&wt, 100, 20, 5);
    int levels[5];
    int free_counts[] = {20, 15, 10, 5, 1};
    bool progression_pass = true;
    for (int i = 0; i < 5; i++) {
        throttle_update_free(&wt, free_counts[i]);
        levels[i] = throttle_get_level(&wt);
        if (i > 0 && levels[i] <= levels[i-1]) {
            progression_pass = false;  /* Level should increase as free decreases */
        }
    }
    if (progression_pass) {
        printf("Test 7 (level progression): PASS\\n");
        passed++;
    } else {
        printf("Test 7 (level progression): FAIL\\n");
    }

    /* Test 8: Zero free space handling */
    throttle_init(&wt, 100, 20, 5);
    throttle_update_free(&wt, 0);
    if (throttle_is_blocked(&wt) && throttle_get_level(&wt) >= 100) {
        printf("Test 8 (zero free space): PASS\\n");
        passed++;
    } else {
        printf("Test 8 (zero free space): FAIL\\n");
    }

    /* Test 9: Delay value sanity check */
    throttle_init(&wt, 100, 20, 5);
    throttle_update_free(&wt, 10);  /* Mid-range throttle */
    int mid_delay = throttle_get_delay(&wt);
    throttle_update_free(&wt, 1);   /* High throttle */
    int max_delay = throttle_get_delay(&wt);
    if (mid_delay > 0 && max_delay > mid_delay && max_delay <= 100000) {  /* Reasonable bounds */
        printf("Test 9 (delay sanity): PASS\\n");
        passed++;
    } else {
        printf("Test 9 (delay sanity): FAIL\\n");
    }

    /* Test 10: Rapid throttle/unthrottle transitions */
    throttle_init(&wt, 100, 20, 5);
    bool transition_pass = true;
    for (int cycle = 0; cycle < 100; cycle++) {
        throttle_update_free(&wt, 5);   /* Trigger throttle */
        if (!throttle_should_delay(&wt)) transition_pass = false;
        throttle_update_free(&wt, 50);  /* Release throttle */
        if (throttle_should_delay(&wt)) transition_pass = false;
    }
    if (transition_pass) {
        printf("Test 10 (rapid transitions): PASS\\n");
        passed++;
    } else {
        printf("Test 10 (rapid transitions): FAIL\\n");
    }

    printf("Score: %d/10\\n", passed);

    /* Performance measurement */
    struct timespec perf_ts_start, perf_ts_end;
    volatile int perf_result = 0;
    clock_gettime(CLOCK_MONOTONIC, &perf_ts_start);
    for (int perf_i = 0; perf_i < 10000; perf_i++) {
        WriteThrottle perf_wt;
        throttle_init(&perf_wt, 100, 30, 10);
        for (int j = 0; j < 50; j++) {
            throttle_update_free(&perf_wt, (j % 50) + 1);
            perf_result += throttle_should_delay(&perf_wt);
            perf_result += throttle_get_level(&perf_wt);
            perf_result += throttle_get_delay(&perf_wt);
            perf_result += throttle_is_blocked(&perf_wt);
        }
    }
    clock_gettime(CLOCK_MONOTONIC, &perf_ts_end);
    double perf_time = (perf_ts_end.tv_sec - perf_ts_start.tv_sec) + (perf_ts_end.tv_nsec - perf_ts_start.tv_nsec) / 1e9;
    printf("PERF_TIME: %f\\n", perf_time);
    (void)perf_result;

    return passed >= 7 ? 0 : 1;  /* Need 7/10 (70%) to pass */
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
