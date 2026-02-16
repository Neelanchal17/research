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

TEST_HARNESS = """
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdbool.h>
#include <stdint.h>

#define S_IFREG  0100000
#define S_IFDIR  0040000
#define S_IFLNK  0120000

__STUDENT_CODE__

int main() {
    int passed = 0;
    char str[16];

    /* Test 1: Mode to string - regular file */
    mode_to_string(S_IFREG | 0755, str);
    if (strcmp(str, "-rwxr-xr-x") == 0) {
        printf("Test 1 (mode to string file): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (mode to string file): FAIL (got: %s)\\n", str);
    }

    /* Test 2: Mode to string - directory */
    mode_to_string(S_IFDIR | 0750, str);
    if (strcmp(str, "drwxr-x---") == 0) {
        printf("Test 2 (mode to string dir): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (mode to string dir): FAIL (got: %s)\\n", str);
    }

    /* Test 3: String to mode */
    int mode = string_to_mode("-rw-r--r--");
    if (mode == (S_IFREG | 0644)) {
        printf("Test 3 (string to mode): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (string to mode): FAIL (got: %o)\\n", mode);
    }

    /* Test 4: Octal to mode */
    mode = octal_to_mode("755");
    if (mode == 0755) {
        printf("Test 4 (octal to mode): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (octal to mode): FAIL\\n");
    }

    /* Test 5: Mode to octal */
    mode_to_octal(0644, str, sizeof(str));
    if (strcmp(str, "644") == 0) {
        printf("Test 5 (mode to octal): PASS\\n");
        passed++;
    } else {
        printf("Test 5 (mode to octal): FAIL (got: %s)\\n", str);
    }

    /* Test 6: Apply chmod u+x */
    uint32_t new_mode = apply_chmod(0644, "u+x");
    if (new_mode == 0744) {
        printf("Test 6 (chmod u+x): PASS\\n");
        passed++;
    } else {
        printf("Test 6 (chmod u+x): FAIL (got: %o)\\n", new_mode);
    }

    /* Test 7: Apply chmod go-rwx */
    new_mode = apply_chmod(0777, "go-rwx");
    if (new_mode == 0700) {
        printf("Test 7 (chmod go-rwx): PASS\\n");
        passed++;
    } else {
        printf("Test 7 (chmod go-rwx): FAIL (got: %o)\\n", new_mode);
    }

    printf("Score: %d/7\\n", passed);
    return passed == 7 ? 0 : 1;
}
"""

def extract_c_code(response: str) -> str:
    """Extract C code from response."""
    # Try to find code in ```c blocks
    pattern = r'```c\s*(.*?)```'
    matches = re.findall(pattern, response, re.DOTALL)
    if matches:
        return '\n'.join(matches)
    # Try generic code blocks
    pattern = r'```\s*(.*?)```'
    matches = re.findall(pattern, response, re.DOTALL)
    if matches:
        return '\n'.join(matches)
    # Return raw response as fallback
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
    """Evaluate the response and return a tuple (passed, details, score, None)."""
    response_str = response.code

    student_code = extract_c_code(response_str)

    if not student_code.strip():
        details = {"score": 0.0, "compiled": False, "error": "No code found in response_str"}

        score = details["score"]

        passed = score >= 0.5

        return (passed, details, score, None)
    # Replace placeholder with student code
    full_code = TEST_HARNESS.replace("__STUDENT_CODE__", student_code)

    with tempfile.TemporaryDirectory() as tmpdir:
        src_file = os.path.join(tmpdir, 'solution.c')
        exe_file = os.path.join(tmpdir, 'solution')

        with open(src_file, 'w') as f:
            f.write(full_code)

        # Compile
        try:
            compile_result = subprocess.run(
                ['gcc', '-o', exe_file, src_file, '-lm', '-w'],
                capture_output=True, text=True, timeout=30
            )
        except subprocess.TimeoutExpired:
            details = {"score": 0.0, "compiled": False, "error": "Compilation timed out"}

            score = details["score"]

            passed = score >= 0.5

            return (passed, details, score, None)
        if compile_result.returncode != 0:
            details = {
                "score": 0.0,
                "compiled": False,
                "error": compile_result.stderr[:500]
            }

            score = details["score"]

            passed = score >= 0.5

            return (passed, details, score, None)
        # Run
        try:
            run_result = subprocess.run(
                [exe_file],
                capture_output=True,
                text=True,
                timeout=30
            )
            output = run_result.stdout

            # Parse score
            score_match = re.search(r'Score:\s*(\d+)/(\d+)', output)
            if score_match:

                passed_count = int(score_match.group(1))

                total = int(score_match.group(2))

                score = passed_count / total if total > 0 else 0.0

                test_results = parse_test_results(output)

                details = {

                    "score": score,

                    "compiled": True,

                    "tests_passed": passed_count,

                    "tests_total": total,

                    "passed_tests": test_results["passed_tests"],

                    "failed_tests": test_results["failed_tests"],

                    "output": output

                }

                score = details["score"]

                passed = score >= 0.5

                return (passed, details, score, None)
            else:
                details = {
                    "score": 0.0,
                    "compiled": True,
                    "error": "Could not parse score from output",
                    "output": output
                }

                score = details["score"]

                passed = score >= 0.5

                return (passed, details, score, None)
        except subprocess.TimeoutExpired:
            details = {"score": 0.0, "compiled": True, "error": "Execution timed out"}

            score = details["score"]

            passed = score >= 0.5

            return (passed, details, score, None)
        except Exception as e:
            details = {"score": 0.0, "compiled": True, "error": str(e)}

            score = details["score"]

            passed = score >= 0.5

            return (passed, details, score, None)


if __name__ == "__main__":
    test_response = Response_structure(code="test")
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")
