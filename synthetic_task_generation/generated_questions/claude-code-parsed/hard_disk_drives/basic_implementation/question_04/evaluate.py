#!/usr/bin/env python3
"""
Evaluation script for: C-SCAN Disk Scheduler Implementation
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
    int max_track;
    int requests[MAX_REQUESTS];
    int request_count;
} CSCANScheduler;

// === __STUDENT_CODE__ ===

int main(void) {
    int passed = 0;
    int total = 5;

    // Test 1: C-SCAN with multiple requests
    {
        CSCANScheduler sched;
        cscan_init(&sched, 50, 199);
        int requests[] = {176, 79, 34, 60, 92, 11, 41, 114};
        for (int i = 0; i < 8; i++) {
            cscan_add_request(&sched, requests[i]);
        }
        int order[MAX_REQUESTS];
        int order_count;
        int seek = cscan_process_all(&sched, order, &order_count);

        // Verify C-SCAN behavior: requests above head first, then from 0
        if (seek >= 350 && seek <= 420) {
            printf("Test 1 (C-SCAN multiple requests): PASS\\n");
            passed++;
        } else {
            printf("Test 1 (C-SCAN multiple requests): FAIL (seek=%d)\\n", seek);
        }
    }

    // Test 2: Simple C-SCAN
    {
        CSCANScheduler sched;
        cscan_init(&sched, 100, 199);
        int requests[] = {50, 180, 25};
        for (int i = 0; i < 3; i++) {
            cscan_add_request(&sched, requests[i]);
        }
        int order[MAX_REQUESTS];
        int order_count;
        int seek = cscan_process_all(&sched, order, &order_count);

        // Should service 180 first (above head)
        if (order_count > 0 && order[0] == 180) {
            printf("Test 2 (Simple C-SCAN): PASS\\n");
            passed++;
        } else {
            printf("Test 2 (Simple C-SCAN): FAIL (first=%d)\\n", order_count > 0 ? order[0] : -1);
        }
    }

    // Test 3: Single request above head
    {
        CSCANScheduler sched;
        cscan_init(&sched, 50, 199);
        cscan_add_request(&sched, 75);
        int order[MAX_REQUESTS];
        int order_count;
        int seek = cscan_process_all(&sched, order, &order_count);

        if (order_count == 1 && seek == 25) {
            printf("Test 3 (Single request above head): PASS\\n");
            passed++;
        } else {
            printf("Test 3 (Single request above head): FAIL (count=%d, seek=%d)\\n", order_count, seek);
        }
    }

    // Test 4: Single request below head (should wrap around)
    {
        CSCANScheduler sched;
        cscan_init(&sched, 50, 199);
        cscan_add_request(&sched, 25);
        int order[MAX_REQUESTS];
        int order_count;
        int seek = cscan_process_all(&sched, order, &order_count);

        // C-SCAN goes to end (199), jumps to 0, then to 25
        // Seek = 149 (to 199) + 199 (jump back) + 25 (to request) = 373
        if (order_count == 1 && seek >= 350 && seek <= 400) {
            printf("Test 4 (Single request below head): PASS\\n");
            passed++;
        } else {
            printf("Test 4 (Single request below head): FAIL (seek=%d)\\n", seek);
        }
    }

    // Test 5: All requests above head
    {
        CSCANScheduler sched;
        cscan_init(&sched, 50, 199);
        cscan_add_request(&sched, 60);
        cscan_add_request(&sched, 80);
        cscan_add_request(&sched, 70);
        int order[MAX_REQUESTS];
        int order_count;
        cscan_process_all(&sched, order, &order_count);

        // Should be sorted ascending: 60, 70, 80
        if (order_count == 3 && order[0] == 60 && order[1] == 70 && order[2] == 80) {
            printf("Test 5 (All requests above head sorted): PASS\\n");
            passed++;
        } else {
            printf("Test 5 (All requests above head sorted): FAIL\\n");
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
