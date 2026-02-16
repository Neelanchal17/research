#!/usr/bin/env python3
"""
Evaluation script for: Read-After-Write Verification
Compiles and runs the student's C code with the test harness.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from output_structure import Response_structure

import subprocess
import tempfile
import re

HEADER_CODE = """
#include <stdio.h>
#include <stdint.h>
#include <stddef.h>
#include <stdbool.h>
#include <string.h>


/* Kernel-style types */
typedef uint8_t u8;
typedef uint16_t u16;
typedef uint32_t u32;
typedef uint64_t u64;
typedef int8_t s8;
typedef int16_t s16;
typedef int32_t s32;
typedef int64_t s64;
#define STATUS_OK          0
#define STATUS_LOST_WRITE  1
#define STATUS_FAILED      2

static uint8_t storage_data[1024][64];
static size_t storage_lens[1024];
static uint32_t lost_write_block = 5;

struct storage {
    bool (*write)(uint32_t block_id, const uint8_t *data, size_t len);
    bool (*read)(uint32_t block_id, uint8_t *buffer, size_t *len);
};

struct raw_verifier {
    struct storage *storage;
    uint32_t writes;
    uint32_t verified;
    uint32_t lost;
};

bool mock_write(uint32_t block_id, const uint8_t *data, size_t len) {
    if (block_id != lost_write_block) {
        memcpy(storage_data[block_id], data, len);
        storage_lens[block_id] = len;
    }
    return true;
}

bool mock_read(uint32_t block_id, uint8_t *buffer, size_t *len) {
    *len = storage_lens[block_id];
    memcpy(buffer, storage_data[block_id], *len);
    return true;
}

struct storage mock_storage = { mock_write, mock_read };

"""

TEST_HARNESS = """
int main() {
    int passed = 0;
    struct raw_verifier v;

    verifier_init(&v, &mock_storage);

    /* Test 1: Normal write succeeds */
    uint8_t data1[] = "test data";
    if (verifier_verified_write(&v, 1, data1, 9) == STATUS_OK) {
        printf("Test 1 (normal write): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (normal write): FAIL\\n");
    }

    /* Test 2: Lost write detected */
    if (verifier_verified_write(&v, 5, data1, 9) == STATUS_LOST_WRITE) {
        printf("Test 2 (lost write): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (lost write): FAIL\\n");
    }

    /* Test 3: Stats reflect lost write */
    uint32_t writes, verified, lost;
    verifier_get_stats(&v, &writes, &verified, &lost);
    if (lost >= 1) {
        printf("Test 3 (stats): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (stats): FAIL\\n");
    }

    printf("Score: %d/3\\n", passed);
    return passed == 3 ? 0 : 1;
}
"""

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
    student_code = extract_c_code(response.code)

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
            _detailed = {
                "score": 0.0,
                "compiled": False,
                "error": compile_result.stderr
            }
            return (_passed, _detailed, _score, None)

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
                _detailed = {
                    "score": passed / total,
                    "passed": passed,
                    "total": total,
                    "compiled": True,
                    "output": output
                }
                return (_passed, _detailed, _score, None)
            else:
                _score = 0.0
                _passed = _score >= 0.5
                _detailed = {
                    "score": 0.0,
                    "compiled": True,
                    "error": "Could not parse score from output",
                    "output": output
                }
                return (_passed, _detailed, _score, None)
        except subprocess.TimeoutExpired:
            _score = 0.0
            _passed = _score >= 0.5
            _detailed = {
                "score": 0.0,
                "compiled": True,
                "error": "Execution timed out"
            }
            return (_passed, _detailed, _score, None)
        except Exception as e:
            _score = 0.0
            _passed = _score >= 0.5
            _detailed = {
                "score": 0.0,
                "compiled": True,
                "error": str(e)
            }
            return (_passed, _detailed, _score, None)




if __name__ == "__main__":
    # Test placeholder
    pass
