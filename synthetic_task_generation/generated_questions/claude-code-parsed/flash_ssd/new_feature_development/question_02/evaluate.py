#!/usr/bin/env python3
"""
Evaluation script for: Flash SSD New Feature - Question 02
Compiles and runs the student's C code with the test harness.
"""

import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from output_structure import Response_structure

import subprocess
import tempfile
import os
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
    """Parse PERF_TIME from output."""
    match = re.search(r'PERF_TIME:\s*([\d.]+)', output)
    if match:
        return float(match.group(1))
    return float('inf')


HEADER_CODE = '''
#include <stdio.h>
#include <stdint.h>
#include <stdbool.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>

typedef struct {
    char **data;
    uint32_t *checksums;
    int num_pages;
    int reads_total;
    int corruptions_detected;
} ProtectedStorage;
'''

TEST_HARNESS = '''
int main() {
    ProtectedStorage ps;
    int passed = 0;
    ps_init(&ps, 256);

    ps_write(&ps, 0, "test_data", 9);
    char buf[64];
    int len;
    bool valid = ps_read(&ps, 0, buf, &len);

    if (valid && strcmp(buf, "test_data") == 0) {
        printf("Test 1 (valid data passes): PASS\\n"); passed++;
    } else {
        printf("Test 1 (valid data passes): FAIL\\n");
    }

    ps_write(&ps, 1, "original", 8);
    ps_inject_corruption(&ps, 1);
    valid = ps_read(&ps, 1, buf, &len);

    if (!valid) {
        printf("Test 2 (corruption detected): PASS\\n"); passed++;
    } else {
        printf("Test 2 (corruption detected): FAIL\\n");
    }

    int reads, corruptions;
    ps_get_stats(&ps, &reads, &corruptions);
    if (corruptions >= 1) {
        printf("Test 3 (stats tracked): PASS\\n"); passed++;
    } else {
        printf("Test 3 (stats tracked): FAIL\\n");
    }

    // Test 4: Boundary condition - first and last page
    ps_destroy(&ps);
    ps_init(&ps, 100);
    ps_write(&ps, 0, "first_page", 10);
    ps_write(&ps, 99, "last_page", 9);
    bool first_valid = ps_read(&ps, 0, buf, &len);
    bool first_ok = first_valid && strcmp(buf, "first_page") == 0;
    bool last_valid = ps_read(&ps, 99, buf, &len);
    bool last_ok = last_valid && strcmp(buf, "last_page") == 0;
    if (first_ok && last_ok) {
        printf("Test 4 (boundary pages): PASS\\n"); passed++;
    } else {
        printf("Test 4 (boundary pages): FAIL\\n");
    }

    // Test 5: Error handling - invalid page access
    ps_destroy(&ps);
    ps_init(&ps, 100);
    bool invalid_read = ps_read(&ps, -1, buf, &len);
    bool invalid_read2 = ps_read(&ps, 100, buf, &len);
    bool invalid_read3 = ps_read(&ps, 50, buf, &len);  // unwritten page
    if (!invalid_read && !invalid_read2 && !invalid_read3) {
        printf("Test 5 (invalid access handling): PASS\\n"); passed++;
    } else {
        printf("Test 5 (invalid access handling): FAIL\\n");
    }

    // Test 6: Stress test - multiple writes and corruptions
    ps_destroy(&ps);
    ps_init(&ps, 1000);
    for (int i = 0; i < 100; i++) {
        char data[32];
        sprintf(data, "data_%d", i);
        ps_write(&ps, i, data, strlen(data));
    }
    // Corrupt every 10th page
    for (int i = 0; i < 100; i += 10) {
        ps_inject_corruption(&ps, i);
    }
    int corrupt_count = 0;
    int valid_count = 0;
    for (int i = 0; i < 100; i++) {
        if (ps_read(&ps, i, buf, &len)) {
            valid_count++;
        } else {
            corrupt_count++;
        }
    }
    if (corrupt_count == 10 && valid_count == 90) {
        printf("Test 6 (stress corruption detection): PASS\\n"); passed++;
    } else {
        printf("Test 6 (stress corruption detection): FAIL\\n");
    }

    ps_destroy(&ps);

    // Test 7: High load - 500 page writes and verify checksums
    ps_init(&ps, 1000);
    for (int i = 0; i < 500; i++) {
        char data[64];
        sprintf(data, "high_load_data_page_%d_checksum_test", i);
        ps_write(&ps, i, data, strlen(data));
    }
    int high_load_valid = 0;
    for (int i = 0; i < 500; i++) {
        if (ps_read(&ps, i, buf, &len)) {
            high_load_valid++;
        }
    }
    if (high_load_valid == 500) {
        printf("Test 7 (high load 500 writes): PASS\\n"); passed++;
    } else {
        printf("Test 7 (high load 500 writes): FAIL (valid=%d)\\n", high_load_valid);
    }
    ps_destroy(&ps);

    // Test 8: Complex corruption pattern - random bit flips
    ps_init(&ps, 500);
    for (int i = 0; i < 200; i++) {
        char data[64];
        sprintf(data, "corruption_test_data_%d", i);
        ps_write(&ps, i, data, strlen(data));
    }
    // Corrupt pages in a pattern: 0, 7, 14, 21, ... (every 7th page)
    for (int i = 0; i < 200; i += 7) {
        ps_inject_corruption(&ps, i);
    }
    int expected_corrupt = (200 + 6) / 7;  // 29 pages corrupted
    int actual_corrupt = 0;
    int actual_valid = 0;
    for (int i = 0; i < 200; i++) {
        if (ps_read(&ps, i, buf, &len)) {
            actual_valid++;
        } else {
            actual_corrupt++;
        }
    }
    if (actual_corrupt == expected_corrupt && actual_valid == 200 - expected_corrupt) {
        printf("Test 8 (complex corruption pattern): PASS\\n"); passed++;
    } else {
        printf("Test 8 (complex corruption pattern): FAIL (corrupt=%d, valid=%d)\\n", actual_corrupt, actual_valid);
    }
    ps_destroy(&ps);

    // Test 9: Large data integrity - 4KB page simulation
    ps_init(&ps, 100);
    char large_data[4096];
    for (int i = 0; i < 4095; i++) {
        large_data[i] = 'A' + (i % 26);
    }
    large_data[4095] = '\\0';
    ps_write(&ps, 0, large_data, 4095);
    char large_buf[4096];
    bool large_valid = ps_read(&ps, 0, large_buf, &len);
    bool large_match = large_valid && len == 4095 && strncmp(large_buf, large_data, 4095) == 0;
    // Now corrupt and verify detection
    ps_inject_corruption(&ps, 0);
    bool large_corrupt_detected = !ps_read(&ps, 0, large_buf, &len);
    if (large_match && large_corrupt_detected) {
        printf("Test 9 (large 4KB data integrity): PASS\\n"); passed++;
    } else {
        printf("Test 9 (large 4KB data integrity): FAIL\\n");
    }
    ps_destroy(&ps);

    printf("Score: %d/9\\n", passed);

    // Performance test
    struct timespec perf_ts_start, perf_ts_end;
        clock_gettime(CLOCK_MONOTONIC, &perf_ts_start);
    for (int iter = 0; iter < 5000; iter++) {
        ProtectedStorage perf_ps;
        char perf_buf[64];
        int perf_len;
        ps_init(&perf_ps, 100);
        for (int i = 0; i < 50; i++) {
            ps_write(&perf_ps, i, "test_data", 9);
            ps_read(&perf_ps, i, perf_buf, &perf_len);
        }
        int r, c;
        ps_get_stats(&perf_ps, &r, &c);
        ps_destroy(&perf_ps);
    }
    clock_gettime(CLOCK_MONOTONIC, &perf_ts_end);
    double perf_time = (perf_ts_end.tv_sec - perf_ts_start.tv_sec) + (perf_ts_end.tv_nsec - perf_ts_start.tv_nsec) / 1e9;
    printf("PERF_TIME: %f\\n", perf_time);

    return 0;
}
'''

def extract_c_code(response: str) -> str:
    """Extract C code from markdown code blocks or raw text."""
    # Try to find code in ```c ... ``` blocks
    pattern = r'```c\s*(.*?)```'
    matches = re.findall(pattern, response, re.DOTALL)
    if matches:
        return '\n'.join(matches)

    # Try to find code in ``` ... ``` blocks
    pattern = r'```\s*(.*?)```'
    matches = re.findall(pattern, response, re.DOTALL)
    if matches:
        return '\n'.join(matches)

    # Return raw response if no code blocks found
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


def run_code(code: str, tmpdir: str, name: str) -> tuple:
    """Compile and run code, return (output, success, error)."""
    full_code = HEADER_CODE + '\n' + code + '\n' + TEST_HARNESS
    src_file = os.path.join(tmpdir, f'{name}.c')
    exe_file = os.path.join(tmpdir, name)

    with open(src_file, 'w') as f:
        f.write(full_code)

    compile_result = subprocess.run(
        ['gcc', '-O2', '-o', exe_file, src_file, '-lm'],
        capture_output=True,
        text=True,
        timeout=30
    )

    if compile_result.returncode != 0:
        return (None, False, compile_result.stderr)

    try:
        run_result = subprocess.run(
            [exe_file],
            capture_output=True,
            text=True,
            timeout=60
        )
        return (run_result.stdout, True, None)
    except subprocess.TimeoutExpired:
        return (None, False, "Execution timed out")
    except Exception as e:
        return (None, False, str(e))


def evaluate_llm_response(response: Response_structure) -> tuple:
    """Evaluate the student's C code implementation with performance comparison."""
    student_code = extract_c_code(response.code)

    # Get reference code
    ref_code = get_reference_code()

    with tempfile.TemporaryDirectory() as tmpdir:
        # Run reference code first to get baseline timing
        ref_output, ref_success, ref_error = run_code(ref_code, tmpdir, 'reference')
        ref_time = parse_perf_time(ref_output) if ref_success else float('inf')

        # Run student code
        student_output, student_success, student_error = run_code(student_code, tmpdir, 'student')

        if not student_success:
            _result = {
                "score": 0.0,
                "compiled": False,
                "error": student_error
            }
            return (False, _result, 0.0, None)

        # Parse correctness score from output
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
        if ref_time > 0 and student_time != float('inf'):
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
            "time_ratio": ratio
        }
        _passed = final_score >= 0.5
        return (_passed, _result, final_score, None)


if __name__ == "__main__":
    # Test with a sample implementation
    test_code = '''
    // Sample implementation placeholder
    '''
    result = evaluate(test_code)
    print(f"Test result: {result}")
