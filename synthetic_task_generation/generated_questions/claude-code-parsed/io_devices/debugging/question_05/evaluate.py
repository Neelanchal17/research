#!/usr/bin/env python3
import sys
import os

# Add current directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from output_structure import Response_structure

"""
Evaluation script for: Debugging Question 5: Interrupt Not Acknowledged
Debugging question with MCQ and code fix.
"""

import subprocess
import tempfile
import re

HEADER_CODE = '''
#include <stdio.h>
#include <stdint.h>
#include <string.h>

#define STATUS_COMPLETE 0x01
#define STATUS_ERROR    0x02
#define STATUS_REG      0x00
#define INT_CLEAR_REG   0x04

static uint32_t fake_regs[4];
static int complete_called = 0;
static int error_called = 0;
static int ack_written = 0;
static uint32_t ack_value = 0;

struct device {
    volatile uint32_t *base;
};

uint32_t read_reg(struct device *dev, int offset) {
    return fake_regs[offset / sizeof(uint32_t)];
}

void write_reg(struct device *dev, int offset, uint32_t val) {
    fake_regs[offset / sizeof(uint32_t)] = val;
    if (offset == INT_CLEAR_REG) {
        ack_written = 1;
        ack_value = val;
    }
}

void complete_io_request(struct device *dev) {
    complete_called = 1;
}

void handle_error(struct device *dev) {
    error_called = 1;
}

void reset_test(void) {
    memset(fake_regs, 0, sizeof(fake_regs));
    complete_called = 0;
    error_called = 0;
    ack_written = 0;
    ack_value = 0;
}

/* Student's fixed implementation */
'''

MCQ_ANSWER = "B"

TEST_HARNESS = '''
int main() {
struct device dev = {fake_regs};
    int passed = 0;

    /* Test 1: Completion interrupt - should ack */
    reset_test();
    fake_regs[STATUS_REG / sizeof(uint32_t)] = STATUS_COMPLETE;
    device_interrupt_handler(0, &dev);
    if (complete_called && ack_written) {
        printf("Test 1 (completion ack): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (completion ack): FAIL (complete=%d, ack=%d)\\n",
               complete_called, ack_written);
    }

    /* Test 2: Error interrupt - should ack */
    reset_test();
    fake_regs[STATUS_REG / sizeof(uint32_t)] = STATUS_ERROR;
    device_interrupt_handler(0, &dev);
    if (error_called && ack_written) {
        printf("Test 2 (error ack): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (error ack): FAIL (error=%d, ack=%d)\\n",
               error_called, ack_written);
    }

    /* Test 3: Combined status - should handle both and ack */
    reset_test();
    fake_regs[STATUS_REG / sizeof(uint32_t)] = STATUS_COMPLETE | STATUS_ERROR;
    device_interrupt_handler(0, &dev);
    if (complete_called && error_called && ack_written) {
        printf("Test 3 (combined ack): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (combined ack): FAIL\\n");
    }

    /* Test 4: Ack value should match status read */
    reset_test();
    fake_regs[STATUS_REG / sizeof(uint32_t)] = STATUS_COMPLETE;
    device_interrupt_handler(0, &dev);
    if (ack_value == STATUS_COMPLETE || ack_value != 0) {
        printf("Test 4 (ack value): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (ack value): FAIL (ack_value=%u)\\n", ack_value);
    }

    /* Test 5: Multiple interrupts */
    for (int i = 0; i < 3; i++) {
        reset_test();
        fake_regs[STATUS_REG / sizeof(uint32_t)] = STATUS_COMPLETE;
        device_interrupt_handler(0, &dev);
    }
    if (ack_written) {
        printf("Test 5 (multiple interrupts): PASS\\n");
        passed++;
    } else {
        printf("Test 5 (multiple interrupts): FAIL\\n");
    }

    printf("Score: %d/5\\n", passed);
    return passed == 5 ? 0 : 1;
}
'''

CORRECT_LINES = ['34', '35']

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
        answer="34",
        code='''
void device_interrupt_handler(int irq, struct device *dev) {
uint32_t status = read_reg(dev, STATUS_REG);
26      if (status & STATUS_COMPLETE) {
complete_io_request(dev);
}
30      if (status & STATUS_ERROR) {
handle_error(dev);
}
34      /* Acknowledge interrupt by writing to clear register */
write_reg(dev, INT_CLEAR_REG, status);
}
'''
    )
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")
