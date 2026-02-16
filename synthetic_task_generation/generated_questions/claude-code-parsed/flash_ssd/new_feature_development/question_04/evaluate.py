#!/usr/bin/env python3
"""
Evaluation script for: Flash SSD New Feature - Question 04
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
    char **block_data;
    bool *erased;
    int num_blocks;
    int pages_per_block;
} SecureErase;
'''

TEST_HARNESS = '''
int main() {
    SecureErase se;
    int passed = 0;
    se_init(&se, 100, 256);

    bool result = se_secure_erase_block(&se, 0);
    if (result && se_verify_sanitization(&se, 0)) {
        printf("Test 1 (single block erase): PASS\\n"); passed++;
    } else {
        printf("Test 1 (single block erase): FAIL\\n");
    }

    int count = se_secure_erase_range(&se, 10, 10);
    if (count == 10) {
        printf("Test 2 (range erase): PASS\\n"); passed++;
    } else {
        printf("Test 2 (range erase): FAIL\\n");
    }

    se_init(&se, 10, 256);
    int passes = se_full_sanitize(&se, "single");
    if (passes >= 1) {
        printf("Test 3 (full sanitize): PASS\\n"); passed++;
    } else {
        printf("Test 3 (full sanitize): FAIL\\n");
    }

    // Test 4: Boundary condition - first and last block
    se_destroy(&se);
    se_init(&se, 100, 256);
    bool first_ok = se_secure_erase_block(&se, 0) && se_verify_sanitization(&se, 0);
    bool last_ok = se_secure_erase_block(&se, 99) && se_verify_sanitization(&se, 99);
    if (first_ok && last_ok) {
        printf("Test 4 (boundary blocks): PASS\\n"); passed++;
    } else {
        printf("Test 4 (boundary blocks): FAIL\\n");
    }

    // Test 5: Error handling - invalid block access
    se_destroy(&se);
    se_init(&se, 100, 256);
    bool invalid1 = se_secure_erase_block(&se, -1);
    bool invalid2 = se_secure_erase_block(&se, 100);
    bool verify_invalid1 = se_verify_sanitization(&se, -1);
    bool verify_invalid2 = se_verify_sanitization(&se, 100);
    if (!invalid1 && !invalid2 && !verify_invalid1 && !verify_invalid2) {
        printf("Test 5 (invalid block handling): PASS\\n"); passed++;
    } else {
        printf("Test 5 (invalid block handling): FAIL\\n");
    }

    // Test 6: Stress test - DOD method and verify all blocks
    se_destroy(&se);
    se_init(&se, 50, 64);
    int dod_passes = se_full_sanitize(&se, "dod");
    bool all_verified = true;
    for (int i = 0; i < 50; i++) {
        if (!se_verify_sanitization(&se, i)) {
            all_verified = false;
            break;
        }
    }
    if (dod_passes >= 3 && all_verified) {
        printf("Test 6 (DOD full sanitize): PASS\\n"); passed++;
    } else {
        printf("Test 6 (DOD full sanitize): FAIL (passes=%d, verified=%d)\\n", dod_passes, all_verified);
    }

    se_destroy(&se);

    // Test 7: High load - erase 500 blocks and verify
    se_init(&se, 500, 64);
    int erased_count = se_secure_erase_range(&se, 0, 500);
    bool all_500_verified = true;
    for (int i = 0; i < 500; i++) {
        if (!se_verify_sanitization(&se, i)) {
            all_500_verified = false;
            break;
        }
    }
    if (erased_count == 500 && all_500_verified) {
        printf("Test 7 (500 block erase): PASS\\n"); passed++;
    } else {
        printf("Test 7 (500 block erase): FAIL (erased=%d)\\n", erased_count);
    }
    se_destroy(&se);

    // Test 8: Large block with verification - simulate real SSD page size
    se_init(&se, 10, 512);  // 512 pages per block (2MB blocks with 4KB pages)
    se_secure_erase_block(&se, 0);
    bool large_block_verified = se_verify_sanitization(&se, 0);
    // Write some data then erase again
    if (se.block_data[0]) {
        memset(se.block_data[0], 0xAB, 512 * 4096);
        se.erased[0] = false;
    }
    se_secure_erase_block(&se, 0);
    bool large_block_verified_again = se_verify_sanitization(&se, 0);
    if (large_block_verified && large_block_verified_again) {
        printf("Test 8 (large block erase): PASS\\n"); passed++;
    } else {
        printf("Test 8 (large block erase): FAIL\\n");
    }
    se_destroy(&se);

    // Test 9: Partial range erase - complex boundaries
    se_init(&se, 100, 64);
    // Erase blocks 25-74 (50 blocks in the middle)
    int middle_erased = se_secure_erase_range(&se, 25, 50);
    bool before_ok = true, middle_ok = true, after_ok = true;
    for (int i = 0; i < 25; i++) {
        if (se.erased[i]) before_ok = false;  // Should NOT be erased
    }
    for (int i = 25; i < 75; i++) {
        if (!se_verify_sanitization(&se, i)) middle_ok = false;
    }
    for (int i = 75; i < 100; i++) {
        if (se.erased[i]) after_ok = false;  // Should NOT be erased
    }
    if (middle_erased == 50 && before_ok && middle_ok && after_ok) {
        printf("Test 9 (partial range erase): PASS\\n"); passed++;
    } else {
        printf("Test 9 (partial range erase): FAIL\\n");
    }
    se_destroy(&se);

    printf("Score: %d/9\\n", passed);

    // Performance test
    struct timespec perf_ts_start, perf_ts_end;
        clock_gettime(CLOCK_MONOTONIC, &perf_ts_start);
    for (int iter = 0; iter < 100; iter++) {
        SecureErase perf_se;
        se_init(&perf_se, 10, 8);
        se_secure_erase_block(&perf_se, 0);
        se_verify_sanitization(&perf_se, 0);
        se_secure_erase_range(&perf_se, 2, 5);
        se_full_sanitize(&perf_se, "single");
        se_destroy(&perf_se);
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
    from ref_answer.ref_answer import get_reference_answer_response_structure
    ref_answer = get_reference_answer_response_structure()
    result = evaluate_llm_response(ref_answer)
    print(f"Reference answer result: {result}")
