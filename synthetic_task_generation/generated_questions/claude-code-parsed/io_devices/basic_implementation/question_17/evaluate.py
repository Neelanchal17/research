#!/usr/bin/env python3
import sys
import os

# Add current directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from output_structure import Response_structure

"""
Evaluation script for: Basic Implementation Question 17: Memory-Mapped Device Register Interface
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

#define REG_OFFSET_STATUS  0
#define REG_OFFSET_COMMAND 1
#define REG_OFFSET_DATA    4
#define MAX_ACCESSES 256

struct reg_access {
    char type[8];
    int offset;
    uint32_t value;
};

struct mmio_device {
    uint32_t base_addr;
    uint8_t status_reg;
    uint8_t command_reg;
    uint32_t data_reg;
    struct reg_access accesses[MAX_ACCESSES];
    int access_count;
};

/* Forward declarations */
void mmio_init(struct mmio_device *dev, uint32_t base_addr);
uint8_t mmio_read_status(struct mmio_device *dev);
void mmio_write_command(struct mmio_device *dev, uint8_t cmd);
void mmio_write_data(struct mmio_device *dev, uint32_t data);
uint32_t mmio_read_data(struct mmio_device *dev);
int mmio_get_access_count(struct mmio_device *dev);
bool mmio_get_access(struct mmio_device *dev, int index, struct reg_access *out);

/* Student's implementation */
'''

TEST_HARNESS = '''
int main() {
    int passed = 0;
    struct mmio_device dev;
    struct reg_access acc;

    /* Test 1: Initialize and write command */
    mmio_init(&dev, 0x1000);
    mmio_write_command(&dev, 0x42);
    if (dev.command_reg == 0x42) {
        printf("Test 1 (write command): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (write command): FAIL (cmd=0x%02x)\\n", dev.command_reg);
    }

    /* Test 2: Write and read data */
    mmio_init(&dev, 0x1000);
    mmio_write_data(&dev, 0xDEADBEEF);
    uint32_t data = mmio_read_data(&dev);
    if (data == 0xDEADBEEF) {
        printf("Test 2 (write/read data): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (write/read data): FAIL (data=0x%08x)\\n", data);
    }

    /* Test 3: Read status (default 0) */
    mmio_init(&dev, 0x1000);
    uint8_t status = mmio_read_status(&dev);
    if (status == 0x00) {
        printf("Test 3 (read status): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (read status): FAIL (status=0x%02x)\\n", status);
    }

    /* Test 4: Access count tracking */
    mmio_init(&dev, 0x1000);
    mmio_write_command(&dev, 0x01);
    mmio_write_data(&dev, 0x12345678);
    mmio_read_status(&dev);
    mmio_read_data(&dev);
    if (mmio_get_access_count(&dev) == 4) {
        printf("Test 4 (access count): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (access count): FAIL (count=%d)\\n", mmio_get_access_count(&dev));
    }

    /* Test 5: Access log - verify first write */
    mmio_init(&dev, 0x1000);
    mmio_write_command(&dev, 0x55);
    bool got = mmio_get_access(&dev, 0, &acc);
    if (got && strcmp(acc.type, "write") == 0 && acc.offset == REG_OFFSET_COMMAND && acc.value == 0x55) {
        printf("Test 5 (access log write): PASS\\n");
        passed++;
    } else {
        printf("Test 5 (access log write): FAIL (type=%s, offset=%d, value=0x%x)\\n",
               acc.type, acc.offset, acc.value);
    }

    /* Test 6: Access log - verify read */
    mmio_init(&dev, 0x1000);
    mmio_write_data(&dev, 0xAABBCCDD);
    mmio_read_data(&dev);
    got = mmio_get_access(&dev, 1, &acc);
    if (got && strcmp(acc.type, "read") == 0 && acc.offset == REG_OFFSET_DATA && acc.value == 0xAABBCCDD) {
        printf("Test 6 (access log read): PASS\\n");
        passed++;
    } else {
        printf("Test 6 (access log read): FAIL (type=%s, offset=%d, value=0x%x)\\n",
               acc.type, acc.offset, acc.value);
    }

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
