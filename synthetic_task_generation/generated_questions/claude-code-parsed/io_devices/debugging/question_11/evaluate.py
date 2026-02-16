#!/usr/bin/env python3
import sys
import os

# Add current directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from output_structure import Response_structure

"""
Evaluation script for: Debugging Question 11: Interrupt Livelock
Debugging question with MCQ and code fix.
"""

import subprocess
import tempfile
import re

HEADER_CODE = '''
#include <stdio.h>
#include <stdint.h>
#include <string.h>

#define INT_STATUS  0x00
#define RX_READY    0x01

struct device {
    volatile uint32_t *regs;
};

static uint32_t fake_regs[4];
static int packets_processed = 0;
static int handler_iterations = 0;
static int max_iterations = 1000;  /* Prevent real infinite loop in test */
static int packets_pending = 0;

uint32_t read_reg(struct device *dev, int offset) {
    handler_iterations++;
    if (handler_iterations > max_iterations) {
        return 0;  /* Force exit to prevent hang */
    }
    if (packets_pending > 0) {
        return RX_READY;
    }
    return 0;
}

void write_reg(struct device *dev, int offset, uint32_t val) {
    /* Acknowledge */
}

void process_rx_packet(struct device *dev) {
    packets_processed++;
    if (packets_pending > 0) {
        packets_pending--;
    }
}

void reset_test(void) {
    memset(fake_regs, 0, sizeof(fake_regs));
    packets_processed = 0;
    handler_iterations = 0;
    packets_pending = 0;
}

/* Student's fixed implementation */
'''

MCQ_ANSWER = "B"

TEST_HARNESS = '''
int main() {
struct device dev = {fake_regs};
    int passed = 0;

    /* Test 1: Normal case - few packets */
    reset_test();
    packets_pending = 5;
    network_interrupt_handler(&dev);
    if (packets_processed >= 5) {
        printf("Test 1 (few packets): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (few packets): FAIL (processed=%d)\\n", packets_processed);
    }

    /* Test 2: Handler must exit in bounded time (no livelock) */
    reset_test();
    packets_pending = 500;  /* Many packets */
    network_interrupt_handler(&dev);
    /* Handler should process limited packets and exit, not all 500 */
    if (handler_iterations < 200) {  /* Should exit well before hitting limit */
        printf("Test 2 (bounded iterations): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (bounded iterations): FAIL (iterations=%d)\\n",
               handler_iterations);
    }

    /* Test 3: Some packets still processed even with many pending */
    reset_test();
    packets_pending = 500;
    network_interrupt_handler(&dev);
    if (packets_processed > 0 && packets_processed <= 128) {
        printf("Test 3 (limited processing): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (limited processing): FAIL (processed=%d)\\n",
               packets_processed);
    }

    /* Test 4: Empty queue - no packets */
    reset_test();
    packets_pending = 0;
    network_interrupt_handler(&dev);
    if (packets_processed == 0) {
        printf("Test 4 (empty queue): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (empty queue): FAIL (processed=%d)\\n", packets_processed);
    }

    /* Test 5: Exactly at budget boundary */
    reset_test();
    packets_pending = 64;
    network_interrupt_handler(&dev);
    if (packets_processed > 0 && packets_processed <= 64) {
        printf("Test 5 (boundary): PASS\\n");
        passed++;
    } else {
        printf("Test 5 (boundary): FAIL (processed=%d)\\n", packets_processed);
    }

    printf("Score: %d/5\\n", passed);
    return passed == 5 ? 0 : 1;
}
'''

CORRECT_LINES = ['15', '28', '29', '30']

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
        answer="15",
        code='''
void network_interrupt_handler(struct device *dev) {
int budget = 64;  /* Process up to 64 packets per interrupt */
int processed = 0;
18      uint32_t status = read_reg(dev, INT_STATUS);
20      /* Acknowledge interrupts immediately */
write_reg(dev, INT_STATUS, status);
23      while (status & RX_READY && processed < budget) {
process_rx_packet(dev);
processed++;
status = read_reg(dev, INT_STATUS);
}
29      /* If more work remains, rely on next interrupt */
}
'''
    )
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")
