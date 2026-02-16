#!/usr/bin/env python3
import sys
import os

# Add current directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from output_structure import Response_structure

"""
Evaluation script for: New Feature Development Question 5: Add I/O Tracing Support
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

#define MAX_TRACE_EVENTS 1024
#define MAX_PENDING_IOS 256

#define EVENT_SUBMIT    0
#define EVENT_COMPLETE  1
#define EVENT_INTERRUPT 2

#define OP_READ  0
#define OP_WRITE 1

#define STATUS_OK    0
#define STATUS_ERROR 1

struct trace_event {
    uint64_t timestamp;
    int event_type;
    int request_id;
    int op;
    uint64_t offset;
    uint32_t size;
    uint32_t latency_us;
    int status;
    int irq;
    uint32_t handler_time_ns;
};

struct io_tracer {
    struct trace_event *events;
    int buffer_size;
    int head;
    int count;
    int pending_ios[MAX_PENDING_IOS];
    int pending_count;
    bool enabled;
    uint64_t current_time;
};

/* Student's implementation */
'''

TEST_HARNESS = '''
int main() {
    int passed = 0;
struct io_tracer t;

    /* Test 1: Basic trace recording */
    tracer_init(&t, 100);
    tracer_enable(&t);
    tracer_trace_submit(&t, 1, OP_READ, 0, 4096);
    tracer_trace_complete(&t, 1, 100, STATUS_OK);
    struct trace_event events[100];
    int count = tracer_get_trace(&t, events, 100);
    if (count == 2) {
        printf("Test 1 (basic trace): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (basic trace): FAIL (count=%d)\\n", count);
    }
    tracer_destroy(&t);

    /* Test 2: Pending I/O tracking */
    tracer_init(&t, 100);
    tracer_enable(&t);
    tracer_trace_submit(&t, 1, OP_READ, 0, 4096);
    tracer_trace_submit(&t, 2, OP_WRITE, 4096, 4096);
    tracer_trace_complete(&t, 1, 100, STATUS_OK);
    int pending[100];
    count = tracer_get_pending_ios(&t, pending, 100);
    if (count == 1 && pending[0] == 2) {
        printf("Test 2 (pending tracking): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (pending tracking): FAIL (count=%d)\\n", count);
    }
    tracer_destroy(&t);

    /* Test 3: Circular buffer (overwrites old entries) */
    tracer_init(&t, 10);
    tracer_enable(&t);
    for (int i = 0; i < 20; i++) {
        tracer_trace_submit(&t, i, OP_READ, 0, 4096);
    }
    count = tracer_get_trace(&t, events, 100);
    if (count == 10) {
        printf("Test 3 (circular buffer): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (circular buffer): FAIL (count=%d)\\n", count);
    }
    tracer_destroy(&t);

    /* Test 4: Export JSON */
    tracer_init(&t, 100);
    tracer_enable(&t);
    tracer_trace_submit(&t, 1, OP_READ, 0, 4096);
    char json_buf[4096];
    int json_len = tracer_export_json(&t, json_buf, sizeof(json_buf));
    if (json_len > 0 && strstr(json_buf, "READ") != NULL) {
        printf("Test 4 (export JSON): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (export JSON): FAIL\\n");
    }
    tracer_destroy(&t);

    /* Test 5: Disabled tracer doesn't record */
    tracer_init(&t, 100);
    tracer_disable(&t);
    tracer_trace_submit(&t, 1, OP_READ, 0, 4096);
    count = tracer_get_trace(&t, events, 100);
    if (count == 0) {
        printf("Test 5 (disabled tracer): PASS\\n");
        passed++;
    } else {
        printf("Test 5 (disabled tracer): FAIL (count=%d)\\n", count);
    }
    tracer_destroy(&t);

    /* Test 6: Interrupt tracing */
    tracer_init(&t, 100);
    tracer_enable(&t);
    tracer_trace_interrupt(&t, 7, 500);
    count = tracer_get_trace(&t, events, 100);
    if (count == 1 && events[0].event_type == EVENT_INTERRUPT && events[0].irq == 7) {
        printf("Test 6 (interrupt trace): PASS\\n");
        passed++;
    } else {
        printf("Test 6 (interrupt trace): FAIL\\n");
    }
    tracer_destroy(&t);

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
