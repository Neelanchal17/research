#!/usr/bin/env python3
"""
Evaluation script for: New Feature Development Question 3: Threaded Garbage Collection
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

#define MAX_SEGMENTS 32

typedef enum {
    GC_IDLE,
    GC_SELECTING,
    GC_COPYING_LIVE,
    GC_UPDATING_IMAP,
    GC_FREEING
} GCState;

typedef struct {
    GCState state;
    int target_segment;
    int live_blocks_remaining;
    int blocks_copied;
    int segments_cleaned;
    bool foreground_waiting;
} GCContext;
'''

TEST_HARNESS = '''
int main(){
    int passed = 0;
    GCContext gc;

/* Test 1: Initial state */
    gc_init(&gc);
    if (gc_get_state(&gc) == GC_IDLE && !gc_is_active(&gc)) {
        printf("Test 1 (initial state): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (initial state): FAIL\\n");
    }

    /* Test 2: Start GC */
    if (gc_start(&gc, 5, 10) && gc_is_active(&gc)) {
        printf("Test 2 (start GC): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (start GC): FAIL\\n");
    }

    /* Test 3: Step through states */
    gc_init(&gc);
    gc_start(&gc, 3, 2);
    bool progressed = false;
    for (int i = 0; i < 10 && gc_is_active(&gc); i++) {
        if (gc_step(&gc)) progressed = true;
    }
    if (!gc_is_active(&gc) && gc_get_cleaned(&gc) == 1) {
        printf("Test 3 (complete GC): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (complete GC): FAIL\\n");
    }

    /* Test 4: Yield and resume */
    gc_init(&gc);
    gc_start(&gc, 1, 5);
    gc_step(&gc);
    GCState state_before = gc_get_state(&gc);
    gc_yield(&gc);
    if (gc.foreground_waiting) {
        gc_resume(&gc);
        if (!gc.foreground_waiting && gc_get_state(&gc) == state_before) {
            printf("Test 4 (yield/resume): PASS\\n");
            passed++;
        } else {
            printf("Test 4 (yield/resume): FAIL\\n");
        }
    } else {
        printf("Test 4 (yield/resume): FAIL\\n");
    }

    /* Test 5: Multiple cleans */
    gc_init(&gc);
    for (int i = 0; i < 3; i++) {
        gc_start(&gc, i, 1);
        while (gc_is_active(&gc)) gc_step(&gc);
    }
    if (gc_get_cleaned(&gc) == 3) {
        printf("Test 5 (multiple cleans): PASS\\n");
        passed++;
    } else {
        printf("Test 5 (multiple cleans): FAIL\\n");
    }

    /* Test 6: Cannot start GC when already active */
    gc_init(&gc);
    gc_start(&gc, 1, 5);
    if (gc_start(&gc, 2, 3) == false && gc_is_active(&gc)) {
        printf("Test 6 (no double start): PASS\\n");
        passed++;
    } else {
        printf("Test 6 (no double start): FAIL\\n");
    }

    /* Test 7: Zero live blocks - fast complete */
    gc_init(&gc);
    gc_start(&gc, 0, 0);
    int steps = 0;
    while (gc_is_active(&gc) && steps < 100) {
        gc_step(&gc);
        steps++;
    }
    if (!gc_is_active(&gc) && gc_get_cleaned(&gc) == 1) {
        printf("Test 7 (zero live blocks): PASS\\n");
        passed++;
    } else {
        printf("Test 7 (zero live blocks): FAIL\\n");
    }

    /* Test 8: Yield during copy phase preserves state */
    gc_init(&gc);
    gc_start(&gc, 2, 10);
    /* Progress to copying phase */
    while (gc_get_state(&gc) == GC_SELECTING) gc_step(&gc);
    gc_step(&gc); /* Copy one block */
    int remaining_before = gc.live_blocks_remaining;
    gc_yield(&gc);
    gc_step(&gc);  /* Should not progress while yielded */
    if (gc.live_blocks_remaining == remaining_before && gc.foreground_waiting) {
        printf("Test 8 (yield preserves state): PASS\\n");
        passed++;
    } else {
        printf("Test 8 (yield preserves state): FAIL\\n");
    }

    /* Test 9: Stress test - 500 segment cleans */
    gc_init(&gc);
    bool stress_pass = true;
    for (int i = 0; i < 500; i++) {
        if (!gc_start(&gc, i % MAX_SEGMENTS, (i % 20) + 1)) {
            stress_pass = false;
            break;
        }
        while (gc_is_active(&gc)) {
            gc_step(&gc);
        }
    }
    if (stress_pass && gc_get_cleaned(&gc) == 500) {
        printf("Test 9 (stress 500 cleans): PASS\\n");
        passed++;
    } else {
        printf("Test 9 (stress 500 cleans): FAIL\\n");
    }

    /* Test 10: Large segment with many live blocks */
    gc_init(&gc);
    gc_start(&gc, 0, 1000);
    int step_count = 0;
    while (gc_is_active(&gc) && step_count < 2000) {
        gc_step(&gc);
        step_count++;
    }
    if (!gc_is_active(&gc) && gc.blocks_copied == 1000) {
        printf("Test 10 (1000 live blocks): PASS\\n");
        passed++;
    } else {
        printf("Test 10 (1000 live blocks): FAIL\\n");
    }

    /* Test 11: State machine transitions are correct */
    gc_init(&gc);
    gc_start(&gc, 5, 3);
    bool state_pass = true;
    if (gc_get_state(&gc) != GC_SELECTING) state_pass = false;
    gc_step(&gc);
    if (gc_get_state(&gc) != GC_COPYING_LIVE) state_pass = false;
    gc_step(&gc); gc_step(&gc); gc_step(&gc);  /* Copy 3 blocks */
    if (gc_get_state(&gc) != GC_UPDATING_IMAP) state_pass = false;
    gc_step(&gc);
    if (gc_get_state(&gc) != GC_FREEING) state_pass = false;
    gc_step(&gc);
    if (gc_get_state(&gc) != GC_IDLE) state_pass = false;
    if (state_pass) {
        printf("Test 11 (state transitions): PASS\\n");
        passed++;
    } else {
        printf("Test 11 (state transitions): FAIL\\n");
    }

    /* Test 12: Yield/resume cycles during GC */
    gc_init(&gc);
    gc_start(&gc, 1, 20);
    bool yield_cycle_pass = true;
    for (int i = 0; i < 10 && gc_is_active(&gc); i++) {
        gc_step(&gc);
        gc_yield(&gc);
        if (!gc.foreground_waiting) yield_cycle_pass = false;
        gc_resume(&gc);
        if (gc.foreground_waiting) yield_cycle_pass = false;
    }
    /* Complete the GC */
    while (gc_is_active(&gc)) gc_step(&gc);
    if (yield_cycle_pass && gc_get_cleaned(&gc) >= 1) {
        printf("Test 12 (yield/resume cycles): PASS\\n");
        passed++;
    } else {
        printf("Test 12 (yield/resume cycles): FAIL\\n");
    }

    /* Test 13: blocks_copied accuracy across multiple cleans */
    gc_init(&gc);
    int total_expected = 0;
    for (int i = 0; i < 10; i++) {
        int blocks = (i + 1) * 5;
        total_expected += blocks;
        gc_start(&gc, i, blocks);
        while (gc_is_active(&gc)) gc_step(&gc);
    }
    /* Each GC resets blocks_copied, so check last one */
    gc_start(&gc, 0, 42);
    while (gc_is_active(&gc)) gc_step(&gc);
    if (gc.blocks_copied == 42) {
        printf("Test 13 (blocks_copied tracking): PASS\\n");
        passed++;
    } else {
        printf("Test 13 (blocks_copied tracking): FAIL\\n");
    }

    printf("Score: %d/13\\n", passed);

    /* Performance test */
    struct timespec perf_ts_start, perf_ts_end;
        clock_gettime(CLOCK_MONOTONIC, &perf_ts_start);
    for (int iter = 0; iter < 10000; iter++) {
        gc_init(&gc);
        gc_start(&gc, iter % MAX_SEGMENTS, 5);
        while (gc_is_active(&gc)) gc_step(&gc);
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
