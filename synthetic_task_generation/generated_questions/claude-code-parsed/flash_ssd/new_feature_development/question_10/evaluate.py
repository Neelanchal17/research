#!/usr/bin/env python3
"""
Evaluation script for: Flash SSD New Feature - Question 10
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

typedef enum {
    ZONE_EMPTY,
    ZONE_OPEN,
    ZONE_CLOSED,
    ZONE_FULL,
    ZONE_OFFLINE
} ZoneState;

typedef struct {
    ZoneState *zone_states;
    int *write_pointers;
    char ***zone_data;
    int num_zones;
    int zone_size;
    int max_open_zones;
    int open_count;
} ZonedNamespace;
'''

TEST_HARNESS = '''
int main() {
    ZonedNamespace zns;
    int passed = 0;
    zns_init(&zns, 10, 1024, 3);

    zns_open_zone(&zns, 0);
    zns_write(&zns, 0, "data1");
    zns_write(&zns, 0, "data2");

    if (zns_get_write_pointer(&zns, 0) == 2) {
        printf("Test 1 (sequential write): PASS\\n"); passed++;
    } else {
        printf("Test 1 (sequential write): FAIL\\n");
    }

    zns_reset_zone(&zns, 0);
    if (zns_get_write_pointer(&zns, 0) == 0 && zns_get_state(&zns, 0) == ZONE_EMPTY) {
        printf("Test 2 (zone reset): PASS\\n"); passed++;
    } else {
        printf("Test 2 (zone reset): FAIL\\n");
    }

    zns_init(&zns, 10, 1024, 3);
    int failures = 0;
    for (int i = 0; i < 5; i++) {
        if (!zns_open_zone(&zns, i)) failures++;
    }

    if (failures >= 2) {
        printf("Test 3 (open zone limit): PASS\\n"); passed++;
    } else {
        printf("Test 3 (open zone limit): FAIL (failures=%d)\\n", failures);
    }

    // Test 4: Boundary condition - zone becomes full
    zns_destroy(&zns);
    zns_init(&zns, 10, 5, 3);  // Small zone size for testing
    zns_open_zone(&zns, 0);
    for (int i = 0; i < 5; i++) {
        zns_write(&zns, 0, "data");
    }
    // Zone should now be full
    ZoneState state_after_full = zns_get_state(&zns, 0);
    int write_after_full = zns_write(&zns, 0, "overflow");
    if (state_after_full == ZONE_FULL && write_after_full == -1) {
        printf("Test 4 (zone full handling): PASS\\n"); passed++;
    } else {
        printf("Test 4 (zone full handling): FAIL (state=%d, write=%d)\\n", state_after_full, write_after_full);
    }

    // Test 5: Error handling - invalid zone operations
    zns_destroy(&zns);
    zns_init(&zns, 10, 100, 3);
    bool open_invalid = zns_open_zone(&zns, -1);
    bool open_invalid2 = zns_open_zone(&zns, 10);
    int wp_invalid = zns_get_write_pointer(&zns, -1);
    ZoneState state_invalid = zns_get_state(&zns, -1);
    if (!open_invalid && !open_invalid2 && wp_invalid == -1 && state_invalid == ZONE_OFFLINE) {
        printf("Test 5 (invalid zone handling): PASS\\n"); passed++;
    } else {
        printf("Test 5 (invalid zone handling): FAIL\\n");
    }

    // Test 6: Stress test - close and reopen zones
    zns_destroy(&zns);
    zns_init(&zns, 10, 100, 2);
    zns_open_zone(&zns, 0);
    zns_open_zone(&zns, 1);
    bool third_fails = !zns_open_zone(&zns, 2);  // Should fail, max 2 open
    zns_close_zone(&zns, 0);  // Close zone 0
    bool third_now_works = zns_open_zone(&zns, 2);  // Should work now
    if (third_fails && third_now_works && zns.open_count == 2) {
        printf("Test 6 (close and reopen): PASS\\n"); passed++;
    } else {
        printf("Test 6 (close and reopen): FAIL\\n");
    }

    zns_destroy(&zns);

    // Test 7: High load - sequential writes to 50 zones
    zns_init(&zns, 50, 100, 10);
    bool high_load_ok = true;
    // Fill zones sequentially, respecting max open limit
    int zones_filled = 0;
    for (int z = 0; z < 50 && high_load_ok; z++) {
        if (!zns_open_zone(&zns, z)) {
            // Max open reached, close oldest
            if (z >= 10) {
                // Zone z-10 should be full by now, try opening
                continue;
            }
        }
        for (int w = 0; w < 100; w++) {
            char data[32];
            sprintf(data, "zone%d_write%d", z, w);
            if (zns_write(&zns, z, data) < 0 && zns_get_state(&zns, z) != ZONE_FULL) {
                high_load_ok = false;
                break;
            }
        }
        zones_filled++;
    }
    // Check first few zones are full
    bool first_zones_full = true;
    for (int z = 0; z < 10; z++) {
        if (zns_get_state(&zns, z) != ZONE_FULL || zns_get_write_pointer(&zns, z) != 100) {
            first_zones_full = false;
            break;
        }
    }
    if (first_zones_full) {
        printf("Test 7 (50 zone high load): PASS\\n"); passed++;
    } else {
        printf("Test 7 (50 zone high load): FAIL\\n");
    }
    zns_destroy(&zns);

    // Test 8: Zone state transitions - comprehensive state machine test
    zns_init(&zns, 10, 50, 3);
    // Empty -> Open
    bool empty_to_open = (zns_get_state(&zns, 0) == ZONE_EMPTY);
    zns_open_zone(&zns, 0);
    bool opened = (zns_get_state(&zns, 0) == ZONE_OPEN);
    // Open -> Closed
    zns_close_zone(&zns, 0);
    bool closed = (zns_get_state(&zns, 0) == ZONE_CLOSED);
    // Closed -> Open (reopen)
    zns_open_zone(&zns, 0);
    bool reopened = (zns_get_state(&zns, 0) == ZONE_OPEN);
    // Open -> Full (fill completely)
    for (int i = 0; i < 50; i++) {
        zns_write(&zns, 0, "data");
    }
    bool full = (zns_get_state(&zns, 0) == ZONE_FULL);
    // Full -> Empty (reset)
    zns_reset_zone(&zns, 0);
    bool reset_to_empty = (zns_get_state(&zns, 0) == ZONE_EMPTY && zns_get_write_pointer(&zns, 0) == 0);

    if (empty_to_open && opened && closed && reopened && full && reset_to_empty) {
        printf("Test 8 (zone state transitions): PASS\\n"); passed++;
    } else {
        printf("Test 8 (zone state transitions): FAIL\\n");
    }
    zns_destroy(&zns);

    // Test 9: Open zone limit stress - rapid open/close cycles
    zns_init(&zns, 20, 100, 5);
    bool limit_stress_ok = true;
    // Cycle 100 times: open max zones, close all, repeat
    for (int cycle = 0; cycle < 100 && limit_stress_ok; cycle++) {
        // Open 5 zones
        for (int z = 0; z < 5; z++) {
            int zone_id = (cycle * 5 + z) % 20;
            zns_reset_zone(&zns, zone_id);  // Reset first to ensure empty
            if (!zns_open_zone(&zns, zone_id)) {
                // Might fail if already open from previous iteration
            }
        }
        // Close all
        for (int z = 0; z < 20; z++) {
            zns_close_zone(&zns, z);
        }
    }
    // After all cycles, should be able to open 5 zones
    int final_opens = 0;
    for (int z = 0; z < 5; z++) {
        zns_reset_zone(&zns, z);
        if (zns_open_zone(&zns, z)) final_opens++;
    }
    // 6th should fail
    zns_reset_zone(&zns, 5);
    bool sixth_fails = !zns_open_zone(&zns, 5);
    if (final_opens == 5 && sixth_fails) {
        printf("Test 9 (open zone limit stress): PASS\\n"); passed++;
    } else {
        printf("Test 9 (open zone limit stress): FAIL (opens=%d)\\n", final_opens);
    }
    zns_destroy(&zns);

    printf("Score: %d/9\\n", passed);

    // Performance test
    struct timespec perf_ts_start, perf_ts_end;
        clock_gettime(CLOCK_MONOTONIC, &perf_ts_start);
    for (int iter = 0; iter < 5000; iter++) {
        ZonedNamespace perf_zns;
        zns_init(&perf_zns, 10, 50, 3);
        for (int z = 0; z < 3; z++) {
            zns_open_zone(&perf_zns, z);
            for (int w = 0; w < 10; w++) {
                zns_write(&perf_zns, z, "data");
            }
            zns_get_write_pointer(&perf_zns, z);
            zns_get_state(&perf_zns, z);
            zns_close_zone(&perf_zns, z);
        }
        zns_reset_zone(&perf_zns, 0);
        zns_destroy(&perf_zns);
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
