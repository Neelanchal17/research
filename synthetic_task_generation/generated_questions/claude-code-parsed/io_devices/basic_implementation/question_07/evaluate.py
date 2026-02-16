#!/usr/bin/env python3
import sys
import os

# Add current directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from output_structure import Response_structure

"""
Evaluation script for: Basic Implementation Question 7: Interrupt Coalescing
Compiles and runs the student's C code with the test harness.
"""

import subprocess
import tempfile
import re

HEADER_CODE = '''
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdbool.h>
#include <stdint.h>

struct coalescer_stats {
    uint64_t total_events;
    uint64_t total_interrupts;
};

struct interrupt_coalescer {
    uint32_t max_delay_us;
    uint32_t max_count;
    uint32_t pending_count;
    uint64_t first_event_time;
    bool has_pending;
    struct coalescer_stats stats;
};

/* Student's implementation */
'''

TEST_HARNESS = '''
int main() {
struct interrupt_coalescer coal;
    struct coalescer_stats stats;
    int passed = 0;

    /* max_delay=100us, max_count=5 */
    coalescer_init(&coal, 100, 5);

    /* Test 1: First 4 events should not trigger interrupt */
    bool all_false = true;
    for (int i = 0; i < 4; i++) {
        if (coalescer_record_event(&coal, i * 10)) {
            all_false = false;
        }
    }
    if (all_false) {
        printf("Test 1 (no early interrupt): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (no early interrupt): FAIL\\n");
    }

    /* Test 2: 5th event should trigger interrupt (max_count reached) */
    if (coalescer_record_event(&coal, 40)) {
        printf("Test 2 (max_count trigger): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (max_count trigger): FAIL\\n");
    }

    /* Test 3: Pending count should be 5 */
    if (coalescer_get_pending_count(&coal) == 5) {
        printf("Test 3 (pending count): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (pending count): FAIL (count=%u)\\n", coalescer_get_pending_count(&coal));
    }

    /* Test 4: Reset and test timeout - not yet expired */
    coalescer_reset(&coal);
    coalescer_record_event(&coal, 1000);
    if (!coalescer_check_timeout(&coal, 1050)) {
        printf("Test 4 (timeout not expired): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (timeout not expired): FAIL\\n");
    }

    /* Test 5: Timeout should be expired at 100us */
    if (coalescer_check_timeout(&coal, 1100)) {
        printf("Test 5 (timeout expired): PASS\\n");
        passed++;
    } else {
        printf("Test 5 (timeout expired): FAIL\\n");
    }

    /* Test 6: Test statistics */
    coalescer_reset(&coal);
    for (int i = 0; i < 10; i++) {
        coalescer_record_event(&coal, 2000 + i);
    }
    coalescer_get_stats(&coal, &stats);
    if (stats.total_events >= 10) {
        printf("Test 6 (statistics): PASS\\n");
        passed++;
    } else {
        printf("Test 6 (statistics): FAIL (events=%lu)\\n", (unsigned long)stats.total_events);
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
