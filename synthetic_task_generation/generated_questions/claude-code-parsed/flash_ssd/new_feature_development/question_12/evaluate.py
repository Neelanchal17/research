#!/usr/bin/env python3
"""
Evaluation script for: Flash SSD New Feature - Question 12
Compiles and runs the student's C code with the test harness.
"""

import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from output_structure import Response_structure

import subprocess
import tempfile
import os
import re

HEADER_CODE = '''
#include <stdio.h>
#include <stdint.h>
#include <stdbool.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>

typedef struct {
    char **cache_data;
    int *cache_lba;
    bool *cache_dirty;
    int cache_size;
    int cache_used;
    bool power_loss_detected;
    char **persisted_data;
    int num_pages;
} PowerLossProtection;
'''

TEST_HARNESS = '''
int main() {
    PowerLossProtection plp;
    int passed = 0;

    // Test 1: dirty tracking
    plp_init(&plp, 16, 1000);
    plp_write(&plp, 0, "data_A");
    plp_write(&plp, 1, "data_B");

    int dirty = plp_get_dirty_count(&plp);
    if (dirty == 2) { printf("Test 1 (dirty tracking): PASS\\n"); passed++; }
    else { printf("Test 1 (dirty tracking): FAIL\\n"); }
    plp_destroy(&plp);

    // Test 2: flush persist
    plp_init(&plp, 16, 1000);
    plp_write(&plp, 0, "data_A");
    plp_flush(&plp);
    char *r0 = plp_read(&plp, 0);
    if (r0 && strcmp(r0, "data_A") == 0) { printf("Test 2 (flush persist): PASS\\n"); passed++; }
    else { printf("Test 2 (flush persist): FAIL\\n"); }
    plp_destroy(&plp);

    // Test 3: power loss recovery
    plp_init(&plp, 16, 1000);
    plp_write(&plp, 5, "critical");
    plp_simulate_power_loss(&plp);
    int flushed = plp_emergency_flush(&plp);
    char *r5 = plp_read(&plp, 5);

    if (flushed >= 1 && r5 && strcmp(r5, "critical") == 0) {
        printf("Test 3 (power loss recovery): PASS\\n"); passed++;
    } else {
        printf("Test 3 (power loss recovery): FAIL\\n");
    }
    plp_destroy(&plp);

    // Test 4: Boundary condition - cache full eviction
    plp_init(&plp, 4, 100);
    for (int i = 0; i < 8; i++) {
        char data[32];
        sprintf(data, "data_%d", i);
        plp_write(&plp, i, data);
    }
    // Should have flushed some data to make room
    char *r7 = plp_read(&plp, 7);
    char *r0_check = plp_read(&plp, 0);
    if (r7 && strcmp(r7, "data_7") == 0 && r0_check && strcmp(r0_check, "data_0") == 0) {
        printf("Test 4 (cache eviction): PASS\\n"); passed++;
    } else {
        printf("Test 4 (cache eviction): FAIL\\n");
    }
    plp_destroy(&plp);

    // Test 5: Error handling - invalid LBA access
    plp_init(&plp, 16, 100);
    bool write_invalid = plp_write(&plp, -1, "data");
    bool write_invalid2 = plp_write(&plp, 100, "data");
    char *read_invalid = plp_read(&plp, -1);
    char *read_invalid2 = plp_read(&plp, 100);
    if (!write_invalid && !write_invalid2 && !read_invalid && !read_invalid2) {
        printf("Test 5 (invalid LBA handling): PASS\\n"); passed++;
    } else {
        printf("Test 5 (invalid LBA handling): FAIL\\n");
    }
    plp_destroy(&plp);

    // Test 6: Stress test - overwrite same page multiple times
    plp_init(&plp, 16, 100);
    for (int i = 0; i < 100; i++) {
        char data[32];
        sprintf(data, "version_%d", i);
        plp_write(&plp, 0, data);
    }
    plp_flush(&plp);
    char *final = plp_read(&plp, 0);
    if (final && strcmp(final, "version_99") == 0 && plp_get_dirty_count(&plp) == 0) {
        printf("Test 6 (overwrite stress): PASS\\n"); passed++;
    } else {
        printf("Test 6 (overwrite stress): FAIL\\n");
    }
    plp_destroy(&plp);

    // Test 7: High load - 500 writes with periodic flushes
    plp_init(&plp, 32, 1000);
    bool high_write_ok = true;
    for (int i = 0; i < 500; i++) {
        char data[64];
        sprintf(data, "high_load_page_%d_data", i);
        if (!plp_write(&plp, i % 1000, data)) {
            high_write_ok = false;
            break;
        }
        // Flush every 50 writes
        if (i % 50 == 49) {
            plp_flush(&plp);
        }
    }
    // All data should be readable
    bool all_readable = true;
    for (int i = 0; i < 500; i++) {
        char *r = plp_read(&plp, i % 1000);
        if (!r) {
            all_readable = false;
            break;
        }
    }
    if (high_write_ok && all_readable) {
        printf("Test 7 (500 write high load): PASS\\n"); passed++;
    } else {
        printf("Test 7 (500 write high load): FAIL\\n");
    }
    plp_destroy(&plp);

    // Test 8: Power loss during heavy write - emergency flush saves data
    plp_init(&plp, 16, 500);
    // Write 100 pages
    for (int i = 0; i < 100; i++) {
        char data[32];
        sprintf(data, "critical_data_%d", i);
        plp_write(&plp, i, data);
    }
    // Simulate power loss
    plp_simulate_power_loss(&plp);
    // Emergency flush with capacitor backup
    int emergency_saved = plp_emergency_flush(&plp);
    // All 100 should have been saved
    bool all_saved = true;
    for (int i = 0; i < 100; i++) {
        char expected[32];
        sprintf(expected, "critical_data_%d", i);
        char *r = plp_read(&plp, i);
        if (!r || strcmp(r, expected) != 0) {
            all_saved = false;
            break;
        }
    }
    if (emergency_saved > 0 && all_saved) {
        printf("Test 8 (power loss emergency flush): PASS\\n"); passed++;
    } else {
        printf("Test 8 (power loss emergency flush): FAIL (saved=%d)\\n", emergency_saved);
    }
    plp_destroy(&plp);

    // Test 9: Cache coherency - writes to same page in cache
    plp_init(&plp, 8, 100);
    // Write to page 0 multiple times
    plp_write(&plp, 0, "version_1");
    plp_write(&plp, 0, "version_2");
    plp_write(&plp, 0, "version_3");
    // Read should return latest
    char *coherent_read = plp_read(&plp, 0);
    bool coherent_before_flush = coherent_read && strcmp(coherent_read, "version_3") == 0;
    // Flush
    plp_flush(&plp);
    // Read from persisted should still be version_3
    char *coherent_after_flush = plp_read(&plp, 0);
    bool coherent_after = coherent_after_flush && strcmp(coherent_after_flush, "version_3") == 0;
    // Write new version
    plp_write(&plp, 0, "version_4");
    char *coherent_new = plp_read(&plp, 0);
    bool coherent_new_ok = coherent_new && strcmp(coherent_new, "version_4") == 0;

    if (coherent_before_flush && coherent_after && coherent_new_ok) {
        printf("Test 9 (cache coherency): PASS\\n"); passed++;
    } else {
        printf("Test 9 (cache coherency): FAIL\\n");
    }
    plp_destroy(&plp);

    printf("Score: %d/9\\n", passed);

    // Performance test
    struct timespec perf_ts_start, perf_ts_end;
        clock_gettime(CLOCK_MONOTONIC, &perf_ts_start);
    for (int iter = 0; iter < 5000; iter++) {
        PowerLossProtection perf_plp;
        plp_init(&perf_plp, 16, 100);
        for (int i = 0; i < 20; i++) {
            plp_write(&perf_plp, i % 100, "data");
        }
        plp_get_dirty_count(&perf_plp);
        plp_flush(&perf_plp);
        for (int i = 0; i < 10; i++) {
            plp_read(&perf_plp, i);
        }
        plp_simulate_power_loss(&perf_plp);
        plp_emergency_flush(&perf_plp);
        plp_destroy(&perf_plp);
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


def evaluate_llm_response(response: Response_structure) -> tuple:
    """Evaluate the student's C code implementation."""
    student_code = extract_c_code(response.code)

    # Combine all code
    full_code = HEADER_CODE + '\n' + student_code + '\n' + TEST_HARNESS

    with tempfile.TemporaryDirectory() as tmpdir:
        src_file = os.path.join(tmpdir, 'solution.c')
        exe_file = os.path.join(tmpdir, 'solution')

        # Write source file
        with open(src_file, 'w') as f:
            f.write(full_code)

        # Compile
        compile_result = subprocess.run(
            ['gcc', '-o', exe_file, src_file, '-lm'],
            capture_output=True,
            text=True,
            timeout=30
        )

        if compile_result.returncode != 0:
            _result = {
                "score": 0.0,
                "compiled": False,
                "error": compile_result.stderr
            }
            _score = _result.get("score", 0.0)
            _passed = _score >= 0.7
            return (_passed, _result, _score, None)

        # Run
        try:
            run_result = subprocess.run(
                [exe_file],
                capture_output=True,
                text=True,
                timeout=30
            )
            output = run_result.stdout

            # Parse score from output
            score_match = re.search(r'Score:\s*(\d+)/(\d+)', output)
            if score_match:
                passed = int(score_match.group(1))
                total = int(score_match.group(2))
                _result = {
                    "score": passed / total,
                    "passed": passed,
                    "total": total,
                    "compiled": True,
                    "output": output
                }
                _score = _result.get("score", 0.0)
                _passed = _score >= 0.7
                return (_passed, _result, _score, None)
            else:
                _result = {
                    "score": 0.0,
                    "compiled": True,
                    "error": "Could not parse score from output",
                    "output": output
                }
                _score = _result.get("score", 0.0)
                _passed = _score >= 0.7
                return (_passed, _result, _score, None)
        except subprocess.TimeoutExpired:
            _result = {
                "score": 0.0,
                "compiled": True,
                "error": "Execution timed out"
            }
            _score = _result.get("score", 0.0)
            _passed = _score >= 0.7
            return (_passed, _result, _score, None)
        except Exception as e:
            _result = {
                "score": 0.0,
                "compiled": True,
                "error": str(e)
            }
            _score = _result.get("score", 0.0)
            _passed = _score >= 0.7
            return (_passed, _result, _score, None)


if __name__ == "__main__":
    # Test with a sample implementation
    test_code = '''
    // Sample implementation placeholder
    '''
    result = evaluate(test_code)
    print(f"Test result: {result}")
