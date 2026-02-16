#!/usr/bin/env python3
"""
Evaluation script for: Basic Implementation Question 10: LFS Efficiency Calculator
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

typedef struct {
    size_t segment_size;
    size_t block_size;
    double disk_bandwidth_mbps;
} LFSEfficiency;
'''

TEST_HARNESS = '''
int main(){
    int passed = 0;
    LFSEfficiency e;

/* Test 1: Write cost at 0% utilization = 2 */
    eff_init(&e, 1024*1024, 4096, 100);
    if (fabs(eff_write_cost(&e, 0.0) - 2.0) < 0.01) {
        printf("Test 1 (cost at 0%%): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (cost at 0%%): FAIL\\n");
    }

    /* Test 2: Write cost at 50% = 4 */
    if (fabs(eff_write_cost(&e, 0.5) - 4.0) < 0.01) {
        printf("Test 2 (cost at 50%%): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (cost at 50%%): FAIL\\n");
    }

    /* Test 3: Effective bandwidth at 0% = 50 MB/s */
    if (fabs(eff_bandwidth(&e, 0.0) - 50.0) < 0.1) {
        printf("Test 3 (bw at 0%%): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (bw at 0%%): FAIL\\n");
    }

    /* Test 4: Cleaning overhead at 50% live = 3 */
    if (fabs(eff_cleaning_overhead(0.5) - 3.0) < 0.01) {
        printf("Test 4 (cleaning overhead): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (cleaning overhead): FAIL\\n");
    }

    /* Test 5: Segment write time (256 blocks * 4KB = 1MB at 100MB/s = 10ms) */
    if (fabs(eff_segment_time_ms(&e, 256) - 10.0) < 0.1) {
        printf("Test 5 (segment time): PASS\\n");
        passed++;
    } else {
        printf("Test 5 (segment time): FAIL\\n");
    }

    /* Test 6: Optimal utilization for 25% bw ratio = 0.5 */
    if (fabs(eff_optimal_utilization(0.25) - 0.5) < 0.01) {
        printf("Test 6 (optimal util): PASS\\n");
        passed++;
    } else {
        printf("Test 6 (optimal util): FAIL\\n");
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
