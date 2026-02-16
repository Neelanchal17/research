#!/usr/bin/env python3
import sys
import os

# Add current directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from output_structure import Response_structure

"""
Evaluation script for: Basic Implementation Question 11: Port I/O Abstraction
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

#define PORT_SPACE_SIZE 65536

struct port_io {
    uint8_t port_space[PORT_SPACE_SIZE];
};

/* Student's implementation */
'''

TEST_HARNESS = '''
int main() {
struct port_io pio;
    int passed = 0;

    pio_init(&pio);

    /* Test 1: 8-bit I/O */
    pio_outb(&pio, 0x3F8, 0x41);
    if (pio_inb(&pio, 0x3F8) == 0x41) {
        printf("Test 1 (8-bit I/O): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (8-bit I/O): FAIL\\n");
    }

    /* Test 2: 16-bit I/O */
    pio_outw(&pio, 0x3F8, 0x1234);
    if (pio_inw(&pio, 0x3F8) == 0x1234) {
        printf("Test 2 (16-bit I/O): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (16-bit I/O): FAIL\\n");
    }

    /* Test 3: 32-bit I/O */
    pio_outl(&pio, 0x3F8, 0xDEADBEEF);
    if (pio_inl(&pio, 0x3F8) == 0xDEADBEEF) {
        printf("Test 3 (32-bit I/O): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (32-bit I/O): FAIL\\n");
    }

    /* Test 4: Value masking (8-bit should only store 8 bits) */
    pio_outb(&pio, 0x100, 0xFF);
    if (pio_inb(&pio, 0x100) == 0xFF) {
        printf("Test 4 (8-bit max value): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (8-bit max value): FAIL\\n");
    }

    /* Test 5: Different ports are independent */
    pio_outb(&pio, 0x100, 0xAA);
    pio_outb(&pio, 0x101, 0xBB);
    if (pio_inb(&pio, 0x100) == 0xAA && pio_inb(&pio, 0x101) == 0xBB) {
        printf("Test 5 (port independence): PASS\\n");
        passed++;
    } else {
        printf("Test 5 (port independence): FAIL\\n");
    }

    printf("Score: %d/5\\n", passed);
    return passed == 5 ? 0 : 1;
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
