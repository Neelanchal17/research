#!/usr/bin/env python3
import sys
import os

# Add current directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from output_structure import Response_structure

"""
Evaluation script for: Debugging Question 9: struct device Removal Without Cleanup
Debugging question with MCQ and code fix.
"""

import subprocess
import tempfile
import re

HEADER_CODE = '''
#include <stdio.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>

#define CONTROL_REG    0x00
#define INT_ENABLE_REG 0x04
#define STOP           0x00

struct device {
    volatile uint32_t *regs;
    void **buffers;
    int num_buffers;
    int irq;
};

/* Track operation order */
#define OP_STOP        1
#define OP_DISABLE_INT 2
#define OP_UNREG_IRQ   3
#define OP_DMA_FREE    4
#define OP_UNREG_DEV   5
#define OP_FREE_DEV    6

static int operations[20];
static int op_count = 0;
static uint32_t fake_regs[4];
static int dma_free_count = 0;

void write_reg(struct device *dev, int offset, uint32_t val) {
    if (offset == CONTROL_REG && val == STOP) {
        operations[op_count++] = OP_STOP;
    } else if (offset == INT_ENABLE_REG && val == 0) {
        operations[op_count++] = OP_DISABLE_INT;
    }
}

void unregister_irq_handler(int irq) {
    operations[op_count++] = OP_UNREG_IRQ;
}

void dma_free(void *buffer) {
    operations[op_count++] = OP_DMA_FREE;
    dma_free_count++;
}

void unregister_device(struct device *dev) {
    operations[op_count++] = OP_UNREG_DEV;
}

/* Override free to track it */
void test_free(void *ptr) {
    operations[op_count++] = OP_FREE_DEV;
}

#define free(x) test_free(x)

void reset_test(void) {
    memset(operations, 0, sizeof(operations));
    memset(fake_regs, 0, sizeof(fake_regs));
    op_count = 0;
    dma_free_count = 0;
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

/* Find first position of operation */
int find_first_op(int op) {
    return find_op(op);
}

int main() {
    int passed = 0;

    /* Setup test device */
    void *bufs[3] = {(void*)1, (void*)2, (void*)3};
    struct device test_dev = {fake_regs, bufs, 3, 5};

    /* Test 1: struct device stopped before DMA free */
    reset_test();
    device_remove(&test_dev);
    int stop_pos = find_op(OP_STOP);
    int dma_pos = find_first_op(OP_DMA_FREE);
    if (stop_pos >= 0 && dma_pos >= 0 && stop_pos < dma_pos) {
        printf("Test 1 (stop before dma_free): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (stop before dma_free): FAIL (stop=%d, dma=%d)\\n",
               stop_pos, dma_pos);
    }

    /* Test 2: Interrupts disabled before device freed */
    reset_test();
    device_remove(&test_dev);
    int disable_pos = find_op(OP_DISABLE_INT);
    int free_pos = find_op(OP_FREE_DEV);
    if (disable_pos >= 0 && free_pos >= 0 && disable_pos < free_pos) {
        printf("Test 2 (disable_int before free): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (disable_int before free): FAIL (disable=%d, free=%d)\\n",
               disable_pos, free_pos);
    }

    /* Test 3: IRQ handler unregistered */
    reset_test();
    device_remove(&test_dev);
    int unreg_irq_pos = find_op(OP_UNREG_IRQ);
    if (unreg_irq_pos >= 0 && unreg_irq_pos < find_op(OP_FREE_DEV)) {
        printf("Test 3 (unreg_irq): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (unreg_irq): FAIL (pos=%d)\\n", unreg_irq_pos);
    }

    /* Test 4: All DMA buffers freed */
    reset_test();
    device_remove(&test_dev);
    if (dma_free_count == 3) {
        printf("Test 4 (all dma freed): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (all dma freed): FAIL (count=%d)\\n", dma_free_count);
    }

    /* Test 5: struct device structure freed last */
    reset_test();
    device_remove(&test_dev);
    free_pos = find_op(OP_FREE_DEV);
    if (free_pos == op_count - 1) {
        printf("Test 5 (free last): PASS\\n");
        passed++;
    } else {
        printf("Test 5 (free last): FAIL (free_pos=%d, op_count=%d)\\n",
               free_pos, op_count);
    }

    printf("Score: %d/5\\n", passed);
    return passed == 5 ? 0 : 1;
}
'''

CORRECT_LINES = ['22', '23', '24', '25', '26', '27', '28', '29']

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
        answer="22",
        code='''
int device_remove(struct device *dev) {
/* 1. Stop device from accepting new work */
write_reg(dev, CONTROL_REG, STOP);
24      /* 2. Disable interrupts and unregister handler */
write_reg(dev, INT_ENABLE_REG, 0);
unregister_irq_handler(dev->irq);
28      /* 3. Free DMA buffers (now safe - device stopped) */
for (int i = 0; i < dev->num_buffers; i++) {
dma_free(dev->buffers[i]);
}
33      /* 4. Unregister from system */
unregister_device(dev);
36      /* 5. Free device structure */
free(dev);
39      return 0;
}
'''
    )
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")
