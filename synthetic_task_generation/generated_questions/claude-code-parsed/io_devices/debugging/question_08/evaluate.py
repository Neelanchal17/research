#!/usr/bin/env python3
import sys
import os

# Add current directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from output_structure import Response_structure

"""
Evaluation script for: Debugging Question 8: Buffer Overflow in I/O Completion
Debugging question with MCQ and code fix.
"""

import subprocess
import tempfile
import re

HEADER_CODE = '''
#include <stdio.h>
#include <stdint.h>
#include <string.h>

#define MAX_COMPLETIONS 32
#define CQ_SIZE         256
#define CQ_HEAD         0x00
#define CQ_TAIL         0x04

struct completion_entry {
    uint32_t id;
    uint32_t status;
};

struct device {
    struct completion_entry *cq;
    volatile uint32_t *regs;
};

static uint32_t fake_regs[4];
static struct completion_entry fake_cq[CQ_SIZE];
static int handled_count = 0;
static uint32_t last_head_written = 0;

uint32_t read_reg(struct device *dev, int offset) {
    return fake_regs[offset / sizeof(uint32_t)];
}

void write_reg(struct device *dev, int offset, uint32_t val) {
    fake_regs[offset / sizeof(uint32_t)] = val;
    if (offset == CQ_HEAD) {
        last_head_written = val;
    }
}

void handle_completion(struct completion_entry *entry) {
    handled_count++;
}

static struct completion_entry completions[MAX_COMPLETIONS];

void reset_test(void) {
    memset(fake_regs, 0, sizeof(fake_regs));
    memset(fake_cq, 0, sizeof(fake_cq));
    handled_count = 0;
    last_head_written = 0;
}

/* Student's fixed implementation */
'''

MCQ_ANSWER = "B"

TEST_HARNESS = '''
int main() {
struct device dev = {fake_cq, fake_regs};
    int passed = 0;

    /* Test 1: Normal case - 10 completions */
    reset_test();
    fake_regs[CQ_HEAD / sizeof(uint32_t)] = 0;
    fake_regs[CQ_TAIL / sizeof(uint32_t)] = 10;
    for (int i = 0; i < 10; i++) {
        fake_cq[i].id = i;
        fake_cq[i].status = 0;
    }
    process_completions(&dev);
    if (handled_count == 10 && last_head_written == 10) {
        printf("Test 1 (10 completions): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (10 completions): FAIL (handled=%d, head=%u)\\n",
               handled_count, last_head_written);
    }

    /* Test 2: Exactly MAX_COMPLETIONS */
    reset_test();
    fake_regs[CQ_HEAD / sizeof(uint32_t)] = 0;
    fake_regs[CQ_TAIL / sizeof(uint32_t)] = MAX_COMPLETIONS;
    process_completions(&dev);
    if (handled_count == MAX_COMPLETIONS) {
        printf("Test 2 (MAX_COMPLETIONS): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (MAX_COMPLETIONS): FAIL (handled=%d)\\n", handled_count);
    }

    /* Test 3: More than MAX_COMPLETIONS - should be limited */
    reset_test();
    fake_regs[CQ_HEAD / sizeof(uint32_t)] = 0;
    fake_regs[CQ_TAIL / sizeof(uint32_t)] = 100;  /* More than MAX_COMPLETIONS */
    process_completions(&dev);
    if (handled_count <= MAX_COMPLETIONS) {
        printf("Test 3 (overflow prevention): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (overflow prevention): FAIL (handled=%d, max=%d)\\n",
               handled_count, MAX_COMPLETIONS);
    }

    /* Test 4: Empty queue */
    reset_test();
    fake_regs[CQ_HEAD / sizeof(uint32_t)] = 50;
    fake_regs[CQ_TAIL / sizeof(uint32_t)] = 50;
    process_completions(&dev);
    if (handled_count == 0) {
        printf("Test 4 (empty queue): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (empty queue): FAIL (handled=%d)\\n", handled_count);
    }

    /* Test 5: Wrap-around case */
    reset_test();
    fake_regs[CQ_HEAD / sizeof(uint32_t)] = 250;
    fake_regs[CQ_TAIL / sizeof(uint32_t)] = 10;  /* Wrapped around */
    process_completions(&dev);
    /* Expected: min(16, MAX_COMPLETIONS) = 16 entries (250->255, 0->9) */
    if (handled_count > 0 && handled_count <= MAX_COMPLETIONS) {
        printf("Test 5 (wrap-around): PASS\\n");
        passed++;
    } else {
        printf("Test 5 (wrap-around): FAIL (handled=%d)\\n", handled_count);
    }

    printf("Score: %d/5\\n", passed);
    return passed == 5 ? 0 : 1;
}
'''

CORRECT_LINES = ['29', '31']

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
        answer="29",
        code='''
void process_completions(struct device *dev) {
int head = read_reg(dev, CQ_HEAD);
int tail = read_reg(dev, CQ_TAIL);
28      int count = 0;
while (head != tail && count < MAX_COMPLETIONS) {
completions[count] = dev->cq[head];
count++;
head = (head + 1) % CQ_SIZE;
}
35      for (int i = 0; i < count; i++) {
handle_completion(&completions[i]);
}
39      write_reg(dev, CQ_HEAD, head);
}
'''
    )
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")
