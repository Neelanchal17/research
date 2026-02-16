#!/usr/bin/env python3
"""
Evaluation script for: LOOK Disk Scheduler Implementation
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
#define DIRECTION_UP 1
#define DIRECTION_DOWN 0

typedef struct {
    int head_position;
    int direction;
    int requests[MAX_REQUESTS];
    int request_count;
} LOOKScheduler;

// === __STUDENT_CODE__ ===

int main(void) {
    int passed = 0;
    int total = 5;

    // Test 1: LOOK moving up
    {
        LOOKScheduler sched;
        look_init(&sched, 50, DIRECTION_UP);
        int requests[] = {176, 79, 34, 60, 92, 11, 41, 114};
        for (int i = 0; i < 8; i++) {
            look_add_request(&sched, requests[i]);
        }
        int order[MAX_REQUESTS];
        int order_count;
        int seek = look_process_all(&sched, order, &order_count);

        // LOOK up: 60, 79, 92, 114, 176; then down: 41, 34, 11
        // Should not go beyond 176 (highest request)
        if (seek >= 250 && seek <= 320) {
            printf("Test 1 (LOOK moving up): PASS\\n");
            passed++;
        } else {
            printf("Test 1 (LOOK moving up): FAIL (seek=%d, expected 250-320)\\n", seek);
        }
    }

    // Test 2: LOOK moving down
    {
        LOOKScheduler sched;
        look_init(&sched, 100, DIRECTION_DOWN);
        int requests[] = {50, 150, 25};
        for (int i = 0; i < 3; i++) {
            look_add_request(&sched, requests[i]);
        }
        int order[MAX_REQUESTS];
        int order_count;
        int seek = look_process_all(&sched, order, &order_count);

        // Should start going down
        if (order_count > 0 && (order[0] == 50 || order[0] == 25)) {
            printf("Test 2 (LOOK moving down): PASS\\n");
            passed++;
        } else {
            printf("Test 2 (LOOK moving down): FAIL (first=%d)\\n", order_count > 0 ? order[0] : -1);
        }
    }

    // Test 3: Single request
    {
        LOOKScheduler sched;
        look_init(&sched, 50, DIRECTION_UP);
        look_add_request(&sched, 75);
        int order[MAX_REQUESTS];
        int order_count;
        int seek = look_process_all(&sched, order, &order_count);

        if (order_count == 1 && seek == 25) {
            printf("Test 3 (Single request): PASS\\n");
            passed++;
        } else {
            printf("Test 3 (Single request): FAIL (count=%d, seek=%d)\\n", order_count, seek);
        }
    }

    // Test 4: LOOK does not go beyond highest request
    {
        LOOKScheduler sched;
        look_init(&sched, 50, DIRECTION_UP);
        look_add_request(&sched, 60);
        look_add_request(&sched, 80);
        look_add_request(&sched, 30);
        int order[MAX_REQUESTS];
        int order_count;
        int seek = look_process_all(&sched, order, &order_count);

        // Should go: 50->60->80->30 (no going to boundary, just to 80 then down)
        // Seek = 30 (to 80) + 50 (to 30) = 80
        if (seek >= 70 && seek <= 90 && order_count == 3) {
            printf("Test 4 (No boundary traversal): PASS\\n");
            passed++;
        } else {
            printf("Test 4 (No boundary traversal): FAIL (seek=%d)\\n", seek);
        }
    }

    // Test 5: Requests only in current direction
    {
        LOOKScheduler sched;
        look_init(&sched, 50, DIRECTION_UP);
        look_add_request(&sched, 60);
        look_add_request(&sched, 80);
        look_add_request(&sched, 70);
        int order[MAX_REQUESTS];
        int order_count;
        look_process_all(&sched, order, &order_count);

        // Should be sorted ascending: 60, 70, 80
        if (order_count == 3 && order[0] == 60 && order[1] == 70 && order[2] == 80) {
            printf("Test 5 (Correct ascending order): PASS\\n");
            passed++;
        } else {
            printf("Test 5 (Correct ascending order): FAIL\\n");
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
