#!/usr/bin/env python3
"""
Evaluation script for: SSTF Disk Scheduler Implementation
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
#include <string.h>

#define MAX_REQUESTS 100

typedef struct {
    int head_position;
    int requests[MAX_REQUESTS];
    bool serviced[MAX_REQUESTS];
    int request_count;
} SSTFScheduler;

// === __STUDENT_CODE__ ===

int abs_val(int x) { return x < 0 ? -x : x; }

int main(void) {
    int passed = 0;
    int total = 3;

    // Test 1: Complex SSTF ordering
    {
        SSTFScheduler sched;
        sstf_init(&sched, 50);
        int requests[] = {95, 180, 34, 119, 11, 123, 62, 64};
        for (int i = 0; i < 8; i++) {
            sstf_add_request(&sched, requests[i]);
        }
        int order[MAX_REQUESTS];
        int order_count;
        int seek = sstf_process_all(&sched, order, &order_count);

        if (order_count == 8 && seek >= 200 && seek <= 280) {
            printf("Test 1 (Complex SSTF ordering): PASS\\n");
            passed++;
        } else {
            printf("Test 1 (Complex SSTF ordering): FAIL (seek=%d, count=%d)\\n", seek, order_count);
        }
    }

    // Test 2: Mixed positions
    {
        SSTFScheduler sched;
        sstf_init(&sched, 100);
        int requests[] = {50, 150, 90, 110};
        for (int i = 0; i < 4; i++) {
            sstf_add_request(&sched, requests[i]);
        }
        int order[MAX_REQUESTS];
        int order_count;
        int seek = sstf_process_all(&sched, order, &order_count);

        if (seek <= 180) {
            printf("Test 2 (Mixed positions): PASS\\n");
            passed++;
        } else {
            printf("Test 2 (Mixed positions): FAIL (seek=%d)\\n", seek);
        }
    }

    // Test 3: Simple case
    {
        SSTFScheduler sched;
        sstf_init(&sched, 0);
        int requests[] = {100, 50, 25};
        for (int i = 0; i < 3; i++) {
            sstf_add_request(&sched, requests[i]);
        }
        int order[MAX_REQUESTS];
        int order_count;
        int seek = sstf_process_all(&sched, order, &order_count);

        int expected[] = {25, 50, 100};
        bool order_correct = (order_count == 3);
        for (int i = 0; i < 3 && order_correct; i++) {
            if (order[i] != expected[i]) order_correct = false;
        }
        if (order_correct && seek == 100) {
            printf("Test 3 (Simple case): PASS\\n");
            passed++;
        } else {
            printf("Test 3 (Simple case): FAIL (seek=%d)\\n", seek);
        }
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
