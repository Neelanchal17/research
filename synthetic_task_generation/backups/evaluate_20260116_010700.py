#!/usr/bin/env python3
"""
Evaluation script for: RAID Deferred Parity Update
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

#define NUM_DISKS 5
#define NUM_STRIPES 10
#define BLOCK_SIZE 8
#define MAX_PENDING 16

typedef struct {
    int stripe;
    int disk;
    uint8_t data[BLOCK_SIZE];
} PendingWrite;

typedef struct {
    uint8_t disks[NUM_DISKS][NUM_STRIPES][BLOCK_SIZE];
    PendingWrite pending[MAX_PENDING];
    int pending_count;
    bool stripe_dirty[NUM_STRIPES];
    int parity_updates_saved;
    int total_writes;
} DeferredRAID;

__STUDENT_CODE__

bool verify_parity(DeferredRAID *array, int stripe) {
    uint8_t xor_all[BLOCK_SIZE] = {0};
    for (int d = 0; d < NUM_DISKS; d++) {
        for (int i = 0; i < BLOCK_SIZE; i++) {
            xor_all[i] ^= array->disks[d][stripe][i];
        }
    }
    for (int i = 0; i < BLOCK_SIZE; i++) {
        if (xor_all[i] != 0) return false;
    }
    return true;
}

int main() {
    DeferredRAID array;
    uint8_t data[BLOCK_SIZE];
    int passed = 0;

    /* Test 1: Write marks stripe as dirty */
    deferred_init(&array);
    memset(data, 0xAA, BLOCK_SIZE);
    deferred_write(&array, 0, 0, data);

    if (!deferred_parity_valid(&array, 0)) {
        printf("Test 1 (write marks dirty): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (write marks dirty): FAIL\\n");
    }

    /* Test 2: Multiple writes to same stripe batched */
    deferred_init(&array);
    for (int d = 0; d < NUM_DISKS - 1; d++) {
        memset(data, d + 1, BLOCK_SIZE);
        deferred_write(&array, 0, d, data);
    }

    if (deferred_pending_count(&array, 0) == NUM_DISKS - 1) {
        printf("Test 2 (batched writes): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (batched writes): FAIL (pending=%d)\\n",
               deferred_pending_count(&array, 0));
    }

    /* Test 3: Flush computes valid parity */
    deferred_flush_stripe(&array, 0);

    if (deferred_parity_valid(&array, 0) && verify_parity(&array, 0)) {
        printf("Test 3 (flush parity): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (flush parity): FAIL\\n");
    }

    /* Test 4: Batching saves parity updates */
    deferred_init(&array);

    /* Write all data disks in stripe 0 */
    for (int d = 0; d < NUM_DISKS - 1; d++) {
        memset(data, d + 1, BLOCK_SIZE);
        deferred_write(&array, 0, d, data);
    }
    deferred_flush_stripe(&array, 0);

    /* Should have saved (N-1 - 1) = N-2 parity updates */
    int saved = deferred_updates_saved(&array);
    if (saved >= NUM_DISKS - 2) {
        printf("Test 4 (updates saved %d): PASS\\n", saved);
        passed++;
    } else {
        printf("Test 4 (updates saved %d): FAIL\\n", saved);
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
            _score = _result.get("score", 0.0)
            _passed = _score >= 0.5
            return (_passed, {"score": _score}, _score, None)
        if compile_result.returncode != 0:
            _result = {
                "score": 0.0,
                "compiled": False,
                "error": compile_result.stderr
            }
            _score = _result.get("score", 0.0)
            _passed = _score >= 0.5
            return (_passed, {"score": _score}, _score, None)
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
                _score = _result.get("score", 0.0)
                _passed = _score >= 0.5
                return (_passed, {"score": _score}, _score, None)
            else:
                _result = {
                    "score": 0.0,
                    "compiled": True,
                    "error": "Could not parse score from output",
                    "output": output
                }
                _score = _result.get("score", 0.0)
                _passed = _score >= 0.5
                return (_passed, {"score": _score}, _score, None)
        except subprocess.TimeoutExpired:
            _result = {
                "score": 0.0,
                "compiled": True,
                "error": "Execution timed out"
            }
            _score = _result.get("score", 0.0)
            _passed = _score >= 0.5
            return (_passed, {"score": _score}, _score, None)
        except Exception as e:
            _result = {
                "score": 0.0,
                "compiled": True,
                "error": str(e)
            }
            _score = _result.get("score", 0.0)
            _passed = _score >= 0.5
            return (_passed, {"score": _score}, _score, None)


if __name__ == "__main__":
    # Simple test
    test_response = Response_structure(code="test")
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")
