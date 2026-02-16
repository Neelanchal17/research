#!/usr/bin/env python3
import sys
import os

# Add current directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from output_structure import Response_structure

"""
Evaluation script for: Debugging Question 2: Interrupt Handler Race Condition
Debugging question with MCQ and code fix.
"""

import subprocess
import tempfile
import re

HEADER_CODE = '''
#include <stdio.h>
#include <stdint.h>
#include <stdbool.h>
#include <pthread.h>
#include <unistd.h>

volatile int request_pending = 0;
volatile int request_complete = 0;
static int interrupts_enabled = 1;
static int interrupt_fired = 0;
static pthread_mutex_t irq_lock = PTHREAD_MUTEX_INITIALIZER;

void disable_interrupts(void) {
    pthread_mutex_lock(&irq_lock);
    interrupts_enabled = 0;
    pthread_mutex_unlock(&irq_lock);
}

void enable_interrupts(void) {
    pthread_mutex_lock(&irq_lock);
    interrupts_enabled = 1;
    /* Deliver pending interrupt */
    if (interrupt_fired && !request_complete) {
        request_complete = 1;
    }
    pthread_mutex_unlock(&irq_lock);
}

void write_command(void *dev, void *req) {
    /* Simulate very fast device - interrupt fires immediately */
    pthread_mutex_lock(&irq_lock);
    interrupt_fired = 1;
    if (interrupts_enabled) {
        request_complete = 1;
    }
    pthread_mutex_unlock(&irq_lock);
}

/* Student's fixed implementation */
'''

MCQ_ANSWER = "B"

TEST_HARNESS = '''
int main() {
    int passed = 0;

/* Test 1: Normal operation */
    request_complete = 0;
    interrupt_fired = 0;
    interrupts_enabled = 1;
    int ret = submit_request(NULL, NULL);
    if (ret == 0 && request_complete == 1) {
        printf("Test 1 (normal operation): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (normal operation): FAIL\\n");
    }

    /* Test 2: Race condition scenario - fast device */
    request_complete = 0;
    interrupt_fired = 0;
    interrupts_enabled = 1;
    ret = submit_request(NULL, NULL);
    if (ret == 0) {
        printf("Test 2 (fast device): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (fast device): FAIL (hung or wrong return)\\n");
    }

    /* Test 3: Multiple requests */
    for (int i = 0; i < 5; i++) {
        request_complete = 0;
        interrupt_fired = 0;
        ret = submit_request(NULL, NULL);
        if (ret != 0) break;
    }
    if (ret == 0) {
        printf("Test 3 (multiple requests): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (multiple requests): FAIL\\n");
    }

    printf("Score: %d/3\\n", passed);
    return passed == 3 ? 0 : 1;
}
'''

CORRECT_LINES = ['17', '18', '19']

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
            ['gcc', '-o', exe_file, src_file, '-pthread', '-lm'],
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
        answer="17",
        code='''
int submit_request(void *dev, void *req) {
disable_interrupts();
request_pending = 1;
request_complete = 0;
write_command(dev, req);
enable_interrupts();
23      while (!request_complete) {
/* Wait for interrupt */
}
request_pending = 0;
return 0;
}
'''
    )
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")
