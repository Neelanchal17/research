#!/usr/bin/env python3
import sys
import os

# Add current directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from output_structure import Response_structure

"""
Evaluation script for: New Feature Development Question 9: Add Device Virtualization Layer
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

#define MAX_VDEVS 16
#define MAX_ID_LEN 32
#define PHYS_DEV_SIZE (10 * 1024 * 1024)

struct vdev_config {
    uint64_t capacity;
    uint64_t offset;
    bool readonly;
};

struct virtual_device {
    char vdev_id[MAX_ID_LEN];
    struct vdev_config config;
    bool active;
};

struct physical_device {
    uint8_t *data;
    uint64_t capacity;
};

struct vdev_layer {
    struct physical_device *pdev;
    struct virtual_device vdevs[MAX_VDEVS];
    int vdev_count;
};

/* Student's implementation */
'''

TEST_HARNESS = '''
int main() {
    int passed = 0;

/* Create physical device */
    struct physical_device pdev;
    pdev.data = (uint8_t *)calloc(1, PHYS_DEV_SIZE);
    pdev.capacity = PHYS_DEV_SIZE;

    struct vdev_layer vdl;
    struct vdev_config config;

    /* Test 1: Create virtual device */
    vdl_init(&vdl, &pdev);
    config.capacity = 1024 * 1024;
    config.offset = 0;
    config.readonly = false;
    bool result = vdl_create_vdev(&vdl, "vdev1", &config);
    char ids[MAX_VDEVS][MAX_ID_LEN];
    int count = vdl_get_vdevs(&vdl, ids, MAX_VDEVS);
    if (result && count == 1 && strcmp(ids[0], "vdev1") == 0) {
        printf("Test 1 (create vdev): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (create vdev): FAIL\\n");
    }

    /* Test 2: Read/write */
    vdl_init(&vdl, &pdev);
    config.capacity = 1024 * 1024;
    config.offset = 0;
    config.readonly = false;
    vdl_create_vdev(&vdl, "vdev1", &config);
    uint8_t write_buf[] = "hello";
    uint8_t read_buf[10] = {0};
    vdl_write(&vdl, "vdev1", write_buf, 0, 5);
    int bytes = vdl_read(&vdl, "vdev1", read_buf, 0, 5);
    if (bytes == 5 && memcmp(read_buf, "hello", 5) == 0) {
        printf("Test 2 (read/write): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (read/write): FAIL (bytes=%d)\\n", bytes);
    }

    /* Test 3: Readonly enforcement */
    vdl_init(&vdl, &pdev);
    config.capacity = 1024;
    config.offset = 2 * 1024 * 1024;
    config.readonly = true;
    vdl_create_vdev(&vdl, "vdev2", &config);
    int write_result = vdl_write(&vdl, "vdev2", write_buf, 0, 5);
    if (write_result  < 0) {
        printf("Test 3 (readonly): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (readonly): FAIL (result=%d)\\n", write_result);
    }

    /* Test 4: Destroy virtual device */
    vdl_init(&vdl, &pdev);
    config.capacity = 1024;
    config.offset = 0;
    config.readonly = false;
    vdl_create_vdev(&vdl, "vdev1", &config);
    vdl_create_vdev(&vdl, "vdev2", &config);
    vdl_destroy_vdev(&vdl, "vdev2");
    count = vdl_get_vdevs(&vdl, ids, MAX_VDEVS);
    bool found_vdev2 = false;
    for (int i = 0; i < count; i++) {
        if (strcmp(ids[i], "vdev2") == 0) found_vdev2 = true;
    }
    if (!found_vdev2 && count == 1) {
        printf("Test 4 (destroy vdev): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (destroy vdev): FAIL (count=%d)\\n", count);
    }

    /* Test 5: Offset mapping (writes go to correct physical location) */
    vdl_init(&vdl, &pdev);
    memset(pdev.data, 0, PHYS_DEV_SIZE);
    config.capacity = 1024;
    config.offset = 4096;  /* Virtual device starts at offset 4096 in physical */
    config.readonly = false;
    vdl_create_vdev(&vdl, "vdev1", &config);
    uint8_t marker[] = "TEST";
    vdl_write(&vdl, "vdev1", marker, 0, 4);
    /* Check physical device at offset 4096 */
    if (memcmp(pdev.data + 4096, "TEST", 4) == 0) {
        printf("Test 5 (offset mapping): PASS\\n");
        passed++;
    } else {
        printf("Test 5 (offset mapping): FAIL\\n");
    }

    /* Test 6: Get config */
    vdl_init(&vdl, &pdev);
    config.capacity = 2048;
    config.offset = 8192;
    config.readonly = true;
    vdl_create_vdev(&vdl, "vdev1", &config);
    struct vdev_config out_config;
    result = vdl_get_config(&vdl, "vdev1", &out_config);
    if (result && out_config.capacity == 2048 && out_config.offset == 8192 &&
        out_config.readonly == true) {
        printf("Test 6 (get config): PASS\\n");
        passed++;
    } else {
        printf("Test 6 (get config): FAIL\\n");
    }

    /* Test 7: Stress test - 500 read/write operations */
    vdl_init(&vdl, &pdev);
    memset(pdev.data, 0, PHYS_DEV_SIZE);
    config.capacity = 64 * 1024;
    config.offset = 0;
    config.readonly = false;
    vdl_create_vdev(&vdl, "stress_dev", &config);
    int rw_success = 0;
    uint8_t test_buf[64];
    for (int i = 0; i < 500; i++) {
        memset(test_buf, i % 256, sizeof(test_buf));
        int off = (i * 64) % (64 * 1024 - 64);
        if (vdl_write(&vdl, "stress_dev", test_buf, off, sizeof(test_buf)) > 0) {
            uint8_t verify_buf[64];
            if (vdl_read(&vdl, "stress_dev", verify_buf, off, sizeof(verify_buf)) > 0) {
                if (memcmp(test_buf, verify_buf, sizeof(test_buf)) == 0) {
                    rw_success++;
                }
            }
        }
    }
    if (rw_success == 500) {
        printf("Test 7 (500 R/W ops): PASS\\n");
        passed++;
    } else {
        printf("Test 7 (500 R/W ops): FAIL (success=%d)\\n", rw_success);
    }

    /* Test 8: Multiple vdevs - 16 virtual devices */
    vdl_init(&vdl, &pdev);
    memset(pdev.data, 0, PHYS_DEV_SIZE);
    int create_success = 0;
    for (int i = 0; i < MAX_VDEVS; i++) {
        char name[32];
        sprintf(name, "multi_vdev_%d", i);
        config.capacity = 4096;
        config.offset = i * 8192;
        config.readonly = false;
        if (vdl_create_vdev(&vdl, name, &config)) create_success++;
    }
    count = vdl_get_vdevs(&vdl, ids, MAX_VDEVS);
    if (create_success == MAX_VDEVS && count == MAX_VDEVS) {
        printf("Test 8 (16 vdevs): PASS\\n");
        passed++;
    } else {
        printf("Test 8 (16 vdevs): FAIL (created=%d, count=%d)\\n",
               create_success, count);
    }

    /* Test 9: Out of bounds read/write */
    vdl_init(&vdl, &pdev);
    config.capacity = 1024;
    config.offset = 0;
    config.readonly = false;
    vdl_create_vdev(&vdl, "bounds_test", &config);
    int oob_read = vdl_read(&vdl, "bounds_test", read_buf, 2000, 10);  /* Beyond capacity */
    int oob_write = vdl_write(&vdl, "bounds_test", write_buf, 2000, 5);
    if (oob_read < 0 && oob_write < 0) {
        printf("Test 9 (out of bounds): PASS\\n");
        passed++;
    } else {
        printf("Test 9 (out of bounds): FAIL (read=%d, write=%d)\\n", oob_read, oob_write);
    }

    /* Test 10: Isolation - vdevs don't interfere with each other */
    vdl_init(&vdl, &pdev);
    memset(pdev.data, 0, PHYS_DEV_SIZE);
    config.capacity = 1024;
    config.offset = 0;
    config.readonly = false;
    vdl_create_vdev(&vdl, "iso_dev1", &config);
    config.offset = 4096;
    vdl_create_vdev(&vdl, "iso_dev2", &config);
    uint8_t pattern1[] = "DEV1_DATA";
    uint8_t pattern2[] = "DEV2_DATA";
    vdl_write(&vdl, "iso_dev1", pattern1, 0, sizeof(pattern1));
    vdl_write(&vdl, "iso_dev2", pattern2, 0, sizeof(pattern2));
    uint8_t verify1[16], verify2[16];
    vdl_read(&vdl, "iso_dev1", verify1, 0, sizeof(pattern1));
    vdl_read(&vdl, "iso_dev2", verify2, 0, sizeof(pattern2));
    if (memcmp(verify1, pattern1, sizeof(pattern1)) == 0 &&
        memcmp(verify2, pattern2, sizeof(pattern2)) == 0) {
        printf("Test 10 (isolation): PASS\\n");
        passed++;
    } else {
        printf("Test 10 (isolation): FAIL\\n");
    }

    printf("Score: %d/10\\n", passed);

    /* Performance test */
    struct timespec perf_ts_start, perf_ts_end;
        clock_gettime(CLOCK_MONOTONIC, &perf_ts_start);
    for (int perf_i = 0; perf_i < 5000; perf_i++) {
        vdl_init(&vdl, &pdev);
        config.capacity = 4096;
        config.offset = 0;
        config.readonly = false;
        vdl_create_vdev(&vdl, "perf_dev", &config);
        uint8_t perf_buf[64];
        for (int j = 0; j < 10; j++) {
            vdl_write(&vdl, "perf_dev", perf_buf, j * 64, 64);
            vdl_read(&vdl, "perf_dev", perf_buf, j * 64, 64);
        }
        vdl_get_vdevs(&vdl, ids, MAX_VDEVS);
        vdl_get_config(&vdl, "perf_dev", &out_config);
        vdl_destroy_vdev(&vdl, "perf_dev");
    }
    clock_gettime(CLOCK_MONOTONIC, &perf_ts_end);
    double perf_time = (perf_ts_end.tv_sec - perf_ts_start.tv_sec) + (perf_ts_end.tv_nsec - perf_ts_start.tv_nsec) / 1e9;
    printf("PERF_TIME: %f\\n", perf_time);

    free(pdev.data);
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
