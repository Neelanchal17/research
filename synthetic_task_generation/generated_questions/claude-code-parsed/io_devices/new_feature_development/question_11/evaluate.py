#!/usr/bin/env python3
import sys
import os

# Add current directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from output_structure import Response_structure

"""
Evaluation script for: New Feature Development Question 11: Add Device Capability Discovery
Compiles and runs the student's C code with the test harness.
"""

import subprocess
import tempfile
import re

HEADER_CODE = '''
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <stdbool.h>
#include <string.h>
#include <time.h>

#define MAX_DEVICES 32
#define MAX_CAPABILITIES 16
#define MAX_ID_LEN 32
#define MAX_CAP_LEN 32
#define MAX_PARAMS 8

#define CAP_DMA                  "DMA"
#define CAP_INTERRUPT_COALESCING "INTERRUPT_COALESCING"
#define CAP_MULTI_QUEUE          "MULTI_QUEUE"
#define CAP_POWER_MANAGEMENT     "POWER_MANAGEMENT"
#define CAP_HOT_PLUG             "HOT_PLUG"

struct cap_param {
    char key[MAX_CAP_LEN];
    int value;
};

struct capability {
    char name[MAX_CAP_LEN];
    struct cap_param params[MAX_PARAMS];
    int param_count;
    bool active;
};

struct device_caps {
    char device_id[MAX_ID_LEN];
    struct capability capabilities[MAX_CAPABILITIES];
    int cap_count;
    bool active;
};

struct capability_manager {
    struct device_caps devices[MAX_DEVICES];
    int device_count;
};

/* Student's implementation */
'''

TEST_HARNESS = '''
int main() {
    int passed = 0;
struct capability_manager cm;

    /* Test 1: Capability registration and check */
    capmgr_init(&cm);
    struct cap_param params[2];
    strcpy(params[0].key, "max_transfer");
    params[0].value = 65536;
    capmgr_register_capability(&cm, "dev1", CAP_DMA, params, 1);
    if (capmgr_has_capability(&cm, "dev1", CAP_DMA)) {
        printf("Test 1 (capability registration): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (capability registration): FAIL\\n");
    }

    /* Test 2: Get capability params */
    capmgr_init(&cm);
    strcpy(params[0].key, "max_queues");
    params[0].value = 16;
    capmgr_register_capability(&cm, "dev1", CAP_MULTI_QUEUE, params, 1);
    struct cap_param out_params[MAX_PARAMS];
    int count = capmgr_get_capability_params(&cm, "dev1", CAP_MULTI_QUEUE,
                                             out_params, MAX_PARAMS);
    if (count == 1 && out_params[0].value == 16) {
        printf("Test 2 (capability params): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (capability params): FAIL (count=%d)\\n", count);
    }

    /* Test 3: List capabilities */
    capmgr_init(&cm);
    capmgr_register_capability(&cm, "dev1", CAP_DMA, NULL, 0);
    capmgr_register_capability(&cm, "dev1", CAP_MULTI_QUEUE, NULL, 0);
    char caps[MAX_CAPABILITIES][MAX_CAP_LEN];
    count = capmgr_list_capabilities(&cm, "dev1", caps, MAX_CAPABILITIES);
    bool found_dma = false, found_mq = false;
    for (int i = 0; i < count; i++) {
        if (strcmp(caps[i], CAP_DMA) == 0) found_dma = true;
        if (strcmp(caps[i], CAP_MULTI_QUEUE) == 0) found_mq = true;
    }
    if (count == 2 && found_dma && found_mq) {
        printf("Test 3 (list capabilities): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (list capabilities): FAIL (count=%d)\\n", count);
    }

    /* Test 4: Find devices by capability */
    capmgr_init(&cm);
    capmgr_register_capability(&cm, "dev1", CAP_DMA, NULL, 0);
    capmgr_register_capability(&cm, "dev2", CAP_DMA, NULL, 0);
    capmgr_register_capability(&cm, "dev3", CAP_POWER_MANAGEMENT, NULL, 0);
    char devices[MAX_DEVICES][MAX_ID_LEN];
    count = capmgr_find_devices_with_capability(&cm, CAP_DMA, devices, MAX_DEVICES);
    bool found_dev1 = false, found_dev2 = false;
    for (int i = 0; i < count; i++) {
        if (strcmp(devices[i], "dev1") == 0) found_dev1 = true;
        if (strcmp(devices[i], "dev2") == 0) found_dev2 = true;
    }
    if (count == 2 && found_dev1 && found_dev2) {
        printf("Test 4 (find by capability): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (find by capability): FAIL (count=%d)\\n", count);
    }

    /* Test 5: Missing capability returns false */
    capmgr_init(&cm);
    capmgr_register_capability(&cm, "dev1", CAP_DMA, NULL, 0);
    if (!capmgr_has_capability(&cm, "dev1", CAP_HOT_PLUG)) {
        printf("Test 5 (missing capability): PASS\\n");
        passed++;
    } else {
        printf("Test 5 (missing capability): FAIL\\n");
    }

    /* Test 6: Multiple params */
    capmgr_init(&cm);
    strcpy(params[0].key, "max_transfer");
    params[0].value = 65536;
    strcpy(params[1].key, "channels");
    params[1].value = 4;
    capmgr_register_capability(&cm, "dev1", CAP_DMA, params, 2);
    count = capmgr_get_capability_params(&cm, "dev1", CAP_DMA, out_params, MAX_PARAMS);
    if (count == 2) {
        printf("Test 6 (multiple params): PASS\\n");
        passed++;
    } else {
        printf("Test 6 (multiple params): FAIL (count=%d)\\n", count);
    }

    /* Test 7: Stress test - 500 capability registrations */
    capmgr_init(&cm);
    int reg_count = 0;
    for (int i = 0; i < 500; i++) {
        char dev_name[32], cap_name[32];
        sprintf(dev_name, "dev_%d", i % 32);
        sprintf(cap_name, "CAP_%d", i % 16);
        capmgr_register_capability(&cm, dev_name, cap_name, NULL, 0);
        if (capmgr_has_capability(&cm, dev_name, cap_name)) reg_count++;
    }
    if (reg_count > 400) {
        printf("Test 7 (500 registrations): PASS\\n");
        passed++;
    } else {
        printf("Test 7 (500 registrations): FAIL (count=%d)\\n", reg_count);
    }

    /* Test 8: Many devices - 32 devices with multiple caps */
    capmgr_init(&cm);
    for (int i = 0; i < MAX_DEVICES; i++) {
        char dev_name[32];
        sprintf(dev_name, "stress_dev_%d", i);
        capmgr_register_capability(&cm, dev_name, CAP_DMA, NULL, 0);
        capmgr_register_capability(&cm, dev_name, CAP_MULTI_QUEUE, NULL, 0);
    }
    count = capmgr_find_devices_with_capability(&cm, CAP_DMA, devices, MAX_DEVICES);
    if (count == MAX_DEVICES) {
        printf("Test 8 (32 devices DMA): PASS\\n");
        passed++;
    } else {
        printf("Test 8 (32 devices DMA): FAIL (count=%d)\\n", count);
    }

    /* Test 9: Param preservation across many caps */
    capmgr_init(&cm);
    for (int i = 0; i < 100; i++) {
        params[0].value = i;
        sprintf(params[0].key, "param_%d", i);
        char cap_name[32];
        sprintf(cap_name, "CAP_%d", i % MAX_CAPABILITIES);
        capmgr_register_capability(&cm, "param_dev", cap_name, params, 1);
    }
    int param_correct = 0;
    for (int i = 0; i < MAX_CAPABILITIES; i++) {
        char cap_name[32];
        sprintf(cap_name, "CAP_%d", i);
        if (capmgr_get_capability_params(&cm, "param_dev", cap_name, out_params, 1) > 0) {
            param_correct++;
        }
    }
    if (param_correct == MAX_CAPABILITIES) {
        printf("Test 9 (param preservation): PASS\\n");
        passed++;
    } else {
        printf("Test 9 (param preservation): FAIL (correct=%d)\\n", param_correct);
    }

    /* Test 10: Find devices - complex query */
    capmgr_init(&cm);
    capmgr_register_capability(&cm, "storage1", CAP_DMA, NULL, 0);
    capmgr_register_capability(&cm, "storage2", CAP_DMA, NULL, 0);
    capmgr_register_capability(&cm, "storage2", CAP_MULTI_QUEUE, NULL, 0);
    capmgr_register_capability(&cm, "storage3", CAP_MULTI_QUEUE, NULL, 0);
    capmgr_register_capability(&cm, "storage3", CAP_POWER_MANAGEMENT, NULL, 0);
    int dma_devs = capmgr_find_devices_with_capability(&cm, CAP_DMA, devices, MAX_DEVICES);
    int mq_devs = capmgr_find_devices_with_capability(&cm, CAP_MULTI_QUEUE, devices, MAX_DEVICES);
    if (dma_devs == 2 && mq_devs == 2) {
        printf("Test 10 (complex query): PASS\\n");
        passed++;
    } else {
        printf("Test 10 (complex query): FAIL (dma=%d, mq=%d)\\n", dma_devs, mq_devs);
    }

    printf("Score: %d/10\\n", passed);

    /* Performance test */
    struct timespec perf_ts_start, perf_ts_end;
        clock_gettime(CLOCK_MONOTONIC, &perf_ts_start);
    for (int perf_i = 0; perf_i < 5000; perf_i++) {
        capmgr_init(&cm);
        for (int j = 0; j < 8; j++) {
            char dev_name[32];
            sprintf(dev_name, "perf_dev_%d", j);
            capmgr_register_capability(&cm, dev_name, CAP_DMA, params, 1);
            capmgr_register_capability(&cm, dev_name, CAP_MULTI_QUEUE, NULL, 0);
        }
        capmgr_has_capability(&cm, "perf_dev_0", CAP_DMA);
        capmgr_list_capabilities(&cm, "perf_dev_0", caps, MAX_CAPABILITIES);
        capmgr_find_devices_with_capability(&cm, CAP_DMA, devices, MAX_DEVICES);
        capmgr_get_capability_params(&cm, "perf_dev_0", CAP_DMA, out_params, MAX_PARAMS);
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


def compile_and_run_code(student_code: str) -> tuple:
    """Compile and run student code, returning (success, output, score)."""
    full_code = HEADER_CODE + '\n' + student_code + '\n' + TEST_HARNESS

    with tempfile.TemporaryDirectory() as tmpdir:
        src_file = os.path.join(tmpdir, 'solution.c')
        exe_file = os.path.join(tmpdir, 'solution')

        with open(src_file, 'w') as f:
            f.write(full_code)

        compile_result = subprocess.run(
            ['gcc', '-o', exe_file, src_file, '-lm', '-O2'],
            capture_output=True,
            text=True,
            timeout=30
        )

        if compile_result.returncode != 0:
            return (False, compile_result.stderr, 0.0, None)

        try:
            run_result = subprocess.run(
                [exe_file],
                capture_output=True,
                text=True,
                timeout=30
            )
            output = run_result.stdout

            score_match = re.search(r'Score:\s*(\d+)/(\d+)', output)
            if score_match:
                passed = int(score_match.group(1))
                total = int(score_match.group(2))
                return (True, output, passed / total, None)
            else:
                return (True, output, 0.0, "Could not parse score")
        except subprocess.TimeoutExpired:
            return (False, "Execution timed out", 0.0, None)
        except Exception as e:
            return (False, str(e), 0.0, None)


def evaluate_llm_response(response: Response_structure) -> tuple:
    """Evaluate the student's C code implementation."""
    # Extract the response field
    response_text = response.code

    student_code = extract_c_code(response_text)

    # Run student code
    success, output, correctness_score, error = compile_and_run_code(student_code)

    if not success:
        _score = 0.0
        _passed = _score >= 0.7
        _result = {
            "score": 0.0,
            "compiled": False,
            "error": output
        }
        return (_passed, _result, _score, None)

    # Get student performance time
    student_perf_time = parse_perf_time(output)

    # Run reference code for performance comparison
    try:
        ref_code = get_reference_code()
        ref_success, ref_output, ref_correctness, _ = compile_and_run_code(ref_code)
        if ref_success:
            ref_perf_time = parse_perf_time(ref_output)
        else:
            ref_perf_time = student_perf_time  # Fallback
    except Exception:
        ref_perf_time = student_perf_time  # Fallback

    # Calculate performance score
    if ref_perf_time > 0 and student_perf_time < float('inf'):
        perf_ratio = student_perf_time / ref_perf_time
        if perf_ratio <= 1.5:
            perf_score = 1.0
        elif perf_ratio <= 2.0:
            perf_score = 0.75
        elif perf_ratio <= 3.0:
            perf_score = 0.5
        else:
            perf_score = 0.0
    else:
        perf_score = 0.0

    # Combined score: 70% correctness + 30% performance
    _score = 0.7 * correctness_score + 0.3 * perf_score
    _passed = _score >= 0.7

    score_match = re.search(r'Score:\s*(\d+)/(\d+)', output)
    passed_count = int(score_match.group(1)) if score_match else 0
    total_count = int(score_match.group(2)) if score_match else 10

    _result = {
        "score": _score,
        "correctness_score": correctness_score,
        "performance_score": perf_score,
        "passed": passed_count,
        "total": total_count,
        "compiled": True,
        "output": output,
        "student_perf_time": student_perf_time,
        "reference_perf_time": ref_perf_time
    }
    return (_passed, _result, _score, None)


if __name__ == "__main__":
    test_response = Response_structure(code="test")
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")
