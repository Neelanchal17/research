#!/usr/bin/env python3
import sys
import os

# Add current directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from output_structure import Response_structure

"""
Evaluation script for: Basic Implementation Question 20: Interrupt Coalescing Timer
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

struct interrupt_coalescer {
    int max_events;
    uint64_t max_delay_ms;
    int pending_count;
    uint64_t first_event_time;
    bool has_pending;
    int interrupt_count;
};

/* Forward declarations */
void coalesce_init(struct interrupt_coalescer *ic, int max_events, uint64_t max_delay_ms);
bool coalesce_record_event(struct interrupt_coalescer *ic, uint64_t timestamp_ms);
bool coalesce_check_timer(struct interrupt_coalescer *ic, uint64_t current_time_ms);
int coalesce_get_pending_count(struct interrupt_coalescer *ic);
void coalesce_reset(struct interrupt_coalescer *ic);
int coalesce_get_interrupt_count(struct interrupt_coalescer *ic);

/* Student's implementation */
'''

TEST_HARNESS = '''
int main() {
    int passed = 0;
    struct interrupt_coalescer ic;

    /* Test 1: Initialize and add events below threshold */
    coalesce_init(&ic, 5, 100);
    bool fire = coalesce_record_event(&ic, 10);
    fire = coalesce_record_event(&ic, 20);
    if (!fire && coalesce_get_pending_count(&ic) == 2) {
        printf("Test 1 (events below threshold): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (events below threshold): FAIL (fire=%d, pending=%d)\\n", fire, coalesce_get_pending_count(&ic));
    }

    /* Test 2: Fire on count threshold */
    coalesce_init(&ic, 3, 100);
    coalesce_record_event(&ic, 10);
    coalesce_record_event(&ic, 20);
    fire = coalesce_record_event(&ic, 30);
    if (fire && coalesce_get_interrupt_count(&ic) == 1) {
        printf("Test 2 (count threshold): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (count threshold): FAIL (fire=%d, int_count=%d)\\n", fire, coalesce_get_interrupt_count(&ic));
    }

    /* Test 3: Timer not expired */
    coalesce_init(&ic, 5, 100);
    coalesce_record_event(&ic, 10);
    fire = coalesce_check_timer(&ic, 50);
    if (!fire) {
        printf("Test 3 (timer not expired): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (timer not expired): FAIL\\n");
    }

    /* Test 4: Timer expired */
    coalesce_init(&ic, 5, 100);
    coalesce_record_event(&ic, 10);
    fire = coalesce_check_timer(&ic, 150);
    if (fire && coalesce_get_interrupt_count(&ic) == 1) {
        printf("Test 4 (timer expired): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (timer expired): FAIL (fire=%d, int_count=%d)\\n", fire, coalesce_get_interrupt_count(&ic));
    }

    /* Test 5: Reset clears pending */
    coalesce_init(&ic, 5, 100);
    coalesce_record_event(&ic, 10);
    coalesce_record_event(&ic, 20);
    coalesce_reset(&ic);
    if (coalesce_get_pending_count(&ic) == 0) {
        printf("Test 5 (reset clears pending): PASS\\n");
        passed++;
    } else {
        printf("Test 5 (reset clears pending): FAIL (pending=%d)\\n", coalesce_get_pending_count(&ic));
    }

    /* Test 6: Multiple interrupt cycles */
    coalesce_init(&ic, 2, 100);
    coalesce_record_event(&ic, 10);
    coalesce_record_event(&ic, 20);  /* Fire 1 */
    coalesce_reset(&ic);
    coalesce_record_event(&ic, 30);
    coalesce_record_event(&ic, 40);  /* Fire 2 */
    if (coalesce_get_interrupt_count(&ic) == 2) {
        printf("Test 6 (multiple cycles): PASS\\n");
        passed++;
    } else {
        printf("Test 6 (multiple cycles): FAIL (int_count=%d)\\n", coalesce_get_interrupt_count(&ic));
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
