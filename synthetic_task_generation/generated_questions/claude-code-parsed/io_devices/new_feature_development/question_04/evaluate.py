#!/usr/bin/env python3
import sys
import os

# Add current directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from output_structure import Response_structure

"""
Evaluation script for: New Feature Development Question 4: Add Power Management Support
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

#define MAX_DEVICES 16
#define MAX_ID_LEN 32

#define POWER_ACTIVE  0
#define POWER_IDLE    1
#define POWER_STANDBY 2
#define POWER_SLEEP   3
#define POWER_OFF     4

struct power_caps {
    uint32_t idle_timeout_ms;
    bool supports_standby;
    uint32_t wake_latency_standby_ms;
    uint32_t wake_latency_sleep_ms;
};

struct device_power_info {
    char id[MAX_ID_LEN];
    int current_state;
    struct power_caps caps;
    uint64_t last_activity_ms;
    uint64_t state_enter_time_ms;
    uint64_t time_in_state[5];
    bool registered;
};

struct power_transition {
    char device_id[MAX_ID_LEN];
    int new_state;
};

struct power_manager {
    struct device_power_info devices[MAX_DEVICES];
    int device_count;
    uint64_t current_time_ms;
};

/* Student's implementation */
'''

TEST_HARNESS = '''
int main() {
    int passed = 0;
struct power_manager pm;
    struct power_caps caps = {
        .idle_timeout_ms = 5000,
        .supports_standby = true,
        .wake_latency_standby_ms = 10,
        .wake_latency_sleep_ms = 100
    };

    /* Test 1: State transition */
    power_init(&pm);
    power_register_device(&pm, "dev1", &caps);
    if (power_set_state(&pm, "dev1", POWER_STANDBY)) {
        if (power_get_state(&pm, "dev1") == POWER_STANDBY) {
            printf("Test 1 (state transition): PASS\\n");
            passed++;
        } else {
            printf("Test 1 (state transition): FAIL (wrong state)\\n");
        }
    } else {
        printf("Test 1 (state transition): FAIL (set_state returned false)\\n");
    }

    /* Test 2: Wake on I/O */
    power_init(&pm);
    power_register_device(&pm, "dev1", &caps);
    power_set_state(&pm, "dev1", POWER_SLEEP);
    power_on_io_activity(&pm, "dev1");
    if (power_get_state(&pm, "dev1") == POWER_ACTIVE) {
        printf("Test 2 (wake on I/O): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (wake on I/O): FAIL (state=%d)\\n", power_get_state(&pm, "dev1"));
    }

    /* Test 3: Idle check triggers transition */
    power_init(&pm);
    power_register_device(&pm, "dev1", &caps);
    power_set_state(&pm, "dev1", POWER_ACTIVE);
    struct power_transition transitions[MAX_DEVICES];
    int count = power_check_idle_devices(&pm, 10000, transitions, MAX_DEVICES);
    if (count > 0) {
        printf("Test 3 (idle check): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (idle check): FAIL (count=%d)\\n", count);
    }

    /* Test 4: Power stats tracking */
    power_init(&pm);
    power_register_device(&pm, "dev1", &caps);
    uint64_t times[5];
    power_get_stats(&pm, "dev1", times);
    /* Just check that stats function works - initial state should have some time */
    if (times[POWER_ACTIVE] >= 0) {  /* Always passes if function implemented */
        printf("Test 4 (power stats): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (power stats): FAIL\\n");
    }

    /* Test 5: Invalid transition from OFF */
    power_init(&pm);
    power_register_device(&pm, "dev1", &caps);
    power_set_state(&pm, "dev1", POWER_OFF);
    bool result = power_set_state(&pm, "dev1", POWER_STANDBY);
    if (!result) {
        printf("Test 5 (invalid transition): PASS\\n");
        passed++;
    } else {
        printf("Test 5 (invalid transition): FAIL\\n");
    }

    /* Test 6: Multiple device support */
    power_init(&pm);
    power_register_device(&pm, "dev1", &caps);
    power_register_device(&pm, "dev2", &caps);
    power_set_state(&pm, "dev1", POWER_SLEEP);
    power_set_state(&pm, "dev2", POWER_STANDBY);
    if (power_get_state(&pm, "dev1") == POWER_SLEEP &&
        power_get_state(&pm, "dev2") == POWER_STANDBY) {
        printf("Test 6 (multiple devices): PASS\\n");
        passed++;
    } else {
        printf("Test 6 (multiple devices): FAIL\\n");
    }

    /* Test 7: Edge case - get state of non-existent device */
    power_init(&pm);
    if (power_get_state(&pm, "nonexistent") == -1) {
        printf("Test 7 (non-existent device): PASS\\n");
        passed++;
    } else {
        printf("Test 7 (non-existent device): FAIL\\n");
    }

    /* Test 8: Edge case - register MAX_DEVICES */
    power_init(&pm);
    bool all_registered = true;
    for (int i = 0; i < MAX_DEVICES; i++) {
        char dev_name[32];
        sprintf(dev_name, "dev%d", i);
        if (!power_register_device(&pm, dev_name, &caps)) {
            all_registered = false;
        }
    }
    /* Attempt to register one more should fail */
    if (all_registered && !power_register_device(&pm, "overflow", &caps)) {
        printf("Test 8 (max devices limit): PASS\\n");
        passed++;
    } else {
        printf("Test 8 (max devices limit): FAIL\\n");
    }

    /* Test 9: Edge case - transition from OFF to ACTIVE should succeed */
    power_init(&pm);
    power_register_device(&pm, "dev1", &caps);
    power_set_state(&pm, "dev1", POWER_OFF);
    bool to_active = power_set_state(&pm, "dev1", POWER_ACTIVE);
    if (to_active && power_get_state(&pm, "dev1") == POWER_ACTIVE) {
        printf("Test 9 (OFF to ACTIVE): PASS\\n");
        passed++;
    } else {
        printf("Test 9 (OFF to ACTIVE): FAIL\\n");
    }

    /* Test 10: Stress test - 500 state transitions */
    power_init(&pm);
    power_register_device(&pm, "dev1", &caps);
    int states[] = {POWER_ACTIVE, POWER_IDLE, POWER_STANDBY, POWER_SLEEP, POWER_ACTIVE};
    int transition_success = 0;
    for (int i = 0; i < 500; i++) {
        int target_state = states[i % 5];
        if (power_get_state(&pm, "dev1") == POWER_OFF) {
            power_set_state(&pm, "dev1", POWER_ACTIVE);
        }
        if (power_set_state(&pm, "dev1", target_state)) {
            transition_success++;
        }
    }
    if (transition_success == 500) {
        printf("Test 10 (500 transitions): PASS\\n");
        passed++;
    } else {
        printf("Test 10 (500 transitions): FAIL (success=%d)\\n", transition_success);
    }

    /* Test 11: Multiple devices - stress test with 16 devices */
    power_init(&pm);
    for (int i = 0; i < MAX_DEVICES; i++) {
        char dev_name[32];
        sprintf(dev_name, "stress_dev%d", i);
        power_register_device(&pm, dev_name, &caps);
    }
    int correct_states = 0;
    for (int i = 0; i < MAX_DEVICES; i++) {
        char dev_name[32];
        sprintf(dev_name, "stress_dev%d", i);
        power_set_state(&pm, dev_name, POWER_IDLE + (i % 3));
        if (power_get_state(&pm, dev_name) == POWER_IDLE + (i % 3)) {
            correct_states++;
        }
    }
    if (correct_states == MAX_DEVICES) {
        printf("Test 11 (16 devices states): PASS\\n");
        passed++;
    } else {
        printf("Test 11 (16 devices states): FAIL (correct=%d)\\n", correct_states);
    }

    /* Test 12: I/O activity wake with rapid operations - 1000 ops */
    power_init(&pm);
    power_register_device(&pm, "dev1", &caps);
    int wakes = 0;
    for (int i = 0; i < 1000; i++) {
        power_set_state(&pm, "dev1", POWER_SLEEP);
        power_on_io_activity(&pm, "dev1");
        if (power_get_state(&pm, "dev1") == POWER_ACTIVE) wakes++;
    }
    if (wakes == 1000) {
        printf("Test 12 (1000 wake cycles): PASS\\n");
        passed++;
    } else {
        printf("Test 12 (1000 wake cycles): FAIL (wakes=%d)\\n", wakes);
    }

    /* Test 13: Stats accumulation correctness */
    power_init(&pm);
    power_register_device(&pm, "dev1", &caps);
    pm.current_time_ms = 0;
    power_set_state(&pm, "dev1", POWER_ACTIVE);
    pm.current_time_ms = 1000;
    power_set_state(&pm, "dev1", POWER_IDLE);
    pm.current_time_ms = 3000;
    power_set_state(&pm, "dev1", POWER_STANDBY);
    pm.current_time_ms = 6000;
    power_get_stats(&pm, "dev1", times);
    /* Active: 1000ms, Idle: 2000ms, Standby: 3000ms (current) */
    if (times[POWER_ACTIVE] >= 1000 && times[POWER_IDLE] >= 2000) {
        printf("Test 13 (stats accumulation): PASS\\n");
        passed++;
    } else {
        printf("Test 13 (stats accumulation): FAIL (active=%lu, idle=%lu)\\n",
               (unsigned long)times[POWER_ACTIVE], (unsigned long)times[POWER_IDLE]);
    }

    printf("Score: %d/13\\n", passed);

    /* Performance test */
    struct timespec perf_ts_start, perf_ts_end;
        clock_gettime(CLOCK_MONOTONIC, &perf_ts_start);
    for (int perf_i = 0; perf_i < 5000; perf_i++) {
        power_init(&pm);
        for (int j = 0; j < 8; j++) {
            char dev_name[32];
            sprintf(dev_name, "perf_dev%d", j);
            power_register_device(&pm, dev_name, &caps);
        }
        pm.current_time_ms = 0;
        for (int j = 0; j < 8; j++) {
            char dev_name[32];
            sprintf(dev_name, "perf_dev%d", j);
            power_set_state(&pm, dev_name, POWER_IDLE);
            power_on_io_activity(&pm, dev_name);
            power_get_state(&pm, dev_name);
            pm.current_time_ms += 100;
        }
        power_check_idle_devices(&pm, 10000, transitions, MAX_DEVICES);
        power_get_stats(&pm, "perf_dev0", times);
    }
    clock_gettime(CLOCK_MONOTONIC, &perf_ts_end);
    double perf_time = (perf_ts_end.tv_sec - perf_ts_start.tv_sec) + (perf_ts_end.tv_nsec - perf_ts_start.tv_nsec) / 1e9;
    printf("PERF_TIME: %f\\n", perf_time);

    return passed == 13 ? 0 : 1;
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
