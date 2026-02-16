#!/usr/bin/env python3
import sys
import os

# Add current directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from output_structure import Response_structure

"""
Evaluation script for: Debugging Question 7: Lost Interrupt Due to Premature Enable
Debugging question with MCQ and code fix.
"""

import subprocess
import tempfile
import re

HEADER_CODE = '''
#include <stdio.h>
#include <stdint.h>
#include <string.h>

#define CONTROL_REG    0x00
#define INT_ENABLE_REG 0x04
#define RESET          0x01
#define START          0x02
#define INT_ALL        0xFF

struct device {
    volatile uint32_t *base;
    int irq;
};

/* Track operation order */
#define OP_RESET      1
#define OP_WAIT       2
#define OP_ENABLE_INT 3
#define OP_REGISTER   4
#define OP_START      5

static int operations[10];
static int op_count = 0;
static uint32_t fake_regs[4];

void write_reg(struct device *dev, int offset, uint32_t val) {
    fake_regs[offset / sizeof(uint32_t)] = val;
    if (offset == CONTROL_REG && val == RESET) {
        operations[op_count++] = OP_RESET;
    } else if (offset == INT_ENABLE_REG && val == INT_ALL) {
        operations[op_count++] = OP_ENABLE_INT;
    } else if (offset == CONTROL_REG && val == START) {
        operations[op_count++] = OP_START;
    }
}

void wait_ms(int ms) {
    operations[op_count++] = OP_WAIT;
}

void register_irq_handler(int irq, void (*handler)(void*), void *arg) {
    operations[op_count++] = OP_REGISTER;
}

void device_handler(void *arg) {
    /* Handler implementation */
}

void reset_test(void) {
    memset(operations, 0, sizeof(operations));
    memset(fake_regs, 0, sizeof(fake_regs));
    op_count = 0;
}

/* Student's fixed implementation */
'''

MCQ_ANSWER = "B"

TEST_HARNESS = '''
/* Find position of operation */
int find_op(int op) {
    for (int i = 0; i < op_count; i++) {
        if (operations[i] == op) return i;
    }
    return -1;
}

int main() {
    struct device dev = {fake_regs, 5};
    int passed = 0;

    /* Test 1: Handler registered before interrupts enabled */
    reset_test();
    init_device(&dev);
    int reg_pos = find_op(OP_REGISTER);
    int enable_pos = find_op(OP_ENABLE_INT);
    if (reg_pos >= 0 && enable_pos >= 0 && reg_pos < enable_pos) {
        printf("Test 1 (register before enable): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (register before enable): FAIL (reg=%d, enable=%d)\\n",
               reg_pos, enable_pos);
    }

    /* Test 2: Interrupts enabled before start */
    reset_test();
    init_device(&dev);
    enable_pos = find_op(OP_ENABLE_INT);
    int start_pos = find_op(OP_START);
    if (enable_pos >= 0 && start_pos >= 0 && enable_pos < start_pos) {
        printf("Test 2 (enable before start): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (enable before start): FAIL\\n");
    }

    /* Test 3: Reset happens first */
    reset_test();
    init_device(&dev);
    int reset_pos = find_op(OP_RESET);
    reg_pos = find_op(OP_REGISTER);
    if (reset_pos == 0 || (reset_pos >= 0 && reset_pos < reg_pos)) {
        printf("Test 3 (reset first): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (reset first): FAIL\\n");
    }

    /* Test 4: All operations present */
    reset_test();
    init_device(&dev);
    if (find_op(OP_RESET) >= 0 && find_op(OP_REGISTER) >= 0 &&
        find_op(OP_ENABLE_INT) >= 0 && find_op(OP_START) >= 0) {
        printf("Test 4 (all operations): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (all operations): FAIL\\n");
    }

    /* Test 5: Function returns 0 on success */
    reset_test();
    int ret = init_device(&dev);
    if (ret == 0) {
        printf("Test 5 (return value): PASS\\n");
        passed++;
    } else {
        printf("Test 5 (return value): FAIL (ret=%d)\\n", ret);
    }

    printf("Score: %d/5\\n", passed);
    return passed == 5 ? 0 : 1;
}
'''

CORRECT_LINES = ['25', '28']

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
        answer="25",
        code='''
int init_device(struct device *dev) {
/* Reset device */
write_reg(dev, CONTROL_REG, RESET);
wait_ms(100);
24      /* First register handler */
register_irq_handler(dev->irq, device_handler, dev);
27      /* Then enable interrupts */
write_reg(dev, INT_ENABLE_REG, INT_ALL);
30      /* Finally start device */
write_reg(dev, CONTROL_REG, START);
33      return 0;
}
'''
    )
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")
