#!/usr/bin/env python3
"""
Evaluation script for: SCAN (Elevator) Disk Scheduler Implementation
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
    int max_track;
    int direction;
    int requests[MAX_REQUESTS];
    int request_count;
} SCANScheduler;

// === __STUDENT_CODE__ ===

int main(void) {
    int passed = 0;
    int total = 5;

    // Test 1: SCAN moving up
    {
        SCANScheduler sched;
        scan_init(&sched, 50, 199, DIRECTION_UP);
        int requests[] = {176, 79, 34, 60, 92, 11, 41, 114};
        for (int i = 0; i < 8; i++) {
            scan_add_request(&sched, requests[i]);
        }
        int order[MAX_REQUESTS];
        int order_count;
        int seek = scan_process_all(&sched, order, &order_count);

        // Head goes: 50->60->79->92->114->176->199->41->34->11
        // Seek: 149 (to 199) + 188 (to 11) = 337
        if (seek >= 300 && seek <= 380) {
            printf("Test 1 (SCAN moving up): PASS\\n");
            passed++;
        } else {
            printf("Test 1 (SCAN moving up): FAIL (seek=%d, expected ~337)\\n", seek);
        }
    }

    // Test 2: SCAN moving down
    {
        SCANScheduler sched;
        scan_init(&sched, 100, 199, DIRECTION_DOWN);
        int requests[] = {50, 150, 25, 175};
        for (int i = 0; i < 4; i++) {
            scan_add_request(&sched, requests[i]);
        }
        int order[MAX_REQUESTS];
        int order_count;
        int seek = scan_process_all(&sched, order, &order_count);

        // Head goes: 100->50->25->0->150->175
        if ((order_count >= 1) && (order[0] == 50 || order[0] == 25)) {
            printf("Test 2 (SCAN moving down): PASS\\n");
            passed++;
        } else {
            printf("Test 2 (SCAN moving down): FAIL (first=%d)\\n", order_count > 0 ? order[0] : -1);
        }
    }

    // Test 3: Single request (SCAN goes to boundary, so seek includes 50->75->199 = 149)
    {
        SCANScheduler sched;
        scan_init(&sched, 50, 199, DIRECTION_UP);
        scan_add_request(&sched, 75);
        int order[MAX_REQUESTS];
        int order_count;
        int seek = scan_process_all(&sched, order, &order_count);

        // SCAN: 50->75 (25) + 75->199 (124) = 149, or LOOK: just 25
        if (order_count == 1 && (seek == 25 || seek == 149)) {
            printf("Test 3 (Single request): PASS\\n");
            passed++;
        } else {
            printf("Test 3 (Single request): FAIL (count=%d, seek=%d)\\n", order_count, seek);
        }
    }

    // Test 4: Correct order verification (ascending in current direction)
    {
        SCANScheduler sched;
        scan_init(&sched, 50, 199, DIRECTION_UP);
        scan_add_request(&sched, 60);
        scan_add_request(&sched, 80);
        scan_add_request(&sched, 70);
        int order[MAX_REQUESTS];
        int order_count;
        scan_process_all(&sched, order, &order_count);

        // Should be sorted: 60, 70, 80
        if (order_count == 3 && order[0] == 60 && order[1] == 70 && order[2] == 80) {
            printf("Test 4 (Correct ascending order): PASS\\n");
            passed++;
        } else {
            printf("Test 4 (Correct ascending order): FAIL\\n");
        }
    }

    // Test 5: Head at boundary
    {
        SCANScheduler sched;
        scan_init(&sched, 0, 199, DIRECTION_UP);
        int requests[] = {50, 100, 150};
        for (int i = 0; i < 3; i++) {
            scan_add_request(&sched, requests[i]);
        }
        int order[MAX_REQUESTS];
        int order_count;
        int seek = scan_process_all(&sched, order, &order_count);

        // Starting at 0 going up: 50, 100, 150
        // LOOK: seek = 150, SCAN: seek = 150 + (199-150) = 199
        if ((seek == 150 || seek == 199) && order_count == 3) {
            printf("Test 5 (Head at boundary): PASS\\n");
            passed++;
        } else {
            printf("Test 5 (Head at boundary): FAIL (seek=%d, count=%d)\\n", seek, order_count);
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
