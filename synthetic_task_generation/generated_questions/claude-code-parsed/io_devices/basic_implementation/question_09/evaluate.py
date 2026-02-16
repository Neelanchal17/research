#!/usr/bin/env python3
import sys
import os

# Add current directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from output_structure import Response_structure

"""
Evaluation script for: Basic Implementation Question 9: Simple Block Device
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

struct block_device {
    uint8_t *storage;
    uint32_t num_blocks;
    uint32_t block_size;
};

/* Student's implementation */
'''

TEST_HARNESS = '''
int main() {
struct block_device dev;
    int passed = 0;
    uint8_t write_buf[512];
    uint8_t read_buf[512];

    bdev_init(&dev, 1024, 512);

    /* Test 1: Test num_blocks property */
    if (bdev_get_num_blocks(&dev) == 1024) {
        printf("Test 1 (num_blocks): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (num_blocks): FAIL\\n");
    }

    /* Test 2: Test block_size property */
    if (bdev_get_block_size(&dev) == 512) {
        printf("Test 2 (block_size): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (block_size): FAIL\\n");
    }

    /* Test 3: Test capacity */
    if (bdev_get_capacity(&dev) == 1024 * 512) {
        printf("Test 3 (capacity): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (capacity): FAIL\\n");
    }

    /* Test 4: Test read/write */
    memset(write_buf, 'X', 512);
    if (bdev_write_block(&dev, 0, write_buf) == 0) {
        printf("Test 4 (write block): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (write block): FAIL\\n");
    }

    /* Test 5: Read back written data */
    bdev_read_block(&dev, 0, read_buf);
    if (memcmp(read_buf, write_buf, 512) == 0) {
        printf("Test 5 (read block): PASS\\n");
        passed++;
    } else {
        printf("Test 5 (read block): FAIL\\n");
    }

    /* Test 6: Test boundary block */
    memset(write_buf, 'Y', 512);
    if (bdev_write_block(&dev, 1023, write_buf) == 0) {
        printf("Test 6 (boundary write): PASS\\n");
        passed++;
    } else {
        printf("Test 6 (boundary write): FAIL\\n");
    }

    /* Test 7: Test invalid block number */
    if (bdev_read_block(&dev, 1024, read_buf) == -1) {
        printf("Test 7 (invalid block): PASS\\n");
        passed++;
    } else {
        printf("Test 7 (invalid block): FAIL\\n");
    }

    /* Test 8: Test flush */
    if (bdev_flush(&dev) == 0) {
        printf("Test 8 (flush): PASS\\n");
        passed++;
    } else {
        printf("Test 8 (flush): FAIL\\n");
    }

    bdev_destroy(&dev);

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
