#!/usr/bin/env python3
import sys
import os

# Add current directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from output_structure import Response_structure

"""
Evaluation script for: Debugging Question 10: Incorrect I/O Port Address Calculation
Debugging question with MCQ and code fix.
"""

import subprocess
import tempfile
import re

HEADER_CODE = '''
#include <stdio.h>
#include <stdint.h>
#include <string.h>

#define BASE_PORT   0x3F8
#define DATA_REG    0
#define STATUS_REG  1
#define CONTROL_REG 2

static uint16_t last_port_written = 0;
static uint8_t last_value_written = 0;
static uint16_t last_port_read = 0;
static uint8_t port_values[0x1000];

uint8_t inb(uint16_t port) {
    last_port_read = port;
    return port_values[port];
}

void outb(uint16_t port, uint8_t val) {
    last_port_written = port;
    last_value_written = val;
    port_values[port] = val;
}

void reset_test(void) {
    memset(port_values, 0, sizeof(port_values));
    last_port_written = 0;
    last_value_written = 0;
    last_port_read = 0;
}

/* Student's fixed implementation */
'''

MCQ_ANSWER = "B"

TEST_HARNESS = '''
int main() {
    int passed = 0;

/* Test 1: write_control uses correct port */
    reset_test();
    write_control(0xAB);
    if (last_port_written == (BASE_PORT + CONTROL_REG)) {
        printf("Test 1 (correct port): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (correct port): FAIL (wrote to 0x%X, expected 0x%X)\\n",
               last_port_written, BASE_PORT + CONTROL_REG);
    }

    /* Test 2: Correct value written */
    reset_test();
    write_control(0x55);
    if (last_value_written == 0x55) {
        printf("Test 2 (correct value): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (correct value): FAIL (wrote 0x%X)\\n", last_value_written);
    }

    /* Test 3: read_data still works */
    reset_test();
    port_values[BASE_PORT] = 0x42;
    uint8_t data = read_data();
    if (data == 0x42 && last_port_read == BASE_PORT) {
        printf("Test 3 (read_data): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (read_data): FAIL\\n");
    }

    /* Test 4: read_status still works */
    reset_test();
    port_values[BASE_PORT + 1] = 0x33;
    uint8_t status = read_status();
    if (status == 0x33 && last_port_read == (BASE_PORT + STATUS_REG)) {
        printf("Test 4 (read_status): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (read_status): FAIL\\n");
    }

    /* Test 5: Multiple control writes */
    reset_test();
    write_control(0x01);
    write_control(0x02);
    write_control(0x04);
    if (last_port_written == (BASE_PORT + CONTROL_REG) && last_value_written == 0x04) {
        printf("Test 5 (multiple writes): PASS\\n");
        passed++;
    } else {
        printf("Test 5 (multiple writes): FAIL\\n");
    }

    printf("Score: %d/5\\n", passed);
    return passed == 5 ? 0 : 1;
}
'''

CORRECT_LINES = ['21']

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


def check_mcq_answer(response: str) -> float:
    """Check if MCQ answer is correct."""
    response_upper = response.strip().upper()
    if response_upper.startswith('B') or response_upper == 'B':
        return 0.3
    return 0.0



def evaluate_llm_response(response: Response_structure) -> tuple:
    """Evaluate debugging answer: line identification + code fix."""
    # Extract the response field
    response_text = response.answer

    results = {"line_correct": False, "code_score": 0.0}

    # Check line identification (50% weight)
    results["line_correct"] = check_mcq_answer(response_text)

    # Check code fix (50% weight)
    student_code = extract_c_code(response.code)
    if not student_code.strip():
        line_score = 0.5 if results["line_correct"] else 0.0
        _score = line_score
        _passed = _score >= 0.5
        _result = {"score": line_score, "line_correct": results["line_correct"], "compiled": False, "error": "No code found"}
        return (_passed, _result, _score, None)

    full_code = HEADER_CODE + '\n' + student_code + '\n' + TEST_HARNESS

    with tempfile.TemporaryDirectory() as tmpdir:
        src_file = os.path.join(tmpdir, 'solution.c')
        exe_file = os.path.join(tmpdir, 'solution')

        with open(src_file, 'w') as f:
            f.write(full_code)

        compile_result = subprocess.run(
            ['gcc', '-o', exe_file, src_file, '-lm'],
            capture_output=True, text=True, timeout=30
        )

        if compile_result.returncode != 0:
            line_score = 0.5 if results["line_correct"] else 0.0
            _score = line_score
            _passed = _score >= 0.5
            _result = {"score": line_score, "line_correct": results["line_correct"], "compiled": False, "error": compile_result.stderr}
            return (_passed, _result, _score, None)

        try:
            run_result = subprocess.run([exe_file], capture_output=True, text=True, timeout=30)
            output = run_result.stdout
            score_match = re.search(r'Score:\s*(\d+)/(\d+)', output)
            if score_match:
                passed = int(score_match.group(1))
                total = int(score_match.group(2))
                code_score = passed / total
                line_score = 0.5 if results["line_correct"] else 0.0
                final_score = line_score + (0.5 * code_score)
                _score = final_score
                _passed = _score >= 0.5
                _result = {"score": final_score, "line_correct": results["line_correct"], "code_passed": passed, "code_total": total, "compiled": True, "output": output}
                return (_passed, _result, _score, None)
            line_score = 0.5 if results["line_correct"] else 0.0
            _score = line_score
            _passed = _score >= 0.5
            _result = {"score": line_score, "line_correct": results["line_correct"], "compiled": True, "error": "Could not parse score", "output": output}
            return (_passed, _result, _score, None)
        except subprocess.TimeoutExpired:
            line_score = 0.5 if results["line_correct"] else 0.0
            _score = line_score
            _passed = _score >= 0.5
            _result = {"score": line_score, "line_correct": results["line_correct"], "compiled": True, "error": "Execution timed out"}
            return (_passed, _result, _score, None)
        except Exception as e:
            line_score = 0.5 if results["line_correct"] else 0.0
            _score = line_score
            _passed = _score >= 0.5
            _result = {"score": line_score, "line_correct": results["line_correct"], "compiled": True, "error": str(e)}
            return (_passed, _result, _score, None)


if __name__ == "__main__":
    test_response = Response_structure(
        answer="21",
        code='''
void write_control(uint8_t val) {
outb(BASE_PORT + CONTROL_REG, val);    /* 0x3FA - correct */
}
'''
    )
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")
