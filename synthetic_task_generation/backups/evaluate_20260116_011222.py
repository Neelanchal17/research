#!/usr/bin/env python3
"""
Evaluation script for: Flash SSD New Feature - Question 12
Compiles and runs the student's C code with the test harness.
"""

import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from output_structure import Response_structure

import subprocess
import tempfile
import os
import re

HEADER_CODE = '''
#include <stdio.h>
#include <stdint.h>
#include <stdbool.h>
#include <stdlib.h>
#include <string.h>

typedef struct {
    char **cache_data;
    int *cache_lba;
    bool *cache_dirty;
    int cache_size;
    int cache_used;
    bool power_loss_detected;
    char **persisted_data;
    int num_pages;
} PowerLossProtection;
'''

TEST_HARNESS = '''
int main() {
    PowerLossProtection plp;
    int passed = 0;
    plp_init(&plp, 16, 1000);

    plp_write(&plp, 0, "data_A");
    plp_write(&plp, 1, "data_B");

    int dirty = plp_get_dirty_count(&plp);
    if (dirty == 2) { printf("Test 1 (dirty tracking): PASS\\n"); passed++; }
    else { printf("Test 1 (dirty tracking): FAIL\\n"); }

    plp_flush(&plp);
    char *r0 = plp_read(&plp, 0);
    if (r0 && strcmp(r0, "data_A") == 0) { printf("Test 2 (flush persist): PASS\\n"); passed++; }
    else { printf("Test 2 (flush persist): FAIL\\n"); }

    plp_init(&plp, 16, 1000);
    plp_write(&plp, 5, "critical");
    plp_simulate_power_loss(&plp);
    int flushed = plp_emergency_flush(&plp);
    char *r5 = plp_read(&plp, 5);

    if (flushed >= 1 && r5 && strcmp(r5, "critical") == 0) {
        printf("Test 3 (power loss recovery): PASS\\n"); passed++;
    } else {
        printf("Test 3 (power loss recovery): FAIL\\n");
    }

    plp_destroy(&plp);
    printf("Score: %d/3\\n", passed);
    return 0;
}
'''

def extract_c_code(response: str) -> str:
    """Extract C code from markdown code blocks or raw text."""
    # Try to find code in ```c ... ``` blocks
    pattern = r'```c\s*(.*?)```'
    matches = re.findall(pattern, response, re.DOTALL)
    if matches:
        return '\n'.join(matches)

    # Try to find code in ``` ... ``` blocks
    pattern = r'```\s*(.*?)```'
    matches = re.findall(pattern, response, re.DOTALL)
    if matches:
        return '\n'.join(matches)

    # Return raw response if no code blocks found
    return response

def evaluate_llm_response(response: Response_structure) -> tuple:
    """Evaluate the student's C code implementation."""
    student_code = extract_c_code(response.code)

    # Combine all code
    full_code = HEADER_CODE + '\n' + student_code + '\n' + TEST_HARNESS

    with tempfile.TemporaryDirectory() as tmpdir:
        src_file = os.path.join(tmpdir, 'solution.c')
        exe_file = os.path.join(tmpdir, 'solution')

        # Write source file
        with open(src_file, 'w') as f:
            f.write(full_code)

        # Compile
        compile_result = subprocess.run(
            ['gcc', '-o', exe_file, src_file, '-lm'],
            capture_output=True,
            text=True,
            timeout=30
        )

        if compile_result.returncode != 0:
            _result = {
                "score": 0.0,
                "compiled": False,
                "error": compile_result.stderr
            }
            _score = _result.get("score", 0.0)
            _passed = _score >= 0.5
            return (_passed, _result, _score, None)

        # Run
        try:
            run_result = subprocess.run(
                [exe_file],
                capture_output=True,
                text=True,
                timeout=30
            )
            output = run_result.stdout

            # Parse score from output
            score_match = re.search(r'Score:\s*(\d+)/(\d+)', output)
            if score_match:
                passed = int(score_match.group(1))
                total = int(score_match.group(2))
                _result = {
                    "score": passed / total,
                    "passed": passed,
                    "total": total,
                    "compiled": True,
                    "output": output
                }
                _score = _result.get("score", 0.0)
                _passed = _score >= 0.5
                return (_passed, _result, _score, None)
            else:
                _result = {
                    "score": 0.0,
                    "compiled": True,
                    "error": "Could not parse score from output",
                    "output": output
                }
                _score = _result.get("score", 0.0)
                _passed = _score >= 0.5
                return (_passed, _result, _score, None)
        except subprocess.TimeoutExpired:
            _result = {
                "score": 0.0,
                "compiled": True,
                "error": "Execution timed out"
            }
            _score = _result.get("score", 0.0)
            _passed = _score >= 0.5
            return (_passed, _result, _score, None)
        except Exception as e:
            _result = {
                "score": 0.0,
                "compiled": True,
                "error": str(e)
            }
            _score = _result.get("score", 0.0)
            _passed = _score >= 0.5
            return (_passed, _result, _score, None)


if __name__ == "__main__":
    # Test with a sample implementation
    test_code = '''
    // Sample implementation placeholder
    '''
    result = evaluate_llm_response(Response_structure(code=test_code))
    print(f"Test result: {result}")
