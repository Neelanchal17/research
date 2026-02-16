#!/usr/bin/env python3
"""
Evaluation script for: RAID Write-Back Cache
Compiles and runs the student's C code with the test harness.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from output_structure import Response_structure

import re
import subprocess
import tempfile

TEST_HARNESS = '''
#include <stdio.h>
#include <stdint.h>
#include <stdbool.h>
#include <string.h>

#define BLOCK_SIZE 8
#define MAX_CACHE_ENTRIES 8
#define NUM_DISKS 5
#define NUM_STRIPES 10

typedef struct {
    int stripe;
    int disk;
    uint8_t data[BLOCK_SIZE];
    bool dirty;
    int age;
} CacheEntry;

typedef struct {
    uint8_t disks[NUM_DISKS][NUM_STRIPES][BLOCK_SIZE];
    CacheEntry cache[MAX_CACHE_ENTRIES];
    int cache_count;
    int max_cache_size;
    int total_writes;
    int cache_hits;
    int flushes;
} CachedRAID;

__STUDENT_CODE__

int main() {
    CachedRAID array;
    uint8_t data[BLOCK_SIZE];
    uint8_t output[BLOCK_SIZE];
    int passed = 0;

    /* Test 1: Write goes to cache */
    cache_init(&array, 8);
    memset(data, 0xAA, BLOCK_SIZE);
    cache_write(&array, 0, 0, data);

    if (cache_dirty_count(&array) == 1) {
        printf("Test 1 (write to cache): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (write to cache): FAIL\\n");
    }

    /* Test 2: Read from cache hits */
    cache_init(&array, 8);
    memset(data, 0xBB, BLOCK_SIZE);
    cache_write(&array, 1, 1, data);
    cache_read(&array, 1, 1, output);

    if (memcmp(output, data, BLOCK_SIZE) == 0) {
        printf("Test 2 (read from cache): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (read from cache): FAIL\\n");
    }

    /* Test 3: Flush writes to disk */
    cache_init(&array, 8);
    memset(data, 0xCC, BLOCK_SIZE);
    cache_write(&array, 2, 2, data);
    cache_flush(&array);

    if (cache_dirty_count(&array) == 0 &&
        memcmp(array.disks[2][2], data, BLOCK_SIZE) == 0) {
        printf("Test 3 (flush to disk): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (flush to disk): FAIL\\n");
    }

    /* Test 4: Cache eviction when full */
    cache_init(&array, 4);
    for (int i = 0; i < 6; i++) {
        memset(data, i, BLOCK_SIZE);
        cache_write(&array, i, 0, data);
    }

    /* Should have evicted some entries */
    if (cache_dirty_count(&array) <= 4 && array.flushes > 0) {
        printf("Test 4 (cache eviction): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (cache eviction): FAIL (dirty=%d, flushes=%d)\\n",
               cache_dirty_count(&array), array.flushes);
    }

    printf("Score: %d/4\\n", passed);
    return passed == 4 ? 0 : 1;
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
    response_str = response.code

    """Evaluate the student's C code implementation."""
    student_code = extract_c_code(response_str)

    full_code = TEST_HARNESS.replace('__STUDENT_CODE__', student_code)

    with tempfile.TemporaryDirectory() as tmpdir:
        src_file = os.path.join(tmpdir, 'solution.c')
        exe_file = os.path.join(tmpdir, 'solution')

        with open(src_file, 'w') as f:
            f.write(full_code)

        try:
            compile_result = subprocess.run(
                ['gcc', '-o', exe_file, src_file, '-lm'],
                capture_output=True,
                text=True,
                timeout=30
            )
        except subprocess.TimeoutExpired:
            _result = {
                "score": 0.0,
                "compiled": False,
                "error": "Compilation timed out"
            }

            _score = _result["score"]

            _passed = _score >= 0.5

            return (_passed, _result, _score, None)
        if compile_result.returncode != 0:
            _result = {
                "score": 0.0,
                "compiled": False,
                "error": compile_result.stderr
            }

            _score = _result["score"]

            _passed = _score >= 0.5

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
                _result = {
                    "score": passed / total,
                    "passed": passed,
                    "total": total,
                    "compiled": True,
                    "output": output
                }

                _score = _result["score"]

                _passed = _score >= 0.5

                return (_passed, _result, _score, None)
            else:
                _result = {
                    "score": 0.0,
                    "compiled": True,
                    "error": "Could not parse score from output",
                    "output": output
                }

                _score = _result["score"]

                _passed = _score >= 0.5

                return (_passed, _result, _score, None)
        except subprocess.TimeoutExpired:
            _result = {
                "score": 0.0,
                "compiled": True,
                "error": "Execution timed out"
            }

            _score = _result["score"]

            _passed = _score >= 0.5

            return (_passed, _result, _score, None)
        except Exception as e:
            _result = {
                "score": 0.0,
                "compiled": True,
                "error": str(e)
            }

            _score = _result["score"]

            _passed = _score >= 0.5

            return (_passed, _result, _score, None)


if __name__ == "__main__":
    # Simple test
    test_response = Response_structure(code="test")
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")
