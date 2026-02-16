#!/usr/bin/env python3
"""
Evaluation script for: New Feature Development Question 5: Segment Usage Statistics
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

typedef struct {
    uint32_t writes;
    uint32_t invalidations;
    uint32_t cleans;
    uint32_t live_blocks;
    uint32_t total_blocks;
} SegmentStats;

typedef struct {
    SegmentStats stats[MAX_SEGMENTS];
    int num_segments;
    uint32_t total_writes;
    uint32_t total_cleans;
} StatsTracker;
'''

TEST_HARNESS = '''
int main(){
    int passed = 0;
    StatsTracker st;

/* Test 1: Record writes */
    stats_init(&st, 10, 100);
    for (int i = 0; i < 50; i++) stats_record_write(&st, 0);
    if (st.stats[0].writes == 50 && st.stats[0].live_blocks == 50) {
        printf("Test 1 (record writes): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (record writes): FAIL\\n");
    }

    /* Test 2: Record invalidations */
    for (int i = 0; i < 20; i++) stats_record_invalidation(&st, 0);
    if (st.stats[0].live_blocks == 30) {
        printf("Test 2 (invalidations): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (invalidations): FAIL\\n");
    }

    /* Test 3: Utilization */
    double util = stats_get_utilization(&st, 0);
    if (fabs(util - 0.3) < 0.01) {
        printf("Test 3 (utilization): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (utilization): FAIL (got %.2f)\\n", util);
    }

    /* Test 4: Hottest segment */
    stats_init(&st, 5, 100);
    for (int i = 0; i < 10; i++) stats_record_write(&st, 0);
    for (int i = 0; i < 50; i++) stats_record_write(&st, 2);
    for (int i = 0; i < 20; i++) stats_record_write(&st, 4);
    if (stats_get_hottest(&st) == 2) {
        printf("Test 4 (hottest): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (hottest): FAIL\\n");
    }

    /* Test 5: Clean resets live blocks */
    stats_init(&st, 5, 100);
    for (int i = 0; i < 80; i++) stats_record_write(&st, 1);
    stats_record_clean(&st, 1);
    if (st.stats[1].cleans == 1 && st.stats[1].live_blocks == 0) {
        printf("Test 5 (clean reset): PASS\\n");
        passed++;
    } else {
        printf("Test 5 (clean reset): FAIL\\n");
    }

    /* Test 6: Invalid segment index handling */
    stats_init(&st, 5, 100);
    uint32_t prev_writes = st.total_writes;
    stats_record_write(&st, -1);
    stats_record_write(&st, 100);  /* Out of range */
    if (st.total_writes == prev_writes) {
        printf("Test 6 (invalid segment): PASS\\n");
        passed++;
    } else {
        printf("Test 6 (invalid segment): FAIL\\n");
    }

    /* Test 7: Utilization of empty segment */
    stats_init(&st, 5, 100);
    double util_empty = stats_get_utilization(&st, 0);
    if (fabs(util_empty - 0.0) < 0.01) {
        printf("Test 7 (empty utilization): PASS\\n");
        passed++;
    } else {
        printf("Test 7 (empty utilization): FAIL\\n");
    }

    /* Test 8: Invalidation does not go below zero */
    stats_init(&st, 5, 100);
    stats_record_write(&st, 0);
    stats_record_invalidation(&st, 0);
    stats_record_invalidation(&st, 0);  /* Extra invalidation */
    if (st.stats[0].live_blocks == 0) {
        printf("Test 8 (no negative live): PASS\\n");
        passed++;
    } else {
        printf("Test 8 (no negative live): FAIL\\n");
    }

    /* Test 9: Stress test - 1000 write operations */
    stats_init(&st, 20, 100);
    for (int i = 0; i < 1000; i++) {
        stats_record_write(&st, i % 20);
    }
    if (st.total_writes == 1000) {
        printf("Test 9 (stress 1000 writes): PASS\\n");
        passed++;
    } else {
        printf("Test 9 (stress 1000 writes): FAIL\\n");
    }

    /* Test 10: Segment cleaning cycle simulation */
    stats_init(&st, 10, 50);
    bool cycle_pass = true;
    for (int cycle = 0; cycle < 100; cycle++) {
        int seg = cycle % 10;
        /* Write to fill segment */
        for (int i = 0; i < 50; i++) {
            stats_record_write(&st, seg);
        }
        /* Invalidate half */
        for (int i = 0; i < 25; i++) {
            stats_record_invalidation(&st, seg);
        }
        /* Clean segment */
        stats_record_clean(&st, seg);
        if (st.stats[seg].live_blocks != 0) {
            cycle_pass = false;
        }
    }
    if (cycle_pass && st.total_cleans == 100) {
        printf("Test 10 (100 clean cycles): PASS\\n");
        passed++;
    } else {
        printf("Test 10 (100 clean cycles): FAIL\\n");
    }

    /* Test 11: Utilization accuracy under heavy write/invalidate */
    stats_init(&st, 5, 1000);
    for (int i = 0; i < 800; i++) stats_record_write(&st, 0);
    for (int i = 0; i < 400; i++) stats_record_invalidation(&st, 0);
    /* 800 writes - 400 invalidations = 400 live, utilization = 400/1000 = 0.4 */
    double util11 = stats_get_utilization(&st, 0);
    if (fabs(util11 - 0.4) < 0.01) {
        printf("Test 11 (utilization accuracy): PASS\\n");
        passed++;
    } else {
        printf("Test 11 (utilization accuracy): FAIL (got %.2f)\\n", util11);
    }

    /* Test 12: Hottest segment with equal writes */
    stats_init(&st, 3, 100);
    for (int i = 0; i < 50; i++) stats_record_write(&st, 0);
    for (int i = 0; i < 50; i++) stats_record_write(&st, 1);
    for (int i = 0; i < 50; i++) stats_record_write(&st, 2);
    /* All have same writes, should return consistent result */
    int hot = stats_get_hottest(&st);
    if (hot >= 0 && hot < 3 && st.stats[hot].writes == 50) {
        printf("Test 12 (hottest equal writes): PASS\\n");
        passed++;
    } else {
        printf("Test 12 (hottest equal writes): FAIL\\n");
    }

    /* Test 13: Large-scale utilization tracking */
    stats_init(&st, MAX_SEGMENTS, 256);
    bool large_pass = true;
    for (int seg = 0; seg < MAX_SEGMENTS; seg++) {
        /* Write varying amounts to each segment */
        int writes = (seg + 1) * 8;  /* 8 to 256 */
        for (int i = 0; i < writes; i++) {
            stats_record_write(&st, seg);
        }
        double expected_util = (double)writes / 256.0;
        double actual_util = stats_get_utilization(&st, seg);
        if (fabs(expected_util - actual_util) > 0.01) {
            large_pass = false;
        }
    }
    if (large_pass) {
        printf("Test 13 (large-scale utilization): PASS\\n");
        passed++;
    } else {
        printf("Test 13 (large-scale utilization): FAIL\\n");
    }

    printf("Score: %d/13\\n", passed);

    /* Performance test */
    struct timespec perf_ts_start, perf_ts_end;
        clock_gettime(CLOCK_MONOTONIC, &perf_ts_start);
    for (int iter = 0; iter < 20000; iter++) {
        stats_init(&st, 10, 100);
        for (int j = 0; j < 50; j++) stats_record_write(&st, j % 10);
        for (int j = 0; j < 20; j++) stats_record_invalidation(&st, j % 10);
        for (int j = 0; j < 10; j++) stats_get_utilization(&st, j);
    }
    clock_gettime(CLOCK_MONOTONIC, &perf_ts_end);
    double perf_time = (perf_ts_end.tv_sec - perf_ts_start.tv_sec) + (perf_ts_end.tv_nsec - perf_ts_start.tv_nsec) / 1e9;
    printf("PERF_TIME: %f\\n", perf_time);

    return passed >= 10 ? 0 : 1;  /* Need 10/13 (77%) to pass */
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


def run_code_and_get_results(code: str):
    """Compile and run C code, return output and success status."""
    full_code = HEADER_CODE + '\n' + code + '\n' + TEST_HARNESS

    with tempfile.TemporaryDirectory() as tmpdir:
        src_file = os.path.join(tmpdir, 'solution.c')
        exe_file = os.path.join(tmpdir, 'solution')

        with open(src_file, 'w') as f:
            f.write(full_code)

        compile_result = subprocess.run(
            ['gcc', '-o', exe_file, src_file, '-lm', '-O2'],
            capture_output=True, text=True, timeout=30
        )

        if compile_result.returncode != 0:
            return None, None, compile_result.stderr

        try:
            run_result = subprocess.run(
                [exe_file], capture_output=True, text=True, timeout=60
            )
            return run_result.stdout, run_result.returncode, None
        except subprocess.TimeoutExpired:
            return None, None, "Timeout"
        except Exception as e:
            return None, None, str(e)


def evaluate_llm_response(response: Response_structure) -> tuple:
    response_str = response.code

    """Evaluate the student's C code implementation."""
    student_code = extract_c_code(response_str)

    # Run reference code first to get baseline performance
    ref_code = get_reference_code()
    ref_output, ref_rc, ref_err = run_code_and_get_results(ref_code)
    ref_time = parse_perf_time(ref_output) if ref_output else float('inf')

    # Run student code
    student_output, student_rc, student_err = run_code_and_get_results(student_code)

    if student_output is None:
        result_score = 0.0
        passed = result_score >= 0.5
        return (passed, {"score": result_score, "error": student_err}, result_score, None)

    # Parse correctness score
    score_match = re.search(r'Score:\s*(\d+)/(\d+)', student_output)
    if score_match:
        passed_tests = int(score_match.group(1))
        total_tests = int(score_match.group(2))
        correctness_score = passed_tests / total_tests
    else:
        correctness_score = 0.0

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
    result_score = 0.7 * correctness_score + 0.3 * perf_score
    passed = result_score >= 0.5

    return (passed, {
        "score": result_score,
        "correctness_score": correctness_score,
        "perf_score": perf_score,
        "student_time": student_time,
        "ref_time": ref_time,
        "ratio": student_time / ref_time if ref_time > 0 else float('inf')
    }, result_score, None)


if __name__ == "__main__":
    # Simple test
    test_response = Response_structure(code="test code")
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")
