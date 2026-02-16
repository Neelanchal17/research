#!/usr/bin/env python3
"""
Evaluation script for: Disk Request Queue with Priority
Compiles and runs the student's C code with the test harness.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import subprocess
import tempfile
import re

from output_structure import Response_structure



TEST_HARNESS = '''
#include <stdio.h>
#include <stdlib.h>
#include <stdbool.h>

#define MAX_REQUESTS 100

typedef struct {
    int track;
    int priority;
    int order;
} DiskRequest;

typedef struct {
    DiskRequest requests[MAX_REQUESTS];
    int count;
    int next_order;
} PriorityDiskQueue;

// === __STUDENT_CODE__ ===

int main(void) {
    int passed = 0;
    int total = 6;

    PriorityDiskQueue q;
    prio_queue_init(&q);

    // Add requests
    prio_queue_add_request(&q, 100, 2);
    prio_queue_add_request(&q, 50, 0);
    prio_queue_add_request(&q, 75, 1);
    prio_queue_add_request(&q, 200, 0);

    // Check size
    if (prio_queue_size(&q) == 4) {
        printf("Test 1 (Queue size): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (Queue size): FAIL\\n");
    }

    // Get in priority order
    int track, priority;
    if (prio_queue_get_next_request(&q, &track, &priority) == 0 && track == 50 && priority == 0) {
        printf("Test 2 (First priority 0): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (First priority 0): FAIL\\n");
    }

    if (prio_queue_get_next_request(&q, &track, &priority) == 0 && track == 200 && priority == 0) {
        printf("Test 3 (Second priority 0): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (Second priority 0): FAIL\\n");
    }

    if (prio_queue_get_next_request(&q, &track, &priority) == 0 && track == 75 && priority == 1) {
        printf("Test 4 (Priority 1): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (Priority 1): FAIL\\n");
    }

    if (prio_queue_get_next_request(&q, &track, &priority) == 0 && track == 100 && priority == 2) {
        printf("Test 5 (Priority 2): PASS\\n");
        passed++;
    } else {
        printf("Test 5 (Priority 2): FAIL\\n");
    }

    // Empty queue
    if (prio_queue_is_empty(&q)) {
        printf("Test 6 (Empty queue): PASS\\n");
        passed++;
    } else {
        printf("Test 6 (Empty queue): FAIL\\n");
    }

    printf("\\nScore: %d/%d\\n", passed, total);
    return (passed == total) ? 0 : 1;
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
    """Evaluate the LLM response and return (passed, details, score, None)."""
    # Extract code from response
    response_text = response.code

    # Call the original evaluate logic
    result = _evaluate_impl(response_text)
    score = result.get("score", 0.0)
    passed = score >= 0.5
    return (passed, result, score, None)


def _evaluate_impl(response: str) -> dict:
    """Evaluate the student's C code implementation."""
    student_code = extract_c_code(response)
    # Replace the placeholder with student code
    full_code = TEST_HARNESS.replace('// === __STUDENT_CODE__ ===', student_code)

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
            return {"score": 0.0, "compiled": False, "error": compile_result.stderr}

        try:
            run_result = subprocess.run(
                [exe_file], capture_output=True, text=True, timeout=30
            )
            output = run_result.stdout
            score_match = re.search(r'Score:\s*(\d+)/(\d+)', output)
            if score_match:
                passed = int(score_match.group(1))
                total = int(score_match.group(2))
                return {"score": passed / total, "passed": passed, "total": total, "compiled": True, "output": output}
            return {"score": 0.0, "compiled": True, "error": "Could not parse score", "output": output}
        except subprocess.TimeoutExpired:
            return {"score": 0.0, "compiled": True, "error": "Execution timed out"}
        except Exception as e:
            return {"score": 0.0, "compiled": True, "error": str(e)}



if __name__ == "__main__":
    # Test with a sample response
    pass
