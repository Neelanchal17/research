#!/usr/bin/env python3
import sys
import os

# Add current directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from output_structure import Response_structure

"""
Evaluation script for: Basic Implementation Question 4: Device Register Interface
Compiles and runs the student's C code with the test harness.
"""

import subprocess
import tempfile
import re

HEADER_CODE = '''
#include <stdio.h>
#include <stdint.h>
#include <stdbool.h>
#include <string.h>

#define REG_STATUS  0x00
#define REG_COMMAND 0x04
#define REG_DATA    0x08
#define REG_CONFIG  0x0C

struct device_regs {
    uintptr_t base_address;
    uint32_t status;
    uint32_t command;
    uint32_t data;
    uint32_t config;
};

/* Student's implementation */
'''

TEST_HARNESS = '''
int main() {
struct device_regs regs;
    int passed = 0;

    regs_init(&regs, 0x1000);

    /* Test 1: STATUS register address */
    if (regs_get_address(&regs, "STATUS") == 0x1000) {
        printf("Test 1 (STATUS address): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (STATUS address): FAIL\\n");
    }

    /* Test 2: COMMAND register address */
    if (regs_get_address(&regs, "COMMAND") == 0x1004) {
        printf("Test 2 (COMMAND address): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (COMMAND address): FAIL\\n");
    }

    /* Test 3: DATA register address */
    if (regs_get_address(&regs, "DATA") == 0x1008) {
        printf("Test 3 (DATA address): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (DATA address): FAIL\\n");
    }

    /* Test 4: CONFIG register address */
    if (regs_get_address(&regs, "CONFIG") == 0x100C) {
        printf("Test 4 (CONFIG address): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (CONFIG address): FAIL\\n");
    }

    /* Test 5: Data write/read */
    regs_write_data(&regs, 0x12345678);
    if (regs_read_data(&regs) == 0x12345678) {
        printf("Test 5 (data write/read): PASS\\n");
        passed++;
    } else {
        printf("Test 5 (data write/read): FAIL\\n");
    }

    /* Test 6: Different value */
    regs_write_data(&regs, 0xDEADBEEF);
    if (regs_read_data(&regs) == 0xDEADBEEF) {
        printf("Test 6 (different value): PASS\\n");
        passed++;
    } else {
        printf("Test 6 (different value): FAIL\\n");
    }

    /* Test 7: Config read/write */
    regs_write_config(&regs, 0xCAFEBABE);
    if (regs_read_config(&regs) == 0xCAFEBABE) {
        printf("Test 7 (config read/write): PASS\\n");
        passed++;
    } else {
        printf("Test 7 (config read/write): FAIL\\n");
    }

    /* Test 8: Invalid register name */
    if (regs_get_address(&regs, "INVALID") == 0) {
        printf("Test 8 (invalid name): PASS\\n");
        passed++;
    } else {
        printf("Test 8 (invalid name): FAIL\\n");
    }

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
