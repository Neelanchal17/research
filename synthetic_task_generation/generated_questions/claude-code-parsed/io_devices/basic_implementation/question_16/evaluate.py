#!/usr/bin/env python3
import sys
import os

# Add current directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from output_structure import Response_structure

"""
Evaluation script for: Basic Implementation Question 16: Interrupt Vector Table Manager
Compiles and runs the student's C code with the test harness.
"""

import subprocess
import tempfile
import re

HEADER_CODE = '''
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <stdbool.h>
#include <string.h>

#define MAX_VECTORS 256

typedef int (*irq_handler_t)(int vector);

struct irq_controller {
    irq_handler_t handlers[MAX_VECTORS];
    int num_vectors;
    int registered_count;
};

/* Forward declarations */
void irq_init(struct irq_controller *ic, int num_vectors);
bool irq_register_handler(struct irq_controller *ic, int vector, irq_handler_t handler);
bool irq_unregister_handler(struct irq_controller *ic, int vector);
int irq_trigger(struct irq_controller *ic, int vector);
int irq_get_registered_count(struct irq_controller *ic);
bool irq_has_handler(struct irq_controller *ic, int vector);

/* Test handlers */
static int handler_a_count = 0;
static int handler_b_count = 0;

int handler_a(int vector) {
    handler_a_count++;
    return 100 + vector;
}

int handler_b(int vector) {
    handler_b_count++;
    return 200 + vector;
}

/* Student's implementation */
'''

TEST_HARNESS = '''
int main() {
    int passed = 0;
    struct irq_controller ic;

    /* Test 1: Register handler */
    irq_init(&ic, 16);
    bool result = irq_register_handler(&ic, 0, handler_a);
    if (result && irq_has_handler(&ic, 0)) {
        printf("Test 1 (register handler): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (register handler): FAIL\\n");
    }

    /* Test 2: Trigger interrupt */
    irq_init(&ic, 16);
    handler_a_count = 0;
    irq_register_handler(&ic, 5, handler_a);
    int ret = irq_trigger(&ic, 5);
    if (ret == 105 && handler_a_count == 1) {
        printf("Test 2 (trigger interrupt): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (trigger interrupt): FAIL (ret=%d, count=%d)\\n", ret, handler_a_count);
    }

    /* Test 3: Trigger without handler returns -1 */
    irq_init(&ic, 16);
    ret = irq_trigger(&ic, 3);
    if (ret == -1) {
        printf("Test 3 (no handler): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (no handler): FAIL (ret=%d)\\n", ret);
    }

    /* Test 4: Invalid vector */
    irq_init(&ic, 16);
    result = irq_register_handler(&ic, 20, handler_a);
    if (!result) {
        printf("Test 4 (invalid vector): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (invalid vector): FAIL\\n");
    }

    /* Test 5: Unregister handler */
    irq_init(&ic, 16);
    irq_register_handler(&ic, 2, handler_a);
    result = irq_unregister_handler(&ic, 2);
    if (result && !irq_has_handler(&ic, 2)) {
        printf("Test 5 (unregister): PASS\\n");
        passed++;
    } else {
        printf("Test 5 (unregister): FAIL\\n");
    }

    /* Test 6: Get registered count */
    irq_init(&ic, 16);
    irq_register_handler(&ic, 0, handler_a);
    irq_register_handler(&ic, 5, handler_b);
    irq_register_handler(&ic, 10, handler_a);
    int count = irq_get_registered_count(&ic);
    if (count == 3) {
        printf("Test 6 (registered count): PASS\\n");
        passed++;
    } else {
        printf("Test 6 (registered count): FAIL (count=%d)\\n", count);
    }

    printf("Score: %d/6\\n", passed);
    return passed == 6 ? 0 : 1;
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
