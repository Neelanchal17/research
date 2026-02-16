#!/usr/bin/env python3
import sys
import os

# Add current directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from output_structure import Response_structure

"""
Evaluation script for: Basic Implementation Question 18: I/O Scheduler with Priority Queue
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

#define MAX_PRIORITIES 16
#define MAX_REQUESTS_PER_PRIORITY 256

struct priority_scheduler {
    int request_queues[MAX_PRIORITIES][MAX_REQUESTS_PER_PRIORITY];
    int queue_sizes[MAX_PRIORITIES];
    int num_priorities;
};

/* Forward declarations */
void sched_init(struct priority_scheduler *sched, int num_priorities);
bool sched_submit_request(struct priority_scheduler *sched, int request_id, int priority);
int sched_get_next_request(struct priority_scheduler *sched);
bool sched_cancel_request(struct priority_scheduler *sched, int request_id);
int sched_get_pending_count(struct priority_scheduler *sched);
int sched_get_pending_by_priority(struct priority_scheduler *sched, int priority);

/* Student's implementation */
'''

TEST_HARNESS = '''
int main() {
    int passed = 0;
    struct priority_scheduler sched;

    /* Test 1: Submit request */
    sched_init(&sched, 4);
    bool result = sched_submit_request(&sched, 1, 2);
    if (result && sched_get_pending_count(&sched) == 1) {
        printf("Test 1 (submit request): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (submit request): FAIL\\n");
    }

    /* Test 2: Invalid priority rejected */
    sched_init(&sched, 4);
    result = sched_submit_request(&sched, 1, 5);
    if (!result) {
        printf("Test 2 (invalid priority): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (invalid priority): FAIL\\n");
    }

    /* Test 3: Priority ordering - highest first */
    sched_init(&sched, 4);
    sched_submit_request(&sched, 1, 2);  /* Lower priority */
    sched_submit_request(&sched, 2, 0);  /* Highest priority */
    sched_submit_request(&sched, 3, 2);  /* Lower priority */
    int next = sched_get_next_request(&sched);
    if (next == 2) {
        printf("Test 3 (priority ordering): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (priority ordering): FAIL (got %d, expected 2)\\n", next);
    }

    /* Test 4: FIFO within same priority */
    sched_init(&sched, 4);
    sched_submit_request(&sched, 10, 1);
    sched_submit_request(&sched, 20, 1);
    sched_submit_request(&sched, 30, 1);
    next = sched_get_next_request(&sched);
    if (next == 10) {
        printf("Test 4 (FIFO same priority): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (FIFO same priority): FAIL (got %d)\\n", next);
    }

    /* Test 5: Cancel request */
    sched_init(&sched, 4);
    sched_submit_request(&sched, 1, 2);
    sched_submit_request(&sched, 2, 2);
    sched_submit_request(&sched, 3, 2);
    result = sched_cancel_request(&sched, 2);
    if (result && sched_get_pending_count(&sched) == 2) {
        printf("Test 5 (cancel request): PASS\\n");
        passed++;
    } else {
        printf("Test 5 (cancel request): FAIL (result=%d, count=%d)\\n", result, sched_get_pending_count(&sched));
    }

    /* Test 6: Get pending by priority */
    sched_init(&sched, 4);
    sched_submit_request(&sched, 1, 2);
    sched_submit_request(&sched, 2, 0);
    sched_submit_request(&sched, 3, 2);
    int count = sched_get_pending_by_priority(&sched, 2);
    if (count == 2) {
        printf("Test 6 (pending by priority): PASS\\n");
        passed++;
    } else {
        printf("Test 6 (pending by priority): FAIL (count=%d)\\n", count);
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
