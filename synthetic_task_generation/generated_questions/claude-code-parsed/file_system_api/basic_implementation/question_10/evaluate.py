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


/* Kernel-style types */
typedef uint8_t u8;
typedef uint16_t u16;
typedef uint32_t u32;
typedef uint64_t u64;
typedef int8_t s8;
typedef int16_t s16;
typedef int32_t s32;
typedef int64_t s64;
#define MAX_PATH 4096
#define MAX_SYMLINKS 100
#define MAX_SYMLINK_DEPTH 40

typedef struct {
    char link_path[MAX_PATH];
    char target_path[MAX_PATH];
    bool in_use;
} symlink_entry_t;

typedef struct {
    symlink_entry_t links[MAX_SYMLINKS];
    int count;
} symlink_table_t;

__STUDENT_CODE__

int main() {
    int passed = 0;
    symlink_table_t table;
    char resolved[MAX_PATH];

    /* Test 1: Create symlink */
    symlink_init(&table);
    int ret = symlink_create(&table, "/link1", "/target1");
    if (ret == 0 && is_symlink(&table, "/link1")) {
        printf("Test 1 (create symlink): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (create symlink): FAIL\\n");
    }

    /* Test 2: Read symlink target */
    const char *target = symlink_read(&table, "/link1");
    if (target != NULL && strcmp(target, "/target1") == 0) {
        printf("Test 2 (read symlink): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (read symlink): FAIL\\n");
    }

    /* Test 3: Resolve simple symlink */
    ret = symlink_resolve(&table, "/link1", resolved, sizeof(resolved));
    if (ret == 0 && strcmp(resolved, "/target1") == 0) {
        printf("Test 3 (resolve simple): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (resolve simple): FAIL (resolved=%s)\\n", resolved);
    }

    /* Test 4: Chain of symlinks */
    symlink_create(&table, "/link2", "/link1");
    ret = symlink_resolve(&table, "/link2", resolved, sizeof(resolved));
    if (ret == 0 && strcmp(resolved, "/target1") == 0) {
        printf("Test 4 (resolve chain): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (resolve chain): FAIL\\n");
    }

    /* Test 5: Detect loop */
    symlink_create(&table, "/loopA", "/loopB");
    symlink_create(&table, "/loopB", "/loopA");
    ret = symlink_resolve(&table, "/loopA", resolved, sizeof(resolved));
    if (ret  < 0) {
        printf("Test 5 (detect loop): PASS\\n");
        passed++;
    } else {
        printf("Test 5 (detect loop): FAIL\\n");
    }

    /* Test 6: Non-symlink path unchanged */
    ret = symlink_resolve(&table, "/regular/file", resolved, sizeof(resolved));
    if (ret == 0 && strcmp(resolved, "/regular/file") == 0) {
        printf("Test 6 (non-symlink): PASS\\n");
        passed++;
    } else {
        printf("Test 6 (non-symlink): FAIL\\n");
    }

    /* Test 7: Remove symlink */
    ret = symlink_remove(&table, "/link1");
    if (ret == 0 && !is_symlink(&table, "/link1")) {
        printf("Test 7 (remove symlink): PASS\\n");
        passed++;
    } else {
        printf("Test 7 (remove symlink): FAIL\\n");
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
