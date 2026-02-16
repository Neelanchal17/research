#!/usr/bin/env python3
import sys
import os

# Add current directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from output_structure import Response_structure

"""
Evaluation script for: New Feature Development Question 7: Add I/O Rate Limiting
Compiles and runs the student's C code with the test harness.
"""

import subprocess
import tempfile
import re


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

#define MAX_CLIENTS 32
#define MAX_ID_LEN 32

struct client_limit {
    char client_id[MAX_ID_LEN];
    int iops_limit;
    double bandwidth_mbps;
    int current_iops;
    double current_bandwidth_mbps;
    uint64_t window_start_us;
    uint64_t total_bytes;
    int total_ops;
    bool active;
};

struct rate_limiter {
    struct client_limit clients[MAX_CLIENTS];
    int client_count;
    uint64_t current_time_us;
};

/* Student's implementation */
'''

TEST_HARNESS = '''
int main() {
    int passed = 0;
struct rate_limiter rl;
    uint64_t time_us = 0;

    /* Test 1: IOPS limiting */
    limiter_init(&rl);
    limiter_set_limit(&rl, "client1", 10, 0.0);  /* 10 IOPS limit */
    int delayed = 0;
    for (int i = 0; i < 20; i++) {
        uint64_t wait = limiter_acquire(&rl, "client1", 4096, time_us);
        if (wait > 0) delayed++;
        time_us += 1000;  /* 1ms between ops */
    }
    if (delayed > 0) {
        printf("Test 1 (IOPS limiting): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (IOPS limiting): FAIL (delayed=%d)\\n", delayed);
    }

    /* Test 2: No delay when unlimited */
    limiter_init(&rl);
    /* No limit set for client2 */
    delayed = 0;
    time_us = 0;
    for (int i = 0; i < 100; i++) {
        uint64_t wait = limiter_acquire(&rl, "client2", 4096, time_us);
        if (wait > 0) delayed++;
        time_us += 1000;
    }
    if (delayed == 0) {
        printf("Test 2 (unlimited client): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (unlimited client): FAIL (delayed=%d)\\n", delayed);
    }

    /* Test 3: Bandwidth limiting */
    limiter_init(&rl);
    limiter_set_limit(&rl, "client3", 0, 1.0);  /* 1 MB/s limit */
    delayed = 0;
    time_us = 0;
    for (int i = 0; i < 10; i++) {
        uint64_t wait = limiter_acquire(&rl, "client3", 1024 * 1024, time_us);  /* 1MB each */
        if (wait > 0) delayed++;
        time_us += 100000;  /* 100ms between ops */
    }
    if (delayed > 0) {
        printf("Test 3 (bandwidth limiting): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (bandwidth limiting): FAIL (delayed=%d)\\n", delayed);
    }

    /* Test 4: Usage tracking */
    limiter_init(&rl);
    time_us = 0;
    for (int i = 0; i < 50; i++) {
        limiter_acquire(&rl, "client4", 4096, time_us);
        time_us += 1000;
    }
    int iops;
    double bw;
    limiter_get_usage(&rl, "client4", &iops, &bw);
    if (iops >= 50) {
        printf("Test 4 (usage tracking): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (usage tracking): FAIL (iops=%d)\\n", iops);
    }

    /* Test 5: Reset usage */
    limiter_reset_usage(&rl, "client4");
    limiter_get_usage(&rl, "client4", &iops, &bw);
    if (iops == 0) {
        printf("Test 5 (reset usage): PASS\\n");
        passed++;
    } else {
        printf("Test 5 (reset usage): FAIL (iops=%d)\\n", iops);
    }

    /* Test 6: Multiple clients independent */
    limiter_init(&rl);
    limiter_set_limit(&rl, "clientA", 5, 0.0);
    limiter_set_limit(&rl, "clientB", 100, 0.0);
    time_us = 0;
    int delayedA = 0, delayedB = 0;
    for (int i = 0; i < 20; i++) {
        if (limiter_acquire(&rl, "clientA", 4096, time_us) > 0) delayedA++;
        if (limiter_acquire(&rl, "clientB", 4096, time_us) > 0) delayedB++;
        time_us += 1000;
    }
    if (delayedA > delayedB) {
        printf("Test 6 (multiple clients): PASS\\n");
        passed++;
    } else {
        printf("Test 6 (multiple clients): FAIL (A=%d, B=%d)\\n", delayedA, delayedB);
    }

    /* Test 7: Stress test - 500 acquire operations */
    limiter_init(&rl);
    limiter_set_limit(&rl, "stress", 1000, 0.0);
    time_us = 0;
    int acquired = 0;
    for (int i = 0; i < 500; i++) {
        if (limiter_acquire(&rl, "stress", 4096, time_us) == 0) {
            acquired++;
        }
        time_us += 100;  /* Fast operations */
    }
    if (acquired > 0) {
        printf("Test 7 (500 acquires): PASS\\n");
        passed++;
    } else {
        printf("Test 7 (500 acquires): FAIL (acquired=%d)\\n", acquired);
    }

    /* Test 8: Many clients - 32 clients stress */
    limiter_init(&rl);
    for (int i = 0; i < MAX_CLIENTS; i++) {
        char name[32];
        sprintf(name, "client_%d", i);
        limiter_set_limit(&rl, name, 100, 0.0);
    }
    time_us = 0;
    int success = 0;
    for (int i = 0; i < 1000; i++) {
        char name[32];
        sprintf(name, "client_%d", i % MAX_CLIENTS);
        if (limiter_acquire(&rl, name, 1024, time_us) == 0) success++;
        time_us += 10;
    }
    if (success > 500) {  /* At least half should succeed */
        printf("Test 8 (32 clients stress): PASS\\n");
        passed++;
    } else {
        printf("Test 8 (32 clients stress): FAIL (success=%d)\\n", success);
    }

    /* Test 9: Window reset - verify counters reset after 1 second */
    limiter_init(&rl);
    limiter_set_limit(&rl, "window_test", 10, 0.0);
    time_us = 0;
    /* Fill up the window */
    for (int i = 0; i < 10; i++) {
        limiter_acquire(&rl, "window_test", 4096, time_us);
        time_us += 1000;
    }
    /* Next should be delayed */
    int should_delay = (limiter_acquire(&rl, "window_test", 4096, time_us) > 0);
    /* Move past window */
    time_us = 2000000;  /* 2 seconds later */
    int should_succeed = (limiter_acquire(&rl, "window_test", 4096, time_us) == 0);
    if (should_delay && should_succeed) {
        printf("Test 9 (window reset): PASS\\n");
        passed++;
    } else {
        printf("Test 9 (window reset): FAIL (delay=%d, succeed=%d)\\n",
               should_delay, should_succeed);
    }

    /* Test 10: Usage accumulation correctness */
    limiter_init(&rl);
    time_us = 0;
    uint64_t total_bytes = 0;
    for (int i = 0; i < 100; i++) {
        limiter_acquire(&rl, "usage_test", 4096, time_us);
        total_bytes += 4096;
        time_us += 1000;
    }
    limiter_get_usage(&rl, "usage_test", &iops, &bw);
    if (iops == 100) {
        printf("Test 10 (usage accumulation): PASS\\n");
        passed++;
    } else {
        printf("Test 10 (usage accumulation): FAIL (iops=%d)\\n", iops);
    }

    printf("Score: %d/10\\n", passed);

    /* Performance test */
    struct timespec perf_ts_start, perf_ts_end;
        clock_gettime(CLOCK_MONOTONIC, &perf_ts_start);
    for (int perf_i = 0; perf_i < 1000; perf_i++) {
        limiter_init(&rl);
        limiter_set_limit(&rl, "perf_client", 1000, 10.0);
        time_us = 0;
        for (int j = 0; j < 100; j++) {
            limiter_acquire(&rl, "perf_client", 4096, time_us);
            time_us += 100;
        }
        int iops_cnt;
        double bw_cnt;
        limiter_get_usage(&rl, "perf_client", &iops_cnt, &bw_cnt);
        limiter_reset_usage(&rl, "perf_client");
    }
    clock_gettime(CLOCK_MONOTONIC, &perf_ts_end);
    double perf_time = (perf_ts_end.tv_sec - perf_ts_start.tv_sec) + (perf_ts_end.tv_nsec - perf_ts_start.tv_nsec) / 1e9;
    printf("PERF_TIME: %f\\n", perf_time);

    return passed == 10 ? 0 : 1;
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


def compile_and_run_code(code: str, tmpdir: str) -> tuple:
    """Compile and run C code, return (success, output, error)."""
    src_file = os.path.join(tmpdir, 'solution.c')
    exe_file = os.path.join(tmpdir, 'solution')

    with open(src_file, 'w') as f:
        f.write(code)

    compile_result = subprocess.run(
        ['gcc', '-o', exe_file, src_file, '-lm'],
        capture_output=True,
        text=True,
        timeout=30
    )

    if compile_result.returncode != 0:
        return (False, None, compile_result.stderr)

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
    """Evaluate the student's C code implementation."""
    # Extract the response field
    response_text = response.code

    student_code = extract_c_code(response_text)

    full_student_code = HEADER_CODE + '\n' + student_code + '\n' + TEST_HARNESS

    # Get reference code
    ref_code = get_reference_code()
    full_ref_code = HEADER_CODE + '\n' + ref_code + '\n' + TEST_HARNESS

    with tempfile.TemporaryDirectory() as tmpdir:
        # Run reference code first
        ref_success, ref_output, ref_error = compile_and_run_code(full_ref_code, tmpdir)
        ref_time = parse_perf_time(ref_output) if ref_success and ref_output else float('inf')

        # Run student code
        success, output, error = compile_and_run_code(full_student_code, tmpdir)

        if not success:
            _score = 0.0
            _passed = _score >= 0.5
            _result = {
                "score": 0.0,
                "compiled": False,
                "error": error
            }
            return (_passed, _result, _score, None)

        # Parse correctness score
        score_match = re.search(r'Score:\s*(\d+)/(\d+)', output)
        if score_match:
            passed = int(score_match.group(1))
            total = int(score_match.group(2))
            correctness_score = passed / total
        else:
            correctness_score = 0.0

        # Parse performance time
        student_time = parse_perf_time(output)

        # Calculate performance score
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
            ratio = float('inf')

        # Final score: 70% correctness + 30% performance
        _score = 0.7 * correctness_score + 0.3 * perf_score
        _passed = _score >= 0.5
        _result = {
            "score": _score,
            "correctness_score": correctness_score,
            "performance_score": perf_score,
            "student_time": student_time,
            "reference_time": ref_time,
            "time_ratio": ratio,
            "compiled": True,
            "output": output
        }
        return (_passed, _result, _score, None)


if __name__ == "__main__":
    test_response = Response_structure(code="test")
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")
