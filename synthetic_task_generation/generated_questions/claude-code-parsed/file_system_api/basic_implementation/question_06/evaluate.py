#!/usr/bin/env python3
"""
Evaluation script - transformed for test_eval_unified.py
Correctness testing only (no performance testing).
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from output_structure import Response_structure

import re
import subprocess
import tempfile

TEST_HARNESS_CORRECTNESS = """
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdbool.h>
#include <stdint.h>

#define PERM_READ    4
#define PERM_WRITE   2
#define PERM_EXEC    1

#define F_OK  0
#define R_OK  4
#define W_OK  2
#define X_OK  1

typedef struct {
    uint32_t mode;
    uint32_t uid;
    uint32_t gid;
} file_perms_t;

typedef struct {
    uint32_t uid;
    uint32_t gid;
    uint32_t *groups;
    int ngroups;
} user_creds_t;

__STUDENT_CODE__

int main() {
    int passed = 0;
    uint32_t supp_groups[] = {100, 200};

    file_perms_t file = {0755, 1000, 100};  /* rwxr-xr-x, owner=1000, group=100 */
    user_creds_t owner = {1000, 100, NULL, 0};
    user_creds_t group_member = {2000, 100, NULL, 0};
    user_creds_t other = {3000, 300, NULL, 0};
    user_creds_t supp_group = {4000, 400, supp_groups, 2};

    /* Test 1: Owner has full access */
    if (check_access(&file, &owner, R_OK | W_OK | X_OK) == 0) {
        printf("Test 1 (owner access): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (owner access): FAIL\\n");
    }

    /* Test 2: Group member has r-x */
    if (check_access(&file, &group_member, R_OK | X_OK) == 0 &&
        check_access(&file, &group_member, W_OK) == -1) {
        printf("Test 2 (group access): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (group access): FAIL\\n");
    }

    /* Test 3: Other has r-x */
    if (check_access(&file, &other, R_OK | X_OK) == 0 &&
        check_access(&file, &other, W_OK) == -1) {
        printf("Test 3 (other access): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (other access): FAIL\\n");
    }

    /* Test 4: Permission extraction */
    if (get_owner_perms(0755) == 7 && get_group_perms(0755) == 5 && get_other_perms(0755) == 5) {
        printf("Test 4 (permission extraction): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (permission extraction): FAIL\\n");
    }

    /* Test 5: Ownership check */
    if (is_owner(&file, &owner) && !is_owner(&file, &other)) {
        printf("Test 5 (ownership check): PASS\\n");
        passed++;
    } else {
        printf("Test 5 (ownership check): FAIL\\n");
    }

    /* Test 6: Group membership with supplementary groups */
    if (is_in_group(&file, &supp_group)) {
        printf("Test 6 (supplementary groups): PASS\\n");
        passed++;
    } else {
        printf("Test 6 (supplementary groups): FAIL\\n");
    }

    /* Test 7: File with no permissions for others (mode 0770) */
    file_perms_t restricted = {0770, 1000, 100};
    if (check_access(&restricted, &other, R_OK) == -1) {
        printf("Test 7 (no other perms): PASS\\n");
        passed++;
    } else {
        printf("Test 7 (no other perms): FAIL\\n");
    }

    printf("Score: %d/7\\n", passed);
    return passed == 7 ? 0 : 1;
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


def compile_and_run(code: str, harness: str, timeout: int = 30) -> tuple:
    """Compile and run C code with given harness. Returns (success, output, error)."""
    full_code = harness.replace("__STUDENT_CODE__", code)

    with tempfile.TemporaryDirectory() as tmpdir:
        src_file = os.path.join(tmpdir, 'solution.c')
        exe_file = os.path.join(tmpdir, 'solution')

        with open(src_file, 'w') as f:
            f.write(full_code)

        try:
            compile_result = subprocess.run(
                ['gcc', '-O2', '-o', exe_file, src_file, '-lm', '-w'],
                capture_output=True, text=True, timeout=30
            )
        except subprocess.TimeoutExpired:
            return (False, "", "Compilation timed out")

        if compile_result.returncode != 0:
            return (False, "", f"Compilation failed: {compile_result.stderr[:500]}")

        try:
            run_result = subprocess.run(
                [exe_file],
                capture_output=True,
                text=True,
                timeout=timeout
            )
            return (True, run_result.stdout, "")
        except subprocess.TimeoutExpired:
            return (False, "", "Execution timed out")
        except Exception as e:
            return (False, "", str(e))


def evaluate_llm_response(response: Response_structure) -> tuple:
    """Evaluate the response and return a tuple (passed, details, score, None).

    Scoring: 100% correctness (tests passed / total tests).
    """
    import traceback

    try:
        response_str = response.code
        student_code = extract_c_code(response_str)

        if not student_code.strip():
            details = {"score": 0.0, "compiled": False, "error": "No code found in response"}
            return (False, details, 0.0, None)

        # Run correctness tests
        success, output, error = compile_and_run(student_code, TEST_HARNESS_CORRECTNESS)

        if not success:
            details = {"score": 0.0, "compiled": False, "error": error}
            return (False, details, 0.0, None)

        score_match = re.search(r'Score:\s*(\d+)/(\d+)', output)
        if not score_match:
            details = {
                "score": 0.0,
                "compiled": True,
                "error": "Could not parse score from output",
                "output": output
            }
            return (False, details, 0.0, None)

        tests_passed = int(score_match.group(1))
        total = int(score_match.group(2))
        correctness_score = tests_passed / total if total > 0 else 0.0

        test_results = parse_test_results(output)

        # Final score is just the correctness score
        final_score = correctness_score

        details = {
            "score": final_score,
            "compiled": True,
            "correctness_score": correctness_score,
            "tests_passed": tests_passed,
            "total": total,
            "passed_tests": test_results["passed_tests"],
            "failed_tests": test_results["failed_tests"],
            "output": output
        }

        passed = final_score >= 0.5
        return (passed, details, final_score, None)

    except Exception as e:
        details = {
            "score": 0.0,
            "compiled": False,
            "error": f"Python evaluation error: {str(e)}",
            "traceback": traceback.format_exc()
        }
        return (False, details, 0.0, None)


if __name__ == "__main__":
    from output_structure import Response_structure
    # Simple test
    test_response = Response_structure(code="// test code")
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")
    print(f"Score: {result[2]}")
