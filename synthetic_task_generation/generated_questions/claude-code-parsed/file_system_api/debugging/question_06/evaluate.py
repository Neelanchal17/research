#!/usr/bin/env python3
"""
Evaluation script - transformed for test_eval_unified.py
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from output_structure import Response_structure

import re
import subprocess
import tempfile

EXPECTED_LINES = """Lines 22, 25, and 32 (SEEK_CUR and SEEK_END don't use current position/size, no negative check)"""

MCQ_ANSWER = "B"

TEST_HARNESS = """
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdbool.h>
#include <stdint.h>
#include <sys/types.h>

#define SEEK_SET 0
#define SEEK_CUR 1
#define SEEK_END 2

struct file {
size_t offset;
    size_t size;
};

__STUDENT_CODE__

int main() {
    int passed = 0;
    struct file f = {0, 100};  /* offset=0, size=100 */

    /* Test 1: SEEK_SET */
    off_t pos = file_seek(&f, 50, SEEK_SET);
    if (pos == 50 && f.offset == 50) {
        printf("Test 1 (SEEK_SET): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (SEEK_SET): FAIL (pos=%ld)\\n", (long)pos);
    }

    /* Test 2: SEEK_CUR forward */
    f.offset = 20;
    pos = file_seek(&f, 30, SEEK_CUR);
    if (pos == 50 && f.offset == 50) {
        printf("Test 2 (SEEK_CUR forward): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (SEEK_CUR forward): FAIL (pos=%ld)\\n", (long)pos);
    }

    /* Test 3: SEEK_CUR backward */
    f.offset = 50;
    pos = file_seek(&f, -20, SEEK_CUR);
    if (pos == 30 && f.offset == 30) {
        printf("Test 3 (SEEK_CUR backward): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (SEEK_CUR backward): FAIL (pos=%ld)\\n", (long)pos);
    }

    /* Test 4: SEEK_END */
    pos = file_seek(&f, -10, SEEK_END);
    if (pos == 90 && f.offset == 90) {
        printf("Test 4 (SEEK_END): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (SEEK_END): FAIL (pos=%ld)\\n", (long)pos);
    }

    /* Test 5: Invalid seek before beginning */
    f.offset = 10;
    pos = file_seek(&f, -20, SEEK_CUR);
    if (pos  < 0) {
        printf("Test 5 (invalid negative): PASS\\n");
        passed++;
    } else {
        printf("Test 5 (invalid negative): FAIL (pos=%ld)\\n", (long)pos);
    }

    /* Test 6: SEEK_END to end */
    pos = file_seek(&f, 0, SEEK_END);
    if (pos == 100) {
        printf("Test 6 (SEEK_END to end): PASS\\n");
        passed++;
    } else {
        printf("Test 6 (SEEK_END to end): FAIL (pos=%ld)\\n", (long)pos);
    }

    printf("Score: %d/6\\n", passed);
    return passed == 6 ? 0 : 1;
}
"""

def extract_c_code(response: str) -> str:
    """Extract C code from response."""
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
    """Evaluate the response and return a tuple (passed, details, score, None)."""
    response_str = response.answer + "\\n" + response.code

    # Check line identification (worth 30%)
    line_score = check_mcq_answer(response.answer)

    # Check code fix with test harness (worth 70%)
    student_code = extract_c_code(response.code)
    if not student_code.strip():
        details = {"score": line_score, "line_score": line_score, "compiled": False, "error": "No code found"}

        score = details["score"]

        passed = score >= 0.5

        return (passed, details, score, None)
    full_code = TEST_HARNESS.replace("__STUDENT_CODE__", student_code)

    with tempfile.TemporaryDirectory() as tmpdir:
        src_file = os.path.join(tmpdir, 'solution.c')
        exe_file = os.path.join(tmpdir, 'solution')

        with open(src_file, 'w') as f:
            f.write(full_code)

        try:
            compile_result = subprocess.run(
                ['gcc', '-o', exe_file, src_file, '-lm', '-w'],
                capture_output=True, text=True, timeout=30
            )
        except subprocess.TimeoutExpired:
            details = {"score": line_score, "line_score": line_score, "compiled": False, "error": "Compilation timed out"}

            score = details["score"]

            passed = score >= 0.5

            return (passed, details, score, None)
        if compile_result.returncode != 0:
            details = {"score": line_score + 0.2, "line_score": line_score, "compiled": False, "error": compile_result.stderr[:500]}

            score = details["score"]

            passed = score >= 0.5

            return (passed, details, score, None)
        try:
            run_result = subprocess.run([exe_file], capture_output=True, text=True, timeout=30)
            output = run_result.stdout

            score_match = re.search(r'Score:\s*(\d+)/(\d+)', output)
            if score_match:
                passed = int(score_match.group(1))
                total = int(score_match.group(2))
                code_score = 0.2 + 0.5 * (passed / total) if total > 0 else 0.2
                details = {
                    "score": line_score + code_score,
                    "line_score": line_score,
                    "compiled": True,
                    "passed": passed,
                    "total": total,
                    "output": output
                }

                score = details["score"]

                passed = score >= 0.5

                return (passed, details, score, None)
            details = {"score": line_score + 0.2, "line_score": line_score, "compiled": True, "error": "Could not parse score", "output": output}

            score = details["score"]

            passed = score >= 0.5

            return (passed, details, score, None)
        except subprocess.TimeoutExpired:
            details = {"score": line_score + 0.2, "line_score": line_score, "compiled": True, "error": "Execution timed out"}

            score = details["score"]

            passed = score >= 0.5

            return (passed, details, score, None)
        except Exception as e:
            details = {"score": line_score + 0.2, "line_score": line_score, "compiled": True, "error": str(e)}

            score = details["score"]

            passed = score >= 0.5

            return (passed, details, score, None)


if __name__ == "__main__":
    test_response = Response_structure(answer="test", code="test")
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")
