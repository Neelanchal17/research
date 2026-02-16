#!/usr/bin/env python3
"""
Evaluation script for: Performance Optimizations Question 7: Selective Scrubbing
Compiles and runs the student's C code with the test harness.
Scoring: 70% correctness + 30% performance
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
#include <stdlib.h>
#include <string.h>
#include <stdbool.h>
#include <time.h>

#define MAX_ZONES 128
#define ZONE_SIZE_GB 1

typedef uint64_t u64;
typedef uint32_t u32;

typedef enum {
    TEMP_HOT,
    TEMP_WARM,
    TEMP_COLD,
    TEMP_ERROR
} ZoneTemperature;

typedef struct {
    u64 zone_id;
    u64 start_offset;
    u64 end_offset;
    u64 last_access_time;
    u64 last_scrub_time;
    u32 error_count;
    ZoneTemperature temp;
    bool needs_scrub;
} ScrubZone;

typedef struct {
    ScrubZone zones[MAX_ZONES];
    int zone_count;
    u64 current_time;
} SelectiveScrubber;

#define HOUR_SECS  3600
#define DAY_SECS   86400
#define WEEK_SECS  604800
#define MONTH_SECS 2592000
'''

TEST_HARNESS = '''
int main() {
    int passed = 0;
    SelectiveScrubber ss;
    u64 base_time = 1000000000;  /* Base timestamp */

    /* Test 1: Initialize scrubber */
    scrub_init(&ss, base_time);
    if (ss.zone_count == 0 && ss.current_time == base_time) {
        printf("Test 1 (init): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (init): FAIL\\n");
    }

    /* Test 2: Add zones */
    bool added = scrub_add_zone(&ss, 100, 0, 1000000);
    scrub_add_zone(&ss, 101, 1000000, 2000000);
    scrub_add_zone(&ss, 102, 2000000, 3000000);
    if (added && ss.zone_count == 3) {
        printf("Test 2 (add zones): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (add zones): FAIL\\n");
    }

    /* Test 3: Hot zone categorization (recently accessed) */
    scrub_record_access(&ss, 100);  /* Access now */
    scrub_categorize_zone(&ss, &ss.zones[0]);
    if (ss.zones[0].temp == TEMP_HOT) {
        printf("Test 3 (hot categorization): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (hot categorization): FAIL\\n");
    }

    /* Test 4: Cold zone categorization (old access) */
    ss.zones[1].last_access_time = base_time - (40 * DAY_SECS);  /* 40 days ago */
    scrub_categorize_zone(&ss, &ss.zones[1]);
    if (ss.zones[1].temp == TEMP_COLD) {
        printf("Test 4 (cold categorization): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (cold categorization): FAIL (got %d)\\n", ss.zones[1].temp);
    }

    /* Test 5: Error zone takes priority */
    scrub_record_error(&ss, 102);
    scrub_categorize_zone(&ss, &ss.zones[2]);
    if (ss.zones[2].temp == TEMP_ERROR) {
        printf("Test 5 (error priority): PASS\\n");
        passed++;
    } else {
        printf("Test 5 (error priority): FAIL\\n");
    }

    /* Test 6: Hot zones should not be scrubbed */
    ss.zones[0].last_scrub_time = 0;  /* Never scrubbed */
    scrub_categorize_zone(&ss, &ss.zones[0]);
    bool should = scrub_should_scrub(&ss, &ss.zones[0]);
    if (!should) {
        printf("Test 6 (hot skip): PASS\\n");
        passed++;
    } else {
        printf("Test 6 (hot skip): FAIL\\n");
    }

    /* Test 7: Cold zone needs scrub after week */
    ss.zones[1].last_scrub_time = base_time - (8 * DAY_SECS);  /* 8 days ago */
    scrub_categorize_zone(&ss, &ss.zones[1]);
    should = scrub_should_scrub(&ss, &ss.zones[1]);
    if (should) {
        printf("Test 7 (cold needs scrub): PASS\\n");
        passed++;
    } else {
        printf("Test 7 (cold needs scrub): FAIL\\n");
    }

    /* Test 8: Get pending zones */
    scrub_init(&ss, base_time);
    for (int i = 0; i < 10; i++) {
        scrub_add_zone(&ss, i, i * 1000000, (i + 1) * 1000000);
        ss.zones[i].last_access_time = base_time - (50 * DAY_SECS);  /* All cold */
        ss.zones[i].last_scrub_time = base_time - (10 * DAY_SECS);   /* Need scrub */
    }
    u64 pending[20];
    int pending_count = scrub_get_pending(&ss, pending, 20);
    if (pending_count == 10) {
        printf("Test 8 (get pending): PASS\\n");
        passed++;
    } else {
        printf("Test 8 (get pending): FAIL (got %d)\\n", pending_count);
    }

    /* Test 9: Mark complete updates time */
    scrub_mark_complete(&ss, 0);
    if (ss.zones[0].last_scrub_time == base_time && !ss.zones[0].needs_scrub) {
        printf("Test 9 (mark complete): PASS\\n");
        passed++;
    } else {
        printf("Test 9 (mark complete): FAIL\\n");
    }

    /* Test 10: Warm zone categorization */
    scrub_init(&ss, base_time);
    scrub_add_zone(&ss, 200, 0, 1000000);
    ss.zones[0].last_access_time = base_time - (3 * DAY_SECS);  /* 3 days ago = warm */
    scrub_categorize_zone(&ss, &ss.zones[0]);
    if (ss.zones[0].temp == TEMP_WARM) {
        printf("Test 10 (warm categorization): PASS\\n");
        passed++;
    } else {
        printf("Test 10 (warm categorization): FAIL (got %d)\\n", ss.zones[0].temp);
    }

    printf("Score: %d/10\\n", passed);

    /* Performance measurement */
    struct timespec perf_ts_start, perf_ts_end;
        clock_gettime(CLOCK_MONOTONIC, &perf_ts_start);

    for (int iter = 0; iter < 5000; iter++) {
        SelectiveScrubber perf_ss;
        scrub_init(&perf_ss, base_time + iter);

        /* Add many zones */
        for (int i = 0; i < MAX_ZONES; i++) {
            scrub_add_zone(&perf_ss, i, i * 1000000, (i + 1) * 1000000);
        }

        /* Simulate mixed workload */
        for (int i = 0; i < MAX_ZONES; i++) {
            if (i % 4 == 0) {
                scrub_record_access(&perf_ss, i);  /* 25% hot */
            } else if (i % 4 == 1) {
                perf_ss.zones[i].last_access_time = base_time - (3 * DAY_SECS);  /* 25% warm */
            } else if (i % 4 == 2) {
                perf_ss.zones[i].last_access_time = base_time - (40 * DAY_SECS);  /* 25% cold */
            } else {
                scrub_record_error(&perf_ss, i);  /* 25% error */
            }
            perf_ss.zones[i].last_scrub_time = base_time - (10 * DAY_SECS);
        }

        /* Get pending and complete some */
        u64 perf_pending[MAX_ZONES];
        int count = scrub_get_pending(&perf_ss, perf_pending, MAX_ZONES);
        for (int i = 0; i < count && i < 10; i++) {
            scrub_mark_complete(&perf_ss, perf_pending[i]);
        }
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
