#!/usr/bin/env python3
"""
Evaluation script for: New Feature Development Question 11: Cleaning Policy Selection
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
#include <math.h>
#include <time.h>

#define MAX_SEGMENTS 32

typedef enum {
    POLICY_GREEDY,
    POLICY_COST_BENEFIT,
    POLICY_FIFO
} CleanPolicy;

typedef struct {
    double utilization;
    uint32_t age;
    uint32_t creation_time;
} SegmentMeta;

typedef struct {
    SegmentMeta segments[MAX_SEGMENTS];
    CleanPolicy policy;
    int num_segments;
} PolicySelector;
'''

TEST_HARNESS = '''
int main(){
    int passed = 0;
    PolicySelector ps;

/* Setup test segments */
    policy_init(&ps, 5, POLICY_GREEDY);
    policy_set_segment(&ps, 0, 0.5, 100, 0);
    policy_set_segment(&ps, 1, 0.2, 50, 10);
    policy_set_segment(&ps, 2, 0.8, 200, 5);
    policy_set_segment(&ps, 3, 0.3, 150, 20);
    policy_set_segment(&ps, 4, 0.9, 10, 15);

    /* Test 1: Greedy selects lowest utilization */
    if (policy_select(&ps) == 1) {  /* 0.2 utilization */
        printf("Test 1 (greedy): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (greedy): FAIL\\n");
    }

    /* Test 2: Cost-benefit calculation */
    policy_set_policy(&ps, POLICY_COST_BENEFIT);
    double score = policy_calc_score(&ps, 1);  /* (1-0.2)*50/(1+0.2) = 33.3 */
    if (fabs(score - 33.3) < 1.0) {
        printf("Test 2 (cost-benefit score): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (cost-benefit score): FAIL (got %.1f)\\n", score);
    }

    /* Test 3: Cost-benefit selects best score */
    int cb_choice = policy_select(&ps);
    /* Segment 3: (1-0.3)*150/(1+0.3) = 80.8 should be highest */
    if (cb_choice == 3) {
        printf("Test 3 (cost-benefit select): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (cost-benefit select): FAIL (got %d)\\n", cb_choice);
    }

    /* Test 4: FIFO selects oldest creation */
    policy_set_policy(&ps, POLICY_FIFO);
    if (policy_select(&ps) == 0) {  /* creation_time 0 */
        printf("Test 4 (FIFO): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (FIFO): FAIL\\n");
    }

    /* Test 5: Policy getter */
    if (policy_get_policy(&ps) == POLICY_FIFO) {
        printf("Test 5 (get policy): PASS\\n");
        passed++;
    } else {
        printf("Test 5 (get policy): FAIL\\n");
    }

    /* Test 6: Stress test - 500 segment selections with varying data */
    policy_init(&ps, MAX_SEGMENTS, POLICY_GREEDY);
    bool stress_pass = true;
    for (int i = 0; i < 500; i++) {
        /* Update random segment data */
        for (int s = 0; s < MAX_SEGMENTS; s++) {
            policy_set_segment(&ps, s,
                               (double)((i + s) % 100) / 100.0,  /* util 0-0.99 */
                               (i + s) * 10,                      /* age */
                               s);                                /* creation time */
        }
        int selected = policy_select(&ps);
        if (selected < 0 || selected >= MAX_SEGMENTS) {
            stress_pass = false;
        }
    }
    if (stress_pass) {
        printf("Test 6 (stress 500 selections): PASS\\n");
        passed++;
    } else {
        printf("Test 6 (stress 500 selections): FAIL\\n");
    }

    /* Test 7: Greedy with identical utilizations */
    policy_init(&ps, 5, POLICY_GREEDY);
    for (int s = 0; s < 5; s++) {
        policy_set_segment(&ps, s, 0.5, 100, s);  /* All same util */
    }
    int greedy_same = policy_select(&ps);
    if (greedy_same >= 0 && greedy_same < 5) {
        printf("Test 7 (greedy same util): PASS\\n");
        passed++;
    } else {
        printf("Test 7 (greedy same util): FAIL\\n");
    }

    /* Test 8: Cost-benefit with high utilization segments */
    policy_init(&ps, 5, POLICY_COST_BENEFIT);
    policy_set_segment(&ps, 0, 0.99, 1000, 0);  /* High util, old age */
    policy_set_segment(&ps, 1, 0.1, 10, 1);     /* Low util, young */
    /* CB(0) = (1-0.99)*1000/(1+0.99) = 5.025 */
    /* CB(1) = (1-0.1)*10/(1+0.1) = 8.18 */
    /* Segment 1 should win */
    if (policy_select(&ps) == 1) {
        printf("Test 8 (CB high util old): PASS\\n");
        passed++;
    } else {
        printf("Test 8 (CB high util old): FAIL\\n");
    }

    /* Test 9: Policy score for edge cases */
    policy_init(&ps, 3, POLICY_COST_BENEFIT);
    policy_set_segment(&ps, 0, 1.0, 1000, 0);   /* 100% utilization - should be 0 or near 0 */
    policy_set_segment(&ps, 1, 0.0, 0, 1);      /* 0% util, 0 age */
    policy_set_segment(&ps, 2, 0.5, 500, 2);    /* 50% util, medium age */
    double score0 = policy_calc_score(&ps, 0);
    double score1 = policy_calc_score(&ps, 1);
    double score2 = policy_calc_score(&ps, 2);
    /* score0 should be 0 (full segment), score2 > score1 (more benefit) */
    if (score0 < score2 && score2 > 0) {
        printf("Test 9 (score edge cases): PASS\\n");
        passed++;
    } else {
        printf("Test 9 (score edge cases): FAIL\\n");
    }

    /* Test 10: FIFO with close creation times */
    policy_init(&ps, 10, POLICY_FIFO);
    for (int s = 0; s < 10; s++) {
        policy_set_segment(&ps, s, 0.5, 100, s * 1000);  /* Creation times: 0, 1000, 2000, ... */
    }
    if (policy_select(&ps) == 0) {  /* Oldest (creation_time 0) */
        printf("Test 10 (FIFO ordering): PASS\\n");
        passed++;
    } else {
        printf("Test 10 (FIFO ordering): FAIL\\n");
    }

    printf("Score: %d/10\\n", passed);

    /* Performance measurement */
    struct timespec perf_ts_start, perf_ts_end;
        clock_gettime(CLOCK_MONOTONIC, &perf_ts_start);
    for (int perf_i = 0; perf_i < 5000; perf_i++) {
        PolicySelector perf_ps;
        policy_init(&perf_ps, MAX_SEGMENTS, POLICY_GREEDY);
        for (int s = 0; s < MAX_SEGMENTS; s++) {
            policy_set_segment(&perf_ps, s, (double)(s % 100) / 100.0, s * 10, s);
        }
        policy_select(&perf_ps);
        policy_set_policy(&perf_ps, POLICY_COST_BENEFIT);
        policy_select(&perf_ps);
        for (int s = 0; s < MAX_SEGMENTS; s++) {
            policy_calc_score(&perf_ps, s);
        }
        policy_set_policy(&perf_ps, POLICY_FIFO);
        policy_select(&perf_ps);
    }
    clock_gettime(CLOCK_MONOTONIC, &perf_ts_end);
    double perf_time = (perf_ts_end.tv_sec - perf_ts_start.tv_sec) + (perf_ts_end.tv_nsec - perf_ts_start.tv_nsec) / 1e9;
    printf("PERF_TIME: %f\\n", perf_time);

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
            # ref_time is 0 or very small - both implementations are fast enough
            perf_score = 1.0 if student_time != float('inf') else 0.0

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
