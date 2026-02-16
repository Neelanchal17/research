#!/usr/bin/env python3
"""
Evaluation script for: Basic Implementation Question 5: Segment Cleaner
Compiles and runs the student's C code with the test harness.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from output_structure import Response_structure
import re
import subprocess
import tempfile


HEADER_CODE = '''
#include <stdio.h>
#include <stdint.h>
#include <stdbool.h>
#include <stddef.h>
#include <math.h>

#define MAX_SEGMENTS 64

typedef struct {
    double utilization;
    uint32_t age;
    bool is_valid;
} SegmentInfo;

typedef struct {
    SegmentInfo segments[MAX_SEGMENTS];
    size_t num_segments;
    size_t blocks_per_segment;
} SegmentCleaner;
'''

TEST_HARNESS = '''
int main(){
    int passed = 0;
    SegmentCleaner sc;

/* Test 1: Initialize and update */
    cleaner_init(&sc, 10, 8);
    cleaner_update_segment(&sc, 0, 0.5, 10);
    cleaner_update_segment(&sc, 1, 0.3, 20);
    cleaner_update_segment(&sc, 2, 0.8, 30);
    printf("Test 1 (init/update): PASS\\n");
    passed++;

    /* Test 2: Calculate benefit */
    /* Seg 0: (1-0.5)*10/(1+0.5) = 0.5*10/1.5 = 3.33 */
    double b0 = cleaner_calc_benefit(&sc, 0);
    /* Seg 1: (1-0.3)*20/(1+0.3) = 0.7*20/1.3 = 10.77 */
    double b1 = cleaner_calc_benefit(&sc, 1);
    if (fabs(b0 - 3.33) < 0.1 && fabs(b1 - 10.77) < 0.1) {
        printf("Test 2 (calc benefit): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (calc benefit): FAIL (b0=%.2f, b1=%.2f)\\n", b0, b1);
    }

    /* Test 3: Select best segment */
    int best = cleaner_select_segment(&sc, 1.0);
    if (best == 1) {  /* Segment 1 has highest benefit */
        printf("Test 3 (select best): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (select best): FAIL (got %d)\\n", best);
    }

    /* Test 4: Select with threshold */
    int best_thresh = cleaner_select_segment(&sc, 0.4);
    if (best_thresh == 1) {  /* Only seg 1 below 0.4 */
        printf("Test 4 (with threshold): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (with threshold): FAIL\\n");
    }

    /* Test 5: Full segment (util=1.0) has 0 benefit */
    cleaner_update_segment(&sc, 3, 1.0, 100);
    if (fabs(cleaner_calc_benefit(&sc, 3)) < 0.01) {
        printf("Test 5 (full segment): PASS\\n");
        passed++;
    } else {
        printf("Test 5 (full segment): FAIL\\n");
    }

    /* Test 6: Mark cleaned resets segment */
    cleaner_mark_cleaned(&sc, 1);
    double util_after = sc.segments[1].utilization;
    if (util_after == 0.0) {
        printf("Test 6 (mark cleaned): PASS\\n");
        passed++;
    } else {
        printf("Test 6 (mark cleaned): FAIL\\n");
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
    response_str = response.code

    """Evaluate the student's C code implementation."""
    student_code = extract_c_code(response_str)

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
            result_score = 0.0
            passed = result_score >= 0.5
            return (passed, {"score": result_score}, result_score, None)

        try:
            run_result = subprocess.run(
                [exe_file], capture_output=True, text=True, timeout=30
            )
            output = run_result.stdout

            score_match = re.search(r'Score:\s*(\d+)/(\d+)', output)
            if score_match:
                passed = int(score_match.group(1))
                total = int(score_match.group(2))
                result_score = passed / total
                passed = result_score >= 0.5
                return (passed, {"score": result_score}, result_score, None)
            result_score = 0.0
            passed = result_score >= 0.5
            return (passed, {"score": result_score}, result_score, None)
        except subprocess.TimeoutExpired:
            result_score = 0.0
            passed = result_score >= 0.5
            return (passed, {"score": result_score}, result_score, None)
        except Exception as e:
            result_score = 0.0
            passed = result_score >= 0.5
            return (passed, {"score": result_score}, result_score, None)


if __name__ == "__main__":
    # Simple test
    test_response = Response_structure(code="test code")
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")
