#!/usr/bin/env python3
import sys
import os

# Add current directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from output_structure import Response_structure

"""
Evaluation script for: Debugging Question 4: Missing Memory Barrier
Debugging question with MCQ and code fix.
"""

import subprocess
import tempfile
import re

HEADER_CODE = '''
#include <stdio.h>
#include <stdint.h>
#include <string.h>

struct device {
    volatile uint32_t request_buffer[4];
    volatile uint32_t doorbell;
    int write_order[5];
    int write_count;
};

struct request {
    uint32_t command;
    uint32_t lba;
    uint32_t length;
};

static struct device test_dev;
static int barrier_called = 0;

/* Mock memory barrier - records that it was called */
void __test_barrier(void) {
    barrier_called = 1;
    test_dev.write_order[test_dev.write_count++] = 99;  /* Marker for barrier */
}

/* Wrapper macros for testing */
#define __sync_synchronize() __test_barrier()
#define wmb() __test_barrier()

/* Reset test device state */
void reset_test_device(void) {
    memset(&test_dev, 0, sizeof(test_dev));
    barrier_called = 0;
}

/* Student's fixed implementation */
'''

MCQ_ANSWER = "B"

TEST_HARNESS = '''
/* Verify ordering: barrier must come before doorbell */
int verify_ordering(void) {
    int barrier_pos = -1;
    for (int i = 0; i < test_dev.write_count; i++) {
        if (test_dev.write_order[i] == 99) {
            barrier_pos = i;
            break;
        }
    }
    return barrier_pos >= 0 && barrier_pos < test_dev.write_count - 1;
}

int main() {
    int passed = 0;
    struct request req = {0x01, 0x1000, 512};

    /* Test 1: Function should compile and run */
    reset_test_device();
    submit_io_request(&test_dev, &req);
    printf("Test 1 (execution): PASS\\n");
    passed++;

    /* Test 2: Memory barrier should be called */
    reset_test_device();
    submit_io_request(&test_dev, &req);
    if (barrier_called) {
        printf("Test 2 (barrier called): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (barrier called): FAIL\\n");
    }

    /* Test 3: struct request data should be written */
    reset_test_device();
    submit_io_request(&test_dev, &req);
    if (test_dev.request_buffer[0] == 0x01 &&
        test_dev.request_buffer[1] == 0x1000 &&
        test_dev.request_buffer[2] == 512) {
        printf("Test 3 (request data): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (request data): FAIL\\n");
    }

    /* Test 4: Doorbell should be rung */
    if (test_dev.doorbell == 1) {
        printf("Test 4 (doorbell): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (doorbell): FAIL\\n");
    }

    /* Test 5: Multiple requests */
    reset_test_device();
    struct request req2 = {0x02, 0x2000, 1024};
    submit_io_request(&test_dev, &req);
    reset_test_device();
    submit_io_request(&test_dev, &req2);
    if (test_dev.request_buffer[0] == 0x02 &&
        test_dev.request_buffer[1] == 0x2000 &&
        barrier_called) {
        printf("Test 5 (multiple requests): PASS\\n");
        passed++;
    } else {
        printf("Test 5 (multiple requests): FAIL\\n");
    }

    printf("Score: %d/5\\n", passed);
    return passed == 5 ? 0 : 1;
}
'''

CORRECT_LINES = ['19']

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
        answer="19",
        code='''
void submit_io_request(struct device *dev, struct request *req) {
dev->request_buffer[0] = req->command;
dev->request_buffer[1] = req->lba;
dev->request_buffer[2] = req->length;
19      /* Write memory barrier ensures all writes complete before doorbell */
__sync_synchronize();  /* Or wmb() / asm volatile("" ::: "memory") */
22      dev->doorbell = 1;
}
'''
    )
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")
