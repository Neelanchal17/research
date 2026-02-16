#!/usr/bin/env python3
import sys
import os

# Add current directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from output_structure import Response_structure

"""
Evaluation script for: Basic Implementation Question 22: Block Device Simulator
Compiles and runs the student's C code with the test harness.
"""

import subprocess
import tempfile
import re

HEADER_CODE = '''
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <stdbool.h>
#include <string.h>

#define MAX_BLOCKS 1024
#define MAX_BLOCK_SIZE 4096

struct block_device_stats {
    int reads;
    int writes;
    int errors;
};

struct block_device {
    int num_blocks;
    int block_size;
    uint8_t *blocks;
    struct block_device_stats stats;
};

/* Forward declarations */
void blkdev_init(struct block_device *dev, int num_blocks, int block_size);
void blkdev_destroy(struct block_device *dev);
bool blkdev_read_block(struct block_device *dev, int block_num, uint8_t *out);
bool blkdev_write_block(struct block_device *dev, int block_num, const uint8_t *data);
void blkdev_get_stats(struct block_device *dev, struct block_device_stats *out);
void blkdev_format(struct block_device *dev);
int blkdev_get_capacity(struct block_device *dev);
int blkdev_get_block_size(struct block_device *dev);

/* Student's implementation */
'''

TEST_HARNESS = '''
int main() {
    int passed = 0;
    struct block_device dev;
    struct block_device_stats stats;
    uint8_t buffer[512];
    uint8_t write_data[512];

    /* Test 1: Capacity and block size */
    blkdev_init(&dev, 10, 512);
    if (blkdev_get_capacity(&dev) == 5120 && blkdev_get_block_size(&dev) == 512) {
        printf("Test 1 (capacity/block size): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (capacity/block size): FAIL (cap=%d, bs=%d)\\n",
               blkdev_get_capacity(&dev), blkdev_get_block_size(&dev));
    }
    blkdev_destroy(&dev);

    /* Test 2: Write and read block */
    blkdev_init(&dev, 10, 512);
    memset(write_data, 0xAA, 512);
    bool ok = blkdev_write_block(&dev, 5, write_data);
    ok = ok && blkdev_read_block(&dev, 5, buffer);
    if (ok && memcmp(buffer, write_data, 512) == 0) {
        printf("Test 2 (write/read): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (write/read): FAIL\\n");
    }
    blkdev_destroy(&dev);

    /* Test 3: Invalid block number */
    blkdev_init(&dev, 10, 512);
    ok = blkdev_write_block(&dev, 15, write_data);
    if (!ok) {
        printf("Test 3 (invalid block): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (invalid block): FAIL\\n");
    }
    blkdev_destroy(&dev);

    /* Test 4: Statistics tracking */
    blkdev_init(&dev, 10, 512);
    blkdev_write_block(&dev, 0, write_data);
    blkdev_write_block(&dev, 1, write_data);
    blkdev_read_block(&dev, 0, buffer);
    blkdev_read_block(&dev, 1, buffer);
    blkdev_read_block(&dev, 2, buffer);
    blkdev_write_block(&dev, 20, write_data);  /* Error */
    blkdev_get_stats(&dev, &stats);
    if (stats.writes == 2 && stats.reads == 3 && stats.errors == 1) {
        printf("Test 4 (statistics): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (statistics): FAIL (reads=%d, writes=%d, errors=%d)\\n",
               stats.reads, stats.writes, stats.errors);
    }
    blkdev_destroy(&dev);

    /* Test 5: Format resets data and stats */
    blkdev_init(&dev, 10, 512);
    memset(write_data, 0xFF, 512);
    blkdev_write_block(&dev, 5, write_data);
    blkdev_format(&dev);
    blkdev_read_block(&dev, 5, buffer);
    blkdev_get_stats(&dev, &stats);
    bool is_zero = true;
    for (int i = 0; i < 512; i++) {
        if (buffer[i] != 0) {
            is_zero = false;
            break;
        }
    }
    if (is_zero && stats.reads == 1 && stats.writes == 0 && stats.errors == 0) {
        printf("Test 5 (format): PASS\\n");
        passed++;
    } else {
        printf("Test 5 (format): FAIL\\n");
    }
    blkdev_destroy(&dev);

    /* Test 6: Read unwritten block returns zeros */
    blkdev_init(&dev, 10, 512);
    blkdev_read_block(&dev, 3, buffer);
    is_zero = true;
    for (int i = 0; i < 512; i++) {
        if (buffer[i] != 0) {
            is_zero = false;
            break;
        }
    }
    if (is_zero) {
        printf("Test 6 (unwritten block): PASS\\n");
        passed++;
    } else {
        printf("Test 6 (unwritten block): FAIL\\n");
    }
    blkdev_destroy(&dev);

    printf("Score: %d/6\\n", passed);
    return passed == 6 ? 0 : 1;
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
