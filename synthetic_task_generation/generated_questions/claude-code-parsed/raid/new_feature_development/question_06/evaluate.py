#!/usr/bin/env python3
"""
Evaluation script for: RAID I/O Priority Scheduling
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

#define MAX_REQUESTS 16
#define BLOCK_SIZE 8

typedef enum {
    PRIO_CRITICAL = 0,
    PRIO_HIGH = 1,
    PRIO_NORMAL = 2,
    PRIO_LOW = 3
} IOPriority;

typedef enum {
    IO_READ,
    IO_WRITE
} IOType;

typedef struct {
    int id;
    IOType type;
    int stripe;
    int disk;
    IOPriority priority;
    int age;
    bool completed;
    uint8_t data[BLOCK_SIZE];
} IORequest;

typedef struct {
    IORequest queue[MAX_REQUESTS];
    int queue_size;
    int next_id;
    int completed_count;
    int total_submitted;
} PriorityScheduler;

__STUDENT_CODE__

int main() {
    PriorityScheduler sched;
    uint8_t data[BLOCK_SIZE] = {0};
    int passed = 0;

    /* Test 1: Submit and retrieve request */
    sched_init(&sched);
    int id = sched_submit(&sched, IO_READ, 0, 0, PRIO_NORMAL, data);

    IORequest *req = sched_next(&sched);
    if (req != NULL && req->id == id) {
        printf("Test 1 (submit/next): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (submit/next): FAIL\\n");
    }

    /* Test 2: Higher priority served first */
    sched_init(&sched);
    int low_id = sched_submit(&sched, IO_READ, 0, 0, PRIO_LOW, data);
    int high_id = sched_submit(&sched, IO_READ, 1, 0, PRIO_HIGH, data);

    req = sched_next(&sched);
    if (req != NULL && req->id == high_id) {
        printf("Test 2 (priority order): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (priority order): FAIL\\n");
    }

    /* Test 3: Complete removes from queue */
    sched_init(&sched);
    id = sched_submit(&sched, IO_WRITE, 0, 0, PRIO_NORMAL, data);
    sched_complete(&sched, id);

    if (sched_queue_depth(&sched, PRIO_NORMAL) == 0) {
        printf("Test 3 (complete): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (complete): FAIL\\n");
    }

    /* Test 4: Aging promotes low priority */
    sched_init(&sched);
    low_id = sched_submit(&sched, IO_READ, 0, 0, PRIO_LOW, data);

    /* Age many times */
    for (int i = 0; i < 10; i++) {
        sched_age_requests(&sched);
    }

    high_id = sched_submit(&sched, IO_READ, 1, 0, PRIO_HIGH, data);

    /* Aged low priority should now compete with high */
    req = sched_next(&sched);
    if (req != NULL && req->id == low_id) {
        printf("Test 4 (aging): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (aging): FAIL\\n");
    }

    /* Test 5: Critical priority always first */
    sched_init(&sched);
    sched_submit(&sched, IO_READ, 0, 0, PRIO_HIGH, data);
    sched_submit(&sched, IO_WRITE, 1, 0, PRIO_NORMAL, data);
    int crit_id = sched_submit(&sched, IO_READ, 2, 0, PRIO_CRITICAL, data);

    req = sched_next(&sched);
    if (req != NULL && req->id == crit_id) {
        printf("Test 5 (critical first): PASS\\n");
        passed++;
    } else {
        printf("Test 5 (critical first): FAIL\\n");
    }

    /* Test 6: Queue depth by priority */
    sched_init(&sched);
    sched_submit(&sched, IO_READ, 0, 0, PRIO_LOW, data);
    sched_submit(&sched, IO_READ, 1, 0, PRIO_LOW, data);
    sched_submit(&sched, IO_READ, 2, 0, PRIO_HIGH, data);
    sched_submit(&sched, IO_READ, 3, 0, PRIO_NORMAL, data);
    sched_submit(&sched, IO_READ, 4, 0, PRIO_NORMAL, data);

    int low_depth = sched_queue_depth(&sched, PRIO_LOW);
    int normal_depth = sched_queue_depth(&sched, PRIO_NORMAL);
    int high_depth = sched_queue_depth(&sched, PRIO_HIGH);

    if (low_depth == 2 && normal_depth == 2 && high_depth == 1) {
        printf("Test 6 (queue depth): PASS\\n");
        passed++;
    } else {
        printf("Test 6 (queue depth): FAIL\\n");
    }

    /* Test 7: Multiple completions maintain order */
    sched_init(&sched);
    int id1 = sched_submit(&sched, IO_READ, 0, 0, PRIO_NORMAL, data);
    int id2 = sched_submit(&sched, IO_READ, 1, 0, PRIO_NORMAL, data);
    int id3 = sched_submit(&sched, IO_READ, 2, 0, PRIO_NORMAL, data);

    req = sched_next(&sched);
    int first_id = req ? req->id : -1;
    sched_complete(&sched, first_id);

    req = sched_next(&sched);
    int second_id = req ? req->id : -1;
    sched_complete(&sched, second_id);

    req = sched_next(&sched);
    int third_id = req ? req->id : -1;

    if (first_id == id1 && second_id == id2 && third_id == id3) {
        printf("Test 7 (fifo within priority): PASS\\n");
        passed++;
    } else {
        printf("Test 7 (fifo within priority): FAIL\\n");
    }

    /* Test 8: Stress test - fill queue and process all */
    sched_init(&sched);
    bool stress_ok = true;
    for (int i = 0; i < MAX_REQUESTS; i++) {
        int ret = sched_submit(&sched, IO_READ, i, 0, i % 4, data);
        if (ret < 0) {
            stress_ok = false;
            break;
        }
    }

    /* Process all - critical first, then high, etc */
    int last_prio = -1;
    while (stress_ok) {
        req = sched_next(&sched);
        if (req == NULL) break;

        /* Effective priority should be non-decreasing (lower is higher priority) */
        int eff_prio = req->priority - (req->age / 3);
        if (eff_prio < 0) eff_prio = 0;

        if (last_prio > 0 && eff_prio < last_prio - 1) {
            /* Allow some variance due to aging */
            stress_ok = false;
        }
        last_prio = eff_prio;
        sched_complete(&sched, req->id);
    }

    if (stress_ok) {
        printf("Test 8 (stress full queue): PASS\\n");
        passed++;
    } else {
        printf("Test 8 (stress full queue): FAIL\\n");
    }

    /* Test 9: Mixed read/write operations */
    sched_init(&sched);
    sched_submit(&sched, IO_READ, 0, 0, PRIO_HIGH, data);
    sched_submit(&sched, IO_WRITE, 1, 0, PRIO_HIGH, data);
    sched_submit(&sched, IO_READ, 2, 0, PRIO_HIGH, data);

    /* Should get all three with proper types */
    int reads = 0, writes = 0;
    for (int i = 0; i < 3; i++) {
        req = sched_next(&sched);
        if (req != NULL) {
            if (req->type == IO_READ) reads++;
            else if (req->type == IO_WRITE) writes++;
            sched_complete(&sched, req->id);
        }
    }

    if (reads == 2 && writes == 1) {
        printf("Test 9 (mixed read/write): PASS\\n");
        passed++;
    } else {
        printf("Test 9 (mixed read/write): FAIL\\n");
    }

    /* Test 10: Aging eventually promotes very old low priority */
    sched_init(&sched);
    low_id = sched_submit(&sched, IO_READ, 0, 0, PRIO_LOW, data);

    /* Age significantly */
    for (int i = 0; i < 30; i++) {
        sched_age_requests(&sched);
    }

    /* Submit critical request */
    int crit_id2 = sched_submit(&sched, IO_READ, 1, 0, PRIO_CRITICAL, data);

    /* Aged low should have effective priority <= 0 (CRITICAL level) */
    req = sched_next(&sched);
    /* Either the aged low or critical should be returned first */
    /* After 30 aging cycles at /3 = 10 priority boost, PRIO_LOW(3) - 10 = -7 < PRIO_CRITICAL(0) */
    if (req != NULL && req->id == low_id) {
        printf("Test 10 (heavy aging promotes): PASS\\n");
        passed++;
    } else {
        printf("Test 10 (heavy aging promotes): FAIL\\n");
    }

    /* Test 11: Queue depth returns correct count per priority */
    sched_init(&sched);
    for (int i = 0; i < 5; i++) sched_submit(&sched, IO_READ, i, 0, PRIO_CRITICAL, data);
    for (int i = 0; i < 3; i++) sched_submit(&sched, IO_READ, i, 0, PRIO_HIGH, data);
    for (int i = 0; i < 4; i++) sched_submit(&sched, IO_READ, i, 0, PRIO_NORMAL, data);
    for (int i = 0; i < 2; i++) sched_submit(&sched, IO_READ, i, 0, PRIO_LOW, data);

    bool depth_ok = (sched_queue_depth(&sched, PRIO_CRITICAL) == 5 &&
                     sched_queue_depth(&sched, PRIO_HIGH) == 3 &&
                     sched_queue_depth(&sched, PRIO_NORMAL) == 4 &&
                     sched_queue_depth(&sched, PRIO_LOW) == 2);

    if (depth_ok) {
        printf("Test 11 (queue depth accuracy): PASS\\n");
        passed++;
    } else {
        printf("Test 11 (queue depth accuracy): FAIL\\n");
    }

    /* Test 12: Complete non-existent request returns error */
    sched_init(&sched);
    id = sched_submit(&sched, IO_READ, 0, 0, PRIO_NORMAL, data);

    int ret2 = sched_complete(&sched, 99999);  /* Non-existent ID */
    if (ret2 != 0) {
        printf("Test 12 (complete invalid): PASS\\n");
        passed++;
    } else {
        printf("Test 12 (complete invalid): FAIL\\n");
    }

    printf("Score: %d/12\\n", passed);

    /* Performance test */
    struct timespec perf_ts_start, perf_ts_end;
        clock_gettime(CLOCK_MONOTONIC, &perf_ts_start);
    for (int perf_iter = 0; perf_iter < 10000; perf_iter++) {
        PriorityScheduler perf_sched;
        uint8_t perf_data[BLOCK_SIZE];
        sched_init(&perf_sched);
        for (int i = 0; i < 20; i++) {
            sched_submit(&perf_sched, IO_READ, i % 4, i, PRIO_NORMAL, perf_data);
        }
        for (int i = 0; i < 20; i++) {
            IORequest *req = sched_next(&perf_sched);
            if (req) sched_complete(&perf_sched, req->id);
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
