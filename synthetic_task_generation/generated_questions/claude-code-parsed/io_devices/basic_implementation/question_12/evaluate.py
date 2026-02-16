#!/usr/bin/env python3
import sys
import os

# Add current directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from output_structure import Response_structure

"""
Evaluation script for: Basic Implementation Question 12: Scatter-Gather DMA List
Compiles and runs the student's C code with the test harness.
"""

import subprocess
import tempfile
import re

HEADER_CODE = '''
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdbool.h>
#include <stdint.h>

struct sg_entry {
    uint64_t address;
    uint32_t length;
};

struct scatter_gather_list {
    struct sg_entry *entries;
    int max_entries;
    int entry_count;
};

/* Student's implementation */
'''

TEST_HARNESS = '''
int main() {
struct scatter_gather_list sg;
    int passed = 0;

    sg_init(&sg, 16);

    /* Test 1: Add first entry */
    if (sg_add_entry(&sg, 0x1000, 4096)) {
        printf("Test 1 (add first entry): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (add first entry): FAIL\\n");
    }

    /* Test 2: Add second entry */
    if (sg_add_entry(&sg, 0x3000, 2048)) {
        printf("Test 2 (add second entry): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (add second entry): FAIL\\n");
    }

    /* Test 3: Check entry count */
    if (sg_get_entry_count(&sg) == 2) {
        printf("Test 3 (entry count): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (entry count): FAIL\\n");
    }

    /* Test 4: Check total length */
    if (sg_get_total_length(&sg) == 6144) {
        printf("Test 4 (total length): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (total length): FAIL (got %lu)\\n", (unsigned long)sg_get_total_length(&sg));
    }

    /* Test 5: Add adjacent entry and merge */
    sg_add_entry(&sg, 0x2000, 4096);  /* 0x1000 + 4096 = 0x2000, so adjacent to first */
    int saved = sg_merge_adjacent(&sg);
    if (saved >= 1) {
        printf("Test 5 (merge adjacent): PASS\\n");
        passed++;
    } else {
        printf("Test 5 (merge adjacent): FAIL (saved=%d)\\n", saved);
    }

    /* Test 6: Clear list */
    sg_clear(&sg);
    if (sg_get_entry_count(&sg) == 0) {
        printf("Test 6 (clear): PASS\\n");
        passed++;
    } else {
        printf("Test 6 (clear): FAIL\\n");
    }

    /* Test 7: Max entries limit */
    for (int i = 0; i < 20; i++) {
        sg_add_entry(&sg, i * 0x1000, 100);
    }
    if (sg_get_entry_count(&sg) == 16) {
        printf("Test 7 (max entries): PASS\\n");
        passed++;
    } else {
        printf("Test 7 (max entries): FAIL (count=%d)\\n", sg_get_entry_count(&sg));
    }

    sg_destroy(&sg);

    printf("Score: %d/7\\n", passed);
    return passed == 7 ? 0 : 1;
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
    """Evaluate the student's C code implementation."""
    # Extract the response field
    response_text = response.code

    student_code = extract_c_code(response_text)

    full_code = HEADER_CODE + '\n' + student_code + '\n' + TEST_HARNESS

    with tempfile.TemporaryDirectory() as tmpdir:
        src_file = os.path.join(tmpdir, 'solution.c')
        exe_file = os.path.join(tmpdir, 'solution')

        with open(src_file, 'w') as f:
            f.write(full_code)

        compile_result = subprocess.run(
            ['gcc', '-o', exe_file, src_file, '-lm'],
            capture_output=True,
            text=True,
            timeout=30
        )

        if compile_result.returncode != 0:
            _score = 0.0
            _passed = _score >= 0.5
            _result = {
                "score": 0.0,
                "compiled": False,
                "error": compile_result.stderr
            }
            return (_passed, _result, _score, None)

        try:
            run_result = subprocess.run(
                [exe_file],
                capture_output=True,
                text=True,
                timeout=30
            )
            output = run_result.stdout

            score_match = re.search(r'Score:\s*(\d+)/(\d+)', output)
            if score_match:
                passed = int(score_match.group(1))
                total = int(score_match.group(2))
                _score = passed / total
                _passed = _score >= 0.5
                _result = {
                    "score": passed / total,
                    "passed": passed,
                    "total": total,
                    "compiled": True,
                    "output": output
                }
                return (_passed, _result, _score, None)
            else:
                _score = 0.0
                _passed = _score >= 0.5
                _result = {
                    "score": 0.0,
                    "compiled": True,
                    "error": "Could not parse score from output",
                    "output": output
                }
                return (_passed, _result, _score, None)
        except subprocess.TimeoutExpired:
            _score = 0.0
            _passed = _score >= 0.5
            _result = {
                "score": 0.0,
                "compiled": True,
                "error": "Execution timed out"
            }
            return (_passed, _result, _score, None)
        except Exception as e:
            _score = 0.0
            _passed = _score >= 0.5
            _result = {
                "score": 0.0,
                "compiled": True,
                "error": str(e)
            }
            return (_passed, _result, _score, None)


if __name__ == "__main__":
    test_response = Response_structure(code="test")
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")
