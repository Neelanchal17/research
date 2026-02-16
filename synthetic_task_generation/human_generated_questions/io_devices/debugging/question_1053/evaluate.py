#!/usr/bin/env python3
"""
Evaluation script for: Interrupt Coalescing Bug
"""

import subprocess
import tempfile
import re
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from output_structure import Response_structure


HEADER_CODE = '''
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>

typedef enum { IRQ_NONE = 0, IRQ_HANDLED = 1 } irqreturn_t;

struct nvme_queue {
    volatile uint32_t *doorbell;
    uint16_t head;
    uint16_t tail;
    uint32_t irq_count;
    uint32_t poll_count;
};

#define IRQ_BUDGET 64

/* Mock state */
static int completions_pending = 0;
static int completions_processed = 0;

int has_completion(struct nvme_queue *q) {
    (void)q;
    return completions_pending > 0;
}

void process_completion(struct nvme_queue *q) {
    (void)q;
    if (completions_pending > 0) {
        completions_pending--;
        completions_processed++;
    }
}
'''

TEST_HARNESS = '''
int main() {
    int passed = 0, total = 3;
    struct nvme_queue q = {0};

    printf("Test 1: Processing limit enforced... ");
    {
        completions_pending = 100;
        completions_processed = 0;
        irqreturn_t ret = nvme_irq_handler(0, &q);
        if (completions_processed <= IRQ_BUDGET && ret == IRQ_HANDLED) {
            printf("PASS\\n"); passed++;
        } else {
            printf("FAIL (processed %d, expected <= %d)\\n", completions_processed, IRQ_BUDGET);
        }
    }

    printf("Test 2: Returns IRQ_NONE when nothing to process... ");
    {
        completions_pending = 0;
        completions_processed = 0;
        irqreturn_t ret = nvme_irq_handler(0, &q);
        if (ret == IRQ_NONE) {
            printf("PASS\\n"); passed++;
        } else {
            printf("FAIL (returned %d, expected IRQ_NONE)\\n", ret);
        }
    }

    printf("Test 3: Processes available completions up to budget... ");
    {
        completions_pending = 32;
        completions_processed = 0;
        irqreturn_t ret = nvme_irq_handler(0, &q);
        if (completions_processed == 32 && ret == IRQ_HANDLED) {
            printf("PASS\\n"); passed++;
        } else {
            printf("FAIL (processed %d, expected 32)\\n", completions_processed);
        }
    }

    printf("\\nScore: %d/%d\\n", passed, total);
    return 0;
}
'''

MCQ_ANSWER = "D"

def extract_c_code(response: str) -> str:
    pattern = r'```c\s*(.*?)```'
    matches = re.findall(pattern, response, re.DOTALL)
    if matches:
        return '\n'.join(matches)
    pattern = r'```\s*(.*?)```'
    matches = re.findall(pattern, response, re.DOTALL)
    if matches:
        return '\n'.join(matches)
    return response

def check_mcq_answer(response: str) -> bool:
    response_upper = response.upper()
    if re.search(r'\b' + MCQ_ANSWER + r'\b', response_upper):
        return True
    return False

def evaluate_llm_response(response: Response_structure):
    response_str = f"{response.answer}\n{response.code}"
    results = {"mcq_correct": False, "code_score": 0.0}

    results["mcq_correct"] = check_mcq_answer(response_str)

    student_code = extract_c_code(response_str)
    if not student_code.strip():
        _score = 0.5 if results["mcq_correct"] else 0.0
        _passed = _score >= 0.5
        return (_passed, {"score": _score, "mcq_correct": results["mcq_correct"], "compiled": False, "error": "No code found"}, _score, None)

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
            _score = 0.5 if results["mcq_correct"] else 0.0
            _passed = _score >= 0.5
            return (_passed, {"score": _score, "mcq_correct": results["mcq_correct"], "compiled": False, "error": compile_result.stderr}, _score, None)

        try:
            run_result = subprocess.run([exe_file], capture_output=True, text=True, timeout=30)
            output = run_result.stdout
            score_match = re.search(r'Score:\s*(\d+)/(\d+)', output)
            if score_match:
                code_passed = int(score_match.group(1))
                code_total = int(score_match.group(2))
                code_score = code_passed / code_total
                final_score = (0.5 if results["mcq_correct"] else 0.0) + (0.5 * code_score)
                _passed = final_score >= 0.5
                return (_passed, {"score": final_score, "mcq_correct": results["mcq_correct"], "code_passed": code_passed, "code_total": code_total, "compiled": True, "output": output}, final_score, None)
            _score = 0.5 if results["mcq_correct"] else 0.0
            _passed = _score >= 0.5
            return (_passed, {"score": _score, "mcq_correct": results["mcq_correct"], "compiled": True, "error": "Could not parse score", "output": output}, _score, None)
        except subprocess.TimeoutExpired:
            _score = 0.5 if results["mcq_correct"] else 0.0
            _passed = _score >= 0.5
            return (_passed, {"score": _score, "mcq_correct": results["mcq_correct"], "compiled": True, "error": "Execution timed out"}, _score, None)
        except Exception as e:
            _score = 0.5 if results["mcq_correct"] else 0.0
            _passed = _score >= 0.5
            return (_passed, {"score": _score, "mcq_correct": results["mcq_correct"], "compiled": True, "error": str(e)}, _score, None)