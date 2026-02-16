#!/usr/bin/env python3
"""
Evaluation script for: Flash SSD New Feature - Question 08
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
    int block;
    char reason[32];
    int replacement;
} BadBlockEntry;

typedef struct {
    BadBlockEntry *bad_blocks;
    int num_bad;
    int *spare_blocks;
    int spare_count;
    int total_blocks;
    int reserved_blocks;
} BadBlockManager;
'''

TEST_HARNESS = '''
int main() {
    BadBlockManager bbm;
    int passed = 0;
    bbm_init(&bbm, 100, 10);

    int repl = bbm_mark_bad(&bbm, 5, "erase_failed");
    if (repl >= 0 && bbm_is_bad(&bbm, 5) && bbm_get_replacement(&bbm, 5) == repl) {
        printf("Test 1 (mark and replace): PASS\\n"); passed++;
    } else {
        printf("Test 1 (mark and replace): FAIL\\n");
    }

    int initial = bbm_get_spare_count(&bbm);
    bbm_mark_bad(&bbm, 10, "test");

    if (bbm_get_spare_count(&bbm) == initial - 1) {
        printf("Test 2 (spare decrement): PASS\\n"); passed++;
    } else {
        printf("Test 2 (spare decrement): FAIL\\n");
    }

    if (bbm_get_bad_count(&bbm) == 2) {
        printf("Test 3 (bad block count): PASS\\n"); passed++;
    } else {
        printf("Test 3 (bad block count): FAIL\\n");
    }

    // Test 4: Boundary condition - exhaust all spares
    bbm_destroy(&bbm);
    bbm_init(&bbm, 100, 5);
    bool all_replaced = true;
    for (int i = 0; i < 5; i++) {
        int r = bbm_mark_bad(&bbm, i, "test");
        if (r < 0) all_replaced = false;
    }
    int no_spare = bbm_mark_bad(&bbm, 50, "no_spare_left");
    if (all_replaced && no_spare == -1 && bbm_get_spare_count(&bbm) == 0) {
        printf("Test 4 (exhaust spares): PASS\\n"); passed++;
    } else {
        printf("Test 4 (exhaust spares): FAIL\\n");
    }

    // Test 5: Error handling - double mark same block
    bbm_destroy(&bbm);
    bbm_init(&bbm, 100, 10);
    int first_repl = bbm_mark_bad(&bbm, 5, "first");
    int second_repl = bbm_mark_bad(&bbm, 5, "second");
    int spare_after = bbm_get_spare_count(&bbm);
    // Second mark should return same replacement without consuming another spare
    if (first_repl == second_repl && spare_after == 9 && bbm_get_bad_count(&bbm) == 1) {
        printf("Test 5 (double mark handling): PASS\\n"); passed++;
    } else {
        printf("Test 5 (double mark handling): FAIL (first=%d, second=%d, spares=%d, bad=%d)\\n",
               first_repl, second_repl, spare_after, bbm_get_bad_count(&bbm));
    }

    // Test 6: Stress test - mark multiple blocks and verify
    bbm_destroy(&bbm);
    bbm_init(&bbm, 1000, 50);
    bool stress_ok = true;
    for (int i = 0; i < 30; i++) {
        int r = bbm_mark_bad(&bbm, i * 10, "stress_test");
        if (r < 0) {
            stress_ok = false;
            break;
        }
        if (!bbm_is_bad(&bbm, i * 10)) {
            stress_ok = false;
            break;
        }
        if (bbm_get_replacement(&bbm, i * 10) != r) {
            stress_ok = false;
            break;
        }
    }
    if (stress_ok && bbm_get_bad_count(&bbm) == 30 && bbm_get_spare_count(&bbm) == 20) {
        printf("Test 6 (stress multiple bad blocks): PASS\\n"); passed++;
    } else {
        printf("Test 6 (stress multiple bad blocks): FAIL\\n");
    }

    bbm_destroy(&bbm);

    // Test 7: High load - mark 200 bad blocks
    bbm_init(&bbm, 5000, 250);
    bool high_load_ok = true;
    for (int i = 0; i < 200; i++) {
        char reason[32];
        sprintf(reason, "failure_%d", i);
        int r = bbm_mark_bad(&bbm, i * 20, reason);  // Spread across blocks
        if (r < 0) {
            high_load_ok = false;
            break;
        }
    }
    if (high_load_ok && bbm_get_bad_count(&bbm) == 200 && bbm_get_spare_count(&bbm) == 50) {
        printf("Test 7 (200 bad block marking): PASS\\n"); passed++;
    } else {
        printf("Test 7 (200 bad block marking): FAIL\\n");
    }
    bbm_destroy(&bbm);

    // Test 8: Replacement lookup efficiency - verify lookup correctness
    bbm_init(&bbm, 5000, 250);
    // Mark 200 bad blocks (within MAX_BAD=256 limit)
    for (int i = 0; i < 200; i++) {
        bbm_mark_bad(&bbm, i * 20, "test");
    }
    // Verify all replacements can be retrieved
    bool lookup_ok = true;
    for (int i = 0; i < 200; i++) {
        if (bbm_get_replacement(&bbm, i * 20) < 0) {
            lookup_ok = false;
            break;
        }
        if (!bbm_is_bad(&bbm, i * 20)) {
            lookup_ok = false;
            break;
        }
    }
    // Also verify unmarked blocks return -1 for replacement
    if (bbm_get_replacement(&bbm, 5) != -1) lookup_ok = false;  // Block 5 not marked
    if (lookup_ok) {
        printf("Test 8 (replacement lookup): PASS\\n"); passed++;
    } else {
        printf("Test 8 (replacement lookup): FAIL\\n");
    }
    bbm_destroy(&bbm);

    // Test 9: Mixed operations - interleaved marking, checking, and exhaustion
    bbm_init(&bbm, 1000, 100);
    bool mixed_ok = true;
    // Phase 1: Mark 50 blocks
    for (int i = 0; i < 50; i++) {
        int r = bbm_mark_bad(&bbm, i, "phase1");
        if (r < 0) mixed_ok = false;
    }
    // Phase 2: Check all are bad
    for (int i = 0; i < 50 && mixed_ok; i++) {
        if (!bbm_is_bad(&bbm, i)) mixed_ok = false;
    }
    // Phase 3: Mark 50 more
    for (int i = 50; i < 100 && mixed_ok; i++) {
        int r = bbm_mark_bad(&bbm, i, "phase3");
        if (r < 0) mixed_ok = false;
    }
    // Phase 4: Spares should be exhausted
    if (bbm_get_spare_count(&bbm) != 0) mixed_ok = false;
    // Phase 5: Next mark should fail
    int fail_mark = bbm_mark_bad(&bbm, 500, "should_fail");
    if (fail_mark != -1) mixed_ok = false;
    // Phase 6: Total bad count
    if (bbm_get_bad_count(&bbm) != 100) mixed_ok = false;

    if (mixed_ok) {
        printf("Test 9 (mixed operations): PASS\\n"); passed++;
    } else {
        printf("Test 9 (mixed operations): FAIL\\n");
    }
    bbm_destroy(&bbm);

    printf("Score: %d/9\\n", passed);

    // Performance test
    struct timespec perf_ts_start, perf_ts_end;
        clock_gettime(CLOCK_MONOTONIC, &perf_ts_start);
    for (int iter = 0; iter < 10000; iter++) {
        BadBlockManager perf_bbm;
        bbm_init(&perf_bbm, 100, 10);
        for (int i = 0; i < 5; i++) {
            bbm_mark_bad(&perf_bbm, i, "test");
            bbm_is_bad(&perf_bbm, i);
            bbm_get_replacement(&perf_bbm, i);
        }
        bbm_get_spare_count(&perf_bbm);
        bbm_get_bad_count(&perf_bbm);
        bbm_destroy(&perf_bbm);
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
