#!/usr/bin/env python3
import sys
import os

# Add current directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from output_structure import Response_structure

"""
Evaluation script for: Basic Implementation Question 14: Ring Buffer for I/O Queue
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

#define OP_READ  0
#define OP_WRITE 1
#define MAX_QUEUE_CAPACITY 256

struct io_request {
    int request_id;
    int operation;
    int block_num;
};

struct io_queue {
    struct io_request *buffer;
    int capacity;
    int head;
    int tail;
    int count;
};

/* Forward declarations */
void queue_init(struct io_queue *q, int capacity);
void queue_destroy(struct io_queue *q);
bool queue_enqueue(struct io_queue *q, int request_id, int operation, int block_num);
bool queue_dequeue(struct io_queue *q, struct io_request *out);
bool queue_is_empty(struct io_queue *q);
bool queue_is_full(struct io_queue *q);
int queue_size(struct io_queue *q);

/* Student's implementation */
'''

TEST_HARNESS = '''
int main() {
    int passed = 0;
    struct io_queue q;
    struct io_request req;

    /* Test 1: Empty queue check */
    queue_init(&q, 4);
    if (queue_is_empty(&q)) {
        printf("Test 1 (empty check): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (empty check): FAIL\\n");
    }
    queue_destroy(&q);

    /* Test 2: Enqueue and size */
    queue_init(&q, 4);
    queue_enqueue(&q, 1, OP_READ, 100);
    queue_enqueue(&q, 2, OP_WRITE, 200);
    if (queue_size(&q) == 2) {
        printf("Test 2 (enqueue and size): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (enqueue and size): FAIL (size=%d)\\n", queue_size(&q));
    }
    queue_destroy(&q);

    /* Test 3: Full queue check */
    queue_init(&q, 4);
    queue_enqueue(&q, 1, OP_READ, 100);
    queue_enqueue(&q, 2, OP_WRITE, 200);
    queue_enqueue(&q, 3, OP_READ, 300);
    queue_enqueue(&q, 4, OP_WRITE, 400);
    if (queue_is_full(&q)) {
        printf("Test 3 (full check): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (full check): FAIL\\n");
    }
    queue_destroy(&q);

    /* Test 4: Enqueue to full queue fails */
    queue_init(&q, 4);
    queue_enqueue(&q, 1, OP_READ, 100);
    queue_enqueue(&q, 2, OP_WRITE, 200);
    queue_enqueue(&q, 3, OP_READ, 300);
    queue_enqueue(&q, 4, OP_WRITE, 400);
    bool result = queue_enqueue(&q, 5, OP_READ, 500);
    if (!result && queue_size(&q) == 4) {
        printf("Test 4 (enqueue full fails): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (enqueue full fails): FAIL\\n");
    }
    queue_destroy(&q);

    /* Test 5: Dequeue returns correct values */
    queue_init(&q, 4);
    queue_enqueue(&q, 1, OP_READ, 100);
    queue_enqueue(&q, 2, OP_WRITE, 200);
    bool deq_result = queue_dequeue(&q, &req);
    if (deq_result && req.request_id == 1 && req.operation == OP_READ && req.block_num == 100) {
        printf("Test 5 (dequeue values): PASS\\n");
        passed++;
    } else {
        printf("Test 5 (dequeue values): FAIL (id=%d, op=%d, block=%d)\\n",
               req.request_id, req.operation, req.block_num);
    }
    queue_destroy(&q);

    /* Test 6: Wraparound behavior */
    queue_init(&q, 4);
    queue_enqueue(&q, 1, OP_READ, 100);
    queue_enqueue(&q, 2, OP_WRITE, 200);
    queue_enqueue(&q, 3, OP_READ, 300);
    queue_enqueue(&q, 4, OP_WRITE, 400);
    queue_dequeue(&q, &req);  /* Remove 1 */
    queue_dequeue(&q, &req);  /* Remove 2 */
    queue_enqueue(&q, 5, OP_READ, 500);  /* Wrap around */
    queue_enqueue(&q, 6, OP_WRITE, 600); /* Wrap around */
    if (queue_size(&q) == 4) {
        queue_dequeue(&q, &req);
        if (req.request_id == 3) {
            printf("Test 6 (wraparound): PASS\\n");
            passed++;
        } else {
            printf("Test 6 (wraparound): FAIL (expected id=3, got %d)\\n", req.request_id);
        }
    } else {
        printf("Test 6 (wraparound): FAIL (size=%d)\\n", queue_size(&q));
    }
    queue_destroy(&q);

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
