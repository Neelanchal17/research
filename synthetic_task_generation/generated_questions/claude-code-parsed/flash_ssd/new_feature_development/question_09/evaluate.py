#!/usr/bin/env python3
"""
Evaluation script for: Flash SSD New Feature - Question 09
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
#include <time.h>

typedef struct {
    uint32_t *read_counts;
    bool *pending_refresh;
    int num_blocks;
    int pages_per_block;
    int read_threshold;
    int pending_count;
} ReadDisturbManager;
'''

TEST_HARNESS = '''
int main() {
    ReadDisturbManager rdm;
    int passed = 0;
    rdm_init(&rdm, 64, 100000);

    for (int i = 0; i < 1000; i++) {
        rdm_record_read(&rdm, 0, i % 64);
    }

    if (rdm_get_read_count(&rdm, 0) == 1000) {
        printf("Test 1 (read counting): PASS\\n"); passed++;
    } else {
        printf("Test 1 (read counting): FAIL\\n");
    }

    rdm_init(&rdm, 64, 1000);
    for (int i = 0; i < 1001; i++) {
        rdm_record_read(&rdm, 0, 0);
    }

    if (rdm_needs_refresh(&rdm, 0)) {
        printf("Test 2 (threshold detection): PASS\\n"); passed++;
    } else {
        printf("Test 2 (threshold detection): FAIL\\n");
    }

    rdm_perform_refresh(&rdm, 0);
    if (rdm_get_read_count(&rdm, 0) == 0) {
        printf("Test 3 (refresh resets count): PASS\\n"); passed++;
    } else {
        printf("Test 3 (refresh resets count): FAIL\\n");
    }

    // Test 4: Boundary condition - exactly at threshold
    rdm_destroy(&rdm);
    rdm_init(&rdm, 64, 1000);
    for (int i = 0; i < 1000; i++) {
        rdm_record_read(&rdm, 0, 0);
    }
    bool at_threshold = rdm_needs_refresh(&rdm, 0);
    rdm_record_read(&rdm, 0, 0);
    bool over_threshold = rdm_needs_refresh(&rdm, 0);
    // At threshold (1000) should not need refresh, over (1001) should
    if (!at_threshold && over_threshold) {
        printf("Test 4 (threshold boundary): PASS\\n"); passed++;
    } else {
        printf("Test 4 (threshold boundary): FAIL (at=%d, over=%d)\\n", at_threshold, over_threshold);
    }

    // Test 5: Error handling - invalid block access
    rdm_destroy(&rdm);
    rdm_init(&rdm, 64, 1000);
    rdm_record_read(&rdm, -1, 0);  // Should not crash
    rdm_record_read(&rdm, 2000, 0);  // Should not crash
    uint32_t invalid_count = rdm_get_read_count(&rdm, -1);
    uint32_t invalid_count2 = rdm_get_read_count(&rdm, 2000);
    bool invalid_refresh = rdm_needs_refresh(&rdm, -1);
    if (invalid_count == 0 && invalid_count2 == 0 && !invalid_refresh) {
        printf("Test 5 (invalid block handling): PASS\\n"); passed++;
    } else {
        printf("Test 5 (invalid block handling): FAIL\\n");
    }

    // Test 6: Stress test - multiple blocks with different read patterns
    rdm_destroy(&rdm);
    rdm_init(&rdm, 64, 500);
    for (int block = 0; block < 100; block++) {
        for (int i = 0; i < (block + 1) * 10; i++) {
            rdm_record_read(&rdm, block, 0);
        }
    }
    // Block 49 should have 500 reads (not need refresh)
    // Block 50 should have 510 reads (need refresh)
    bool block_49_ok = !rdm_needs_refresh(&rdm, 49) && rdm_get_read_count(&rdm, 49) == 500;
    bool block_50_ok = rdm_needs_refresh(&rdm, 50) && rdm_get_read_count(&rdm, 50) == 510;
    if (block_49_ok && block_50_ok) {
        printf("Test 6 (multiple block stress): PASS\\n"); passed++;
    } else {
        printf("Test 6 (multiple block stress): FAIL (b49=%d/%u, b50=%d/%u)\\n",
               !rdm_needs_refresh(&rdm, 49), rdm_get_read_count(&rdm, 49),
               rdm_needs_refresh(&rdm, 50), rdm_get_read_count(&rdm, 50));
    }

    rdm_destroy(&rdm);

    // Test 7: High load - 100000 reads across 500 blocks
    rdm_init(&rdm, 64, 1000);
    for (int i = 0; i < 100000; i++) {
        rdm_record_read(&rdm, i % 500, i % 64);
    }
    // Each block gets 200 reads, threshold is 1000, so none should need refresh
    bool high_load_refresh_ok = true;
    for (int i = 0; i < 500; i++) {
        if (rdm_needs_refresh(&rdm, i)) {
            high_load_refresh_ok = false;
            break;
        }
        if (rdm_get_read_count(&rdm, i) != 200) {
            high_load_refresh_ok = false;
            break;
        }
    }
    if (high_load_refresh_ok) {
        printf("Test 7 (100000 read tracking): PASS\\n"); passed++;
    } else {
        printf("Test 7 (100000 read tracking): FAIL\\n");
    }
    rdm_destroy(&rdm);

    // Test 8: Hot block simulation - concentrated reads trigger refresh
    rdm_init(&rdm, 64, 500);
    // Simulate hot block pattern: block 0 gets 90% of reads
    for (int i = 0; i < 10000; i++) {
        if (i % 10 < 9) {
            rdm_record_read(&rdm, 0, i % 64);  // Hot block
        } else {
            rdm_record_read(&rdm, (i % 99) + 1, i % 64);  // Cold blocks
        }
    }
    // Block 0 should have 9000 reads (needs refresh)
    // Other blocks have ~100 reads each (no refresh)
    bool hot_block_ok = rdm_needs_refresh(&rdm, 0) && rdm_get_read_count(&rdm, 0) == 9000;
    bool cold_blocks_ok = true;
    for (int i = 1; i < 100; i++) {
        if (rdm_needs_refresh(&rdm, i)) {
            cold_blocks_ok = false;
            break;
        }
    }
    if (hot_block_ok && cold_blocks_ok) {
        printf("Test 8 (hot block pattern): PASS\\n"); passed++;
    } else {
        printf("Test 8 (hot block pattern): FAIL\\n");
    }
    rdm_destroy(&rdm);

    // Test 9: Refresh and re-accumulation cycle
    rdm_init(&rdm, 64, 100);
    // First read cycle - exceed threshold
    for (int i = 0; i < 150; i++) {
        rdm_record_read(&rdm, 0, i % 64);
    }
    bool needs_first = rdm_needs_refresh(&rdm, 0);
    rdm_perform_refresh(&rdm, 0);
    bool reset_ok = rdm_get_read_count(&rdm, 0) == 0 && !rdm_needs_refresh(&rdm, 0);
    // Second read cycle - accumulate again
    for (int i = 0; i < 75; i++) {
        rdm_record_read(&rdm, 0, i % 64);
    }
    bool partial_ok = rdm_get_read_count(&rdm, 0) == 75 && !rdm_needs_refresh(&rdm, 0);
    // Continue to exceed threshold again
    for (int i = 0; i < 50; i++) {
        rdm_record_read(&rdm, 0, i % 64);
    }
    bool needs_second = rdm_needs_refresh(&rdm, 0);

    if (needs_first && reset_ok && partial_ok && needs_second) {
        printf("Test 9 (refresh cycle): PASS\\n"); passed++;
    } else {
        printf("Test 9 (refresh cycle): FAIL\\n");
    }
    rdm_destroy(&rdm);

    printf("Score: %d/9\\n", passed);

    // Performance test
    struct timespec perf_ts_start, perf_ts_end;
        clock_gettime(CLOCK_MONOTONIC, &perf_ts_start);
    for (int iter = 0; iter < 10000; iter++) {
        ReadDisturbManager perf_rdm;
        rdm_init(&perf_rdm, 64, 1000);
        for (int i = 0; i < 100; i++) {
            rdm_record_read(&perf_rdm, i % 10, i % 64);
        }
        rdm_get_read_count(&perf_rdm, 0);
        rdm_needs_refresh(&perf_rdm, 0);
        rdm_perform_refresh(&perf_rdm, 0);
        rdm_destroy(&perf_rdm);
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
