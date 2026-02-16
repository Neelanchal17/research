#!/usr/bin/env python3
import sys
import os

# Add current directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from output_structure import Response_structure

"""
Evaluation script for: Basic Implementation Question 5: I/O Request Queue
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
#include <stddef.h>
#include <string.h>

#define REQ_STATUS_PENDING     0
#define REQ_STATUS_IN_PROGRESS 1
#define REQ_STATUS_COMPLETED   2
#define REQ_STATUS_ERROR       3
#define REQ_STATUS_CANCELLED   4

#define REQ_OP_READ  0
#define REQ_OP_WRITE 1

struct io_request {
    uint32_t request_id;
    int operation;
    uint32_t block;
    uint8_t *data;
    size_t data_len;
    int status;
};

struct io_request_queue {
    struct io_request **requests;
    int max_size;
    int head;
    int tail;
    int count;
    struct io_request **all_requests;
    int all_count;
};

/* Student's implementation */
'''

TEST_HARNESS = '''
int main() {
    int passed = 0;
struct io_request_queue q;

    queue_init(&q, 10);

    /* Test 1: Submit requests */
    struct io_request req1 = {1, REQ_OP_READ, 0, NULL, 0, REQ_STATUS_PENDING};
    struct io_request req2 = {2, REQ_OP_WRITE, 1, (uint8_t*)"data", 4, REQ_STATUS_PENDING};
    if (queue_submit(&q, &req1) == 0 && queue_submit(&q, &req2) == 0) {
        printf("Test 1 (submit requests): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (submit requests): FAIL\\n");
    }

    /* Test 2: Check pending count */
    if (queue_pending_count(&q) == 2) {
        printf("Test 2 (pending count): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (pending count): FAIL (count=%d)\\n", queue_pending_count(&q));
    }

    /* Test 3: Get next request */
    struct io_request *next = queue_get_next(&q);
    if (next && next->request_id == 1) {
        printf("Test 3 (get next): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (get next): FAIL\\n");
    }

    /* Test 4: Check status */
    if (queue_get_status(&q, 1) == REQ_STATUS_IN_PROGRESS) {
        printf("Test 4 (status in_progress): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (status in_progress): FAIL\\n");
    }

    /* Test 5: Pending request status */
    if (queue_get_status(&q, 2) == REQ_STATUS_PENDING) {
        printf("Test 5 (status pending): PASS\\n");
        passed++;
    } else {
        printf("Test 5 (status pending): FAIL\\n");
    }

    /* Test 6: Complete request */
    queue_complete(&q, 1, true);
    if (queue_get_status(&q, 1) == REQ_STATUS_COMPLETED) {
        printf("Test 6 (complete request): PASS\\n");
        passed++;
    } else {
        printf("Test 6 (complete request): FAIL\\n");
    }

    /* Test 7: Cancel pending request */
    if (queue_cancel(&q, 2) == 0) {
        printf("Test 7 (cancel pending): PASS\\n");
        passed++;
    } else {
        printf("Test 7 (cancel pending): FAIL\\n");
    }

    /* Test 8: Queue should be empty */
    if (queue_pending_count(&q) == 0) {
        printf("Test 8 (empty queue): PASS\\n");
        passed++;
    } else {
        printf("Test 8 (empty queue): FAIL (count=%d)\\n", queue_pending_count(&q));
    }

    /* Test 9: Queue full handling */
    queue_destroy(&q);
    queue_init(&q, 2);
    struct io_request req3 = {3, REQ_OP_READ, 0, NULL, 0, REQ_STATUS_PENDING};
    struct io_request req4 = {4, REQ_OP_READ, 0, NULL, 0, REQ_STATUS_PENDING};
    struct io_request req5 = {5, REQ_OP_READ, 0, NULL, 0, REQ_STATUS_PENDING};
    queue_submit(&q, &req3);
    queue_submit(&q, &req4);
    if (queue_submit(&q, &req5) == -1) {
        printf("Test 9 (queue full): PASS\\n");
        passed++;
    } else {
        printf("Test 9 (queue full): FAIL\\n");
    }

    queue_destroy(&q);

    printf("Score: %d/9\\n", passed);
    return passed == 9 ? 0 : 1;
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
