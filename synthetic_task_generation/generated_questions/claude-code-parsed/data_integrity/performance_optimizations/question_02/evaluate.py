#!/usr/bin/env python3
"""
Evaluation script for: Performance Optimizations Question 2: Parallel Scrubbing Scheduler
Evaluates C implementation of parallel disk scrubbing scheduler.
Uses 70% correctness + 30% performance scoring.
"""

import sys
import os
import subprocess
import tempfile
import re

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from output_structure import Response_structure


HEADER_CODE = """
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdbool.h>
#include <stdint.h>
#include <time.h>

#define MAX_DISKS 64

/* Scrub scheduler structure */
typedef struct {
    int num_disks;
    int max_parallel;
    int error_counts[MAX_DISKS];
    bool scrubbed[MAX_DISKS];
} ScrubScheduler;

/* Function prototypes - student must implement these */
void scrub_scheduler_init(ScrubScheduler *scheduler, int num_disks, int max_parallel);
int get_current_parallelism(ScrubScheduler *scheduler, int current_hour);
void record_disk_error(ScrubScheduler *scheduler, int disk_id);
int get_next_disk_to_scrub(ScrubScheduler *scheduler);
void mark_disk_scrubbed(ScrubScheduler *scheduler, int disk_id);
double calculate_estimated_time(ScrubScheduler *scheduler, double hours_per_disk);

"""

TEST_HARNESS = """
__STUDENT_CODE__

int main() {
    int passed = 0;
    int total = 7;

    /* Test 1: Initialization */
    ScrubScheduler s1;
    scrub_scheduler_init(&s1, 24, 4);
    bool init_ok = (s1.num_disks == 24 && s1.max_parallel == 4);
    for (int i = 0; i < 24 && init_ok; i++) {
        if (s1.error_counts[i] != 0 || s1.scrubbed[i] != false) init_ok = false;
    }
    if (init_ok) {
        printf("Test 1 PASSED: Initialization correct\\n");
        passed++;
    } else {
        printf("Test 1 FAILED: Initialization incorrect\\n");
    }

    /* Test 2: Parallelism during business hours */
    int para_biz = get_current_parallelism(&s1, 12);  /* noon */
    if (para_biz == 2) {
        printf("Test 2 PASSED: Business hours parallelism = %d\\n", para_biz);
        passed++;
    } else {
        printf("Test 2 FAILED: Expected 2, got %d\\n", para_biz);
    }

    /* Test 3: Parallelism during off-peak */
    int para_off = get_current_parallelism(&s1, 22);  /* 10pm */
    if (para_off == 4) {
        printf("Test 3 PASSED: Off-peak parallelism = %d\\n", para_off);
        passed++;
    } else {
        printf("Test 3 FAILED: Expected 4, got %d\\n", para_off);
    }

    /* Test 4: Error recording and prioritization */
    ScrubScheduler s2;
    scrub_scheduler_init(&s2, 5, 2);
    record_disk_error(&s2, 2);
    record_disk_error(&s2, 2);
    record_disk_error(&s2, 4);
    record_disk_error(&s2, 4);
    record_disk_error(&s2, 4);
    record_disk_error(&s2, 1);
    /* Disk 4 has 3 errors, disk 2 has 2, disk 1 has 1 */
    int next = get_next_disk_to_scrub(&s2);
    if (next == 4) {
        printf("Test 4 PASSED: Highest error disk selected first (%d)\\n", next);
        passed++;
    } else {
        printf("Test 4 FAILED: Expected disk 4, got %d\\n", next);
    }

    /* Test 5: Marking disks as scrubbed */
    mark_disk_scrubbed(&s2, 4);
    int next2 = get_next_disk_to_scrub(&s2);
    if (next2 == 2) {
        printf("Test 5 PASSED: After scrubbing disk 4, next is disk 2\\n");
        passed++;
    } else {
        printf("Test 5 FAILED: Expected disk 2, got %d\\n", next2);
    }

    /* Test 6: All disks scrubbed */
    ScrubScheduler s3;
    scrub_scheduler_init(&s3, 3, 2);
    mark_disk_scrubbed(&s3, 0);
    mark_disk_scrubbed(&s3, 1);
    mark_disk_scrubbed(&s3, 2);
    int next3 = get_next_disk_to_scrub(&s3);
    if (next3 == -1) {
        printf("Test 6 PASSED: Returns -1 when all scrubbed\\n");
        passed++;
    } else {
        printf("Test 6 FAILED: Expected -1, got %d\\n", next3);
    }

    /* Test 7: Estimated time calculation */
    ScrubScheduler s4;
    scrub_scheduler_init(&s4, 24, 4);
    double est_time = calculate_estimated_time(&s4, 7.0);
    /* Expected: With 24 disks, 7 hours each:
     * Business hours (10h): parallelism 2 -> process rate = 2 disks per 7h
     * Off-peak (14h): parallelism 4 -> process rate = 4 disks per 7h
     * Per day effective processing:
     *   Business: 10/7 * 2 = 2.86 disks
     *   Off-peak: 14/7 * 4 = 8 disks
     *   Total per day: ~10.86 disks
     * 24 disks / 10.86 = ~2.2 days = ~53 hours
     * Allow range 45-65 hours for reasonable estimates */
    if (est_time >= 45.0 && est_time <= 70.0) {
        printf("Test 7 PASSED: Estimated time = %.1f hours\\n", est_time);
        passed++;
    } else {
        printf("Test 7 FAILED: Estimated time %.1f out of range [45-70]\\n", est_time);
    }

    printf("Score: %d/%d\\n", passed, total);

    /* Performance test */
    struct timespec perf_ts_start, perf_ts_end;
        clock_gettime(CLOCK_MONOTONIC, &perf_ts_start);
    volatile int dummy = 0;
    for (int iter = 0; iter < 50000; iter++) {
        ScrubScheduler ps;
        scrub_scheduler_init(&ps, 24, 4);
        for (int i = 0; i < 24; i++) {
            for (int e = 0; e < (i % 5); e++) {
                record_disk_error(&ps, i);
            }
        }
        while (get_next_disk_to_scrub(&ps) != -1) {
            int d = get_next_disk_to_scrub(&ps);
            mark_disk_scrubbed(&ps, d);
            dummy += d;
        }
    }
    clock_gettime(CLOCK_MONOTONIC, &perf_ts_end);

    double perf_time = (perf_ts_end.tv_sec - perf_ts_start.tv_sec) + (perf_ts_end.tv_nsec - perf_ts_start.tv_nsec) / 1e9;
    printf("PERF_TIME: %f\\n", perf_time);

    return 0;
}
"""


def get_reference_code():
    """Return the reference implementation for performance comparison."""
    ref_answer_dir = os.path.join(os.path.dirname(__file__), 'ref_answer')
    sys.path.insert(0, ref_answer_dir)
    import importlib.util
    spec = importlib.util.spec_from_file_location("ref_answer", os.path.join(ref_answer_dir, "ref_answer.py"))
    ref_module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(ref_module)
    return ref_module.get_reference_answer()


def parse_perf_time(output):
    """Extract PERF_TIME value from program output."""
    match = re.search(r'PERF_TIME:\s*([0-9.]+)', output)
    if match:
        return float(match.group(1))
    return None


def evaluate_llm_response(response: Response_structure) -> tuple:
    """Evaluate the C code implementation."""

    student_code = response.code

    # Check for common issues
    if not student_code or len(student_code.strip()) < 50:
        return (False, {"error": "Code too short or empty"}, 0.0, None)

    # Remove markdown code blocks if present
    student_code = re.sub(r'```c\s*', '', student_code)
    student_code = re.sub(r'```\s*', '', student_code)

    # Remove any #include statements from student code (we provide them)
    student_code = re.sub(r'#include\s*<[^>]+>\s*\n?', '', student_code)
    student_code = re.sub(r'#include\s*"[^"]+"\s*\n?', '', student_code)

    # Build complete program
    full_program = HEADER_CODE + TEST_HARNESS.replace("__STUDENT_CODE__", student_code)

    results = {
        "compilation": False,
        "correctness_score": 0.0,
        "performance_score": 0.0,
        "tests_passed": 0,
        "tests_total": 7,
        "perf_time": None,
        "ref_perf_time": None,
        "error": None
    }

    try:
        with tempfile.TemporaryDirectory() as tmpdir:
            src_file = os.path.join(tmpdir, "test.c")
            exe_file = os.path.join(tmpdir, "test")

            with open(src_file, 'w') as f:
                f.write(full_program)

            # Compile
            compile_result = subprocess.run(
                ["gcc", "-O2", "-o", exe_file, src_file, "-lm"],
                capture_output=True,
                text=True,
                timeout=30
            )

            if compile_result.returncode != 0:
                results["error"] = f"Compilation failed: {compile_result.stderr[:500]}"
                return (False, results, 0.0, None)

            results["compilation"] = True

            # Run student code
            run_result = subprocess.run(
                [exe_file],
                capture_output=True,
                text=True,
                timeout=60
            )

            output = run_result.stdout
            results["output"] = output[:2000]

            # Parse test results
            score_match = re.search(r'Score:\s*(\d+)/(\d+)', output)
            if score_match:
                passed = int(score_match.group(1))
                total = int(score_match.group(2))
                results["tests_passed"] = passed
                results["tests_total"] = total
                results["correctness_score"] = passed / total if total > 0 else 0.0

            # Parse performance
            results["perf_time"] = parse_perf_time(output)

            # Get reference performance
            ref_code = get_reference_code()
            ref_code = re.sub(r'```c\s*', '', ref_code)
            ref_code = re.sub(r'```\s*', '', ref_code)
            ref_code = re.sub(r'#include\s*<[^>]+>\s*\n?', '', ref_code)
            ref_code = re.sub(r'#include\s*"[^"]+"\s*\n?', '', ref_code)

            ref_program = HEADER_CODE + TEST_HARNESS.replace("__STUDENT_CODE__", ref_code)
            ref_src = os.path.join(tmpdir, "ref.c")
            ref_exe = os.path.join(tmpdir, "ref")

            with open(ref_src, 'w') as f:
                f.write(ref_program)

            ref_compile = subprocess.run(
                ["gcc", "-O2", "-o", ref_exe, ref_src, "-lm"],
                capture_output=True,
                text=True,
                timeout=30
            )

            if ref_compile.returncode == 0:
                ref_run = subprocess.run(
                    [ref_exe],
                    capture_output=True,
                    text=True,
                    timeout=60
                )
                results["ref_perf_time"] = parse_perf_time(ref_run.stdout)

            # Calculate performance score
            if results["perf_time"] and results["ref_perf_time"]:
                ratio = results["ref_perf_time"] / results["perf_time"]
                results["performance_score"] = min(1.0, ratio)
            elif results["perf_time"]:
                results["performance_score"] = 0.5

            # Final score: 70% correctness + 30% performance
            final_score = 0.7 * results["correctness_score"] + 0.3 * results["performance_score"]

            _passed = final_score >= 0.5
            return (_passed, results, final_score, None)

    except subprocess.TimeoutExpired:
        results["error"] = "Execution timed out"
        return (False, results, 0.0, None)
    except Exception as e:
        results["error"] = str(e)
        return (False, results, 0.0, None)


if __name__ == "__main__":
    # Test with reference answer
    sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'ref_answer'))
    from ref_answer import get_reference_answer_response_structure

    ref_response = get_reference_answer_response_structure()
    passed, details, score, _ = evaluate_llm_response(ref_response)

    print(f"Reference answer test:")
    print(f"  Passed: {passed}")
    print(f"  Score: {score:.2f}")
    print(f"  Details: {details}")
