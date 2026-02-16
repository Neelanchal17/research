#!/usr/bin/env python3
import sys
import os

# Add current directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from output_structure import Response_structure

"""
Evaluation script for: Performance Optimization Question 7: Zero-Copy I/O Implementation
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
#include <stddef.h>
#include <string.h>
#include <time.h>

struct device {
    uint8_t *buffer;
    size_t buffer_size;
};

struct zero_copy_io {
    struct device *dev;
    size_t page_size;

    uint64_t copy_count;
    uint64_t remap_count;
    uint64_t bytes_copied;
    uint64_t bytes_remapped;
};

/* Simulated page remap - in real system this would modify page tables */
static int sim_remap_page(uint64_t src, uint64_t dst, size_t size) {
    /* Simulate successful remap */
    return 0;
}

/* Simulated memory copy */
static void sim_memcpy(uint64_t dst, uint64_t src, size_t size) {
    /* Simulate copy */
}

/* Student's implementation */
'''

TEST_HARNESS = '''
int main() {
    int passed = 0;
    uint8_t device_buffer[256 * 1024];  /* 256KB device buffer */
    struct device dev = {device_buffer, sizeof(device_buffer)};
    struct zero_copy_io zc;

    /* Test 1: Page-aligned transfer should use zero-copy */
    zc_init(&zc, &dev, 4096);
    zc_read_to_user(&zc, 0, 0x1000, 4096);  /* Aligned offset and size */
    if (zc_get_copy_count(&zc) == 0 && zc_get_remap_count(&zc) >= 1) {
        printf("Test 1 (aligned zero-copy): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (aligned zero-copy): FAIL (copies=%lu, remaps=%lu)\\n",
               zc_get_copy_count(&zc), zc_get_remap_count(&zc));
    }

    /* Test 2: Unaligned offset must copy */
    zc_init(&zc, &dev, 4096);
    zc_read_to_user(&zc, 100, 0x1000, 4096);  /* Unaligned offset */
    if (zc_get_copy_count(&zc) >= 1) {
        printf("Test 2 (unaligned requires copy): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (unaligned requires copy): FAIL\\n");
    }

    /* Test 3: Large aligned transfer - multiple pages */
    zc_init(&zc, &dev, 4096);
    zc_read_to_user(&zc, 0, 0x10000, 65536);  /* 16 pages */
    if (zc_get_remap_count(&zc) >= 16) {
        printf("Test 3 (large transfer, %lu remaps): PASS\\n", zc_get_remap_count(&zc));
        passed++;
    } else {
        printf("Test 3 (large transfer, %lu remaps): FAIL (expected >=16)\\n",
               zc_get_remap_count(&zc));
    }

    /* Test 4: Check bytes copied metric for aligned */
    if (zc_get_bytes_copied(&zc) == 0) {
        printf("Test 4 (zero bytes copied for aligned): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (bytes copied %lu): FAIL (expected 0)\\n", zc_get_bytes_copied(&zc));
    }

    /* Test 5: Write operation zero-copy */
    zc_init(&zc, &dev, 4096);
    zc_write_from_user(&zc, 0x2000, 0, 8192);  /* 2 pages write */
    if (zc_get_remap_count(&zc) >= 2 && zc_get_copy_count(&zc) == 0) {
        printf("Test 5 (write zero-copy): PASS\\n");
        passed++;
    } else {
        printf("Test 5 (write zero-copy): FAIL (copies=%lu, remaps=%lu)\\n",
               zc_get_copy_count(&zc), zc_get_remap_count(&zc));
    }

    printf("Score: %d/5\\n", passed);

    /* Performance test */
    struct timespec perf_ts_start, perf_ts_end;
        clock_gettime(CLOCK_MONOTONIC, &perf_ts_start);
    for (int perf_i = 0; perf_i < 10000; perf_i++) {
        zc_init(&zc, &dev, 4096);
        zc_read_to_user(&zc, 0, 0x1000, 4096);
        zc_read_to_user(&zc, 0, 0x10000, 65536);
        zc_write_from_user(&zc, 0x2000, 0, 8192);
        zc_get_copy_count(&zc);
        zc_get_remap_count(&zc);
        zc_get_bytes_copied(&zc);
    }
    clock_gettime(CLOCK_MONOTONIC, &perf_ts_end);
    double perf_time = (perf_ts_end.tv_sec - perf_ts_start.tv_sec) + (perf_ts_end.tv_nsec - perf_ts_start.tv_nsec) / 1e9;
    printf("PERF_TIME: %f\\n", perf_time);

    return passed >= 4 ? 0 : 1;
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
