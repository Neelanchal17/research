#!/usr/bin/env python3
import sys
import os

# Add current directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from output_structure import Response_structure

"""
Evaluation script for: Basic Implementation Question 8: Device Buffer Pool
Compiles and runs the student's C code with the test harness.
"""

import subprocess
import tempfile
import re

HEADER_CODE = '''
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdbool.h>
#include <stdint.h>

struct buffer_pool {
    uint8_t **buffers;
    bool *allocated;
    int num_buffers;
    size_t buffer_size;
    int *free_list;
    int free_top;
};

/* Student's implementation */
'''

TEST_HARNESS = '''
int main() {
struct buffer_pool pool;
    int passed = 0;

    pool_init(&pool, 4, 4096);

    /* Test 1: Check initial state */
    if (pool_available_count(&pool) == 4) {
        printf("Test 1 (initial count): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (initial count): FAIL\\n");
    }

    /* Test 2: Allocate buffers */
    int buf1 = pool_allocate(&pool);
    int buf2 = pool_allocate(&pool);
    if (buf1 >= 0 && buf2 >= 0 && buf1 != buf2) {
        printf("Test 2 (allocate buffers): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (allocate buffers): FAIL\\n");
    }

    /* Test 3: Check availability after allocation */
    if (pool_available_count(&pool) == 2) {
        printf("Test 3 (availability after alloc): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (availability after alloc): FAIL\\n");
    }

    /* Test 4: Check allocation status */
    /* Find an unallocated buffer dynamically (don't assume allocation order) */
    int unalloc = -1;
    for (int i = 0; i < 4; i++) {
        if (i != buf1 && i != buf2) { unalloc = i; break; }
    }
    if (pool_is_allocated(&pool, buf1) && unalloc >= 0 && !pool_is_allocated(&pool, unalloc)) {
        printf("Test 4 (allocation status): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (allocation status): FAIL\\n");
    }

    /* Test 5: Release and check count */
    pool_release(&pool, buf1);
    if (pool_available_count(&pool) == 3) {
        printf("Test 5 (release buffer): PASS\\n");
        passed++;
    } else {
        printf("Test 5 (release buffer): FAIL\\n");
    }

    /* Test 6: Reallocate should reuse freed buffer */
    int buf3 = pool_allocate(&pool);
    if (buf3 == buf1) {
        printf("Test 6 (reuse freed buffer): PASS\\n");
        passed++;
    } else {
        printf("Test 6 (reuse freed buffer): FAIL\\n");
    }

    /* Test 7: Test buffer access */
    uint8_t *buf = pool_get_buffer(&pool, buf2);
    if (buf != NULL) {
        printf("Test 7 (buffer access): PASS\\n");
        passed++;
    } else {
        printf("Test 7 (buffer access): FAIL\\n");
    }

    /* Test 8: Exhaust pool */
    pool_allocate(&pool);  /* buf4 */
    pool_allocate(&pool);  /* This should be the last one */
    if (pool_allocate(&pool) == -1) {
        printf("Test 8 (pool exhausted): PASS\\n");
        passed++;
    } else {
        printf("Test 8 (pool exhausted): FAIL\\n");
    }

    pool_destroy(&pool);

    printf("Score: %d/8\\n", passed);
    return passed == 8 ? 0 : 1;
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


def evaluate_llm_response(response: Response_structure) -> tuple:
    """Evaluate the student's C code implementation."""
    # Extract the response field
    response_text = response.code

    student_code = extract_c_code(response_text)

    full_code = HEADER_CODE + '\n' + student_code + '\n' + TEST_HARNESS

    with tempfile.TemporaryDirectory() as tmpdir:
        src_file = os.path.join(tmpdir, 'solution.c')
        exe_file = os.path.join(tmpdir, 'solution')

        with open(src_file, 'w') as f:
            f.write(full_code)

        compile_result = subprocess.run(
            ['gcc', '-o', exe_file, src_file, '-lm'],
            capture_output=True,
            text=True,
            timeout=30
        )

        if compile_result.returncode != 0:
            _score = 0.0
            _passed = _score >= 0.5
            _result = {
                "score": 0.0,
                "compiled": False,
                "error": compile_result.stderr
            }
            return (_passed, _result, _score, None)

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
                _score = passed / total
                _passed = _score >= 0.5
                _result = {
                    "score": passed / total,
                    "passed": passed,
                    "total": total,
                    "compiled": True,
                    "output": output
                }
                return (_passed, _result, _score, None)
            else:
                _score = 0.0
                _passed = _score >= 0.5
                _result = {
                    "score": 0.0,
                    "compiled": True,
                    "error": "Could not parse score from output",
                    "output": output
                }
                return (_passed, _result, _score, None)
        except subprocess.TimeoutExpired:
            _score = 0.0
            _passed = _score >= 0.5
            _result = {
                "score": 0.0,
                "compiled": True,
                "error": "Execution timed out"
            }
            return (_passed, _result, _score, None)
        except Exception as e:
            _score = 0.0
            _passed = _score >= 0.5
            _result = {
                "score": 0.0,
                "compiled": True,
                "error": str(e)
            }
            return (_passed, _result, _score, None)


if __name__ == "__main__":
    test_response = Response_structure(code="test")
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")
