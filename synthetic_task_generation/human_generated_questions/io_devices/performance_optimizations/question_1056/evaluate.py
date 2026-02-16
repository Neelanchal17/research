#!/usr/bin/env python3
"""Evaluation script for: I/O Request Merging"""

import subprocess
import tempfile
import re
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from output_structure import Response_structure


HEADER_CODE = '''
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>

typedef struct {
    uint64_t sector;
    uint32_t count;
    void *data;
} io_request_t;
'''

TEST_HARNESS = '''
int main() {
    int passed = 0, total = 4;

    printf("Test 1: Adjacent requests can merge... ");
    {
        io_request_t r1 = {100, 8, NULL};
        io_request_t r2 = {108, 8, NULL};  /* Starts right after r1 */
        if (try_merge(&r1, &r2) == 1) {
            printf("PASS\\n"); passed++;
        } else {
            printf("FAIL\\n");
        }
    }

    printf("Test 2: Non-adjacent requests cannot merge... ");
    {
        io_request_t r1 = {100, 8, NULL};
        io_request_t r2 = {200, 8, NULL};  /* Gap */
        if (try_merge(&r1, &r2) == 0) {
            printf("PASS\\n"); passed++;
        } else {
            printf("FAIL\\n");
        }
    }

    printf("Test 3: Merge combines sectors... ");
    {
        io_request_t r1 = {100, 8, NULL};
        io_request_t r2 = {108, 4, NULL};
        merge_requests(&r1, &r2);
        if (r1.sector == 100 && r1.count == 12) {
            printf("PASS\\n"); passed++;
        } else {
            printf("FAIL (sector=%lu, count=%u)\\n", r1.sector, r1.count);
        }
    }

    printf("Test 4: Cannot merge overlapping requests... ");
    {
        io_request_t r1 = {100, 10, NULL};
        io_request_t r2 = {105, 8, NULL};  /* Overlaps */
        if (try_merge(&r1, &r2) == 0) {
            printf("PASS\\n"); passed++;
        } else {
            printf("FAIL\\n");
        }
    }

    printf("\\nScore: %d/%d\\n", passed, total);
    return 0;
}
'''


def extract_c_code(response: str) -> str:
    pattern = r'```c\s*(.*?)```'
    matches = re.findall(pattern, response, re.DOTALL)
    if matches:
        return '\n'.join(matches)
    pattern = r'```\s*(.*?)```'
    matches = re.findall(pattern, response, re.DOTALL)
    if matches:
        return '\n'.join(matches)
    return response

def evaluate_llm_response(response: Response_structure):
    student_code = extract_c_code(response.code)
    if not student_code.strip():
        return (False, {"score": 0.0, "compiled": False, "error": "No code found"}, 0.0, None)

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
            return (False, {"score": 0.0, "compiled": False, "error": compile_result.stderr}, 0.0, None)

        try:
            run_result = subprocess.run([exe_file], capture_output=True, text=True, timeout=30)
            output = run_result.stdout
            score_match = re.search(r'Score:\s*(\d+)/(\d+)', output)
            if score_match:
                p = int(score_match.group(1))
                t = int(score_match.group(2))
                score = p / t
                return (score >= 0.5, {"score": score, "passed": p, "total": t, "compiled": True, "output": output}, score, None)
            return (False, {"score": 0.0, "compiled": True, "error": "Could not parse score", "output": output}, 0.0, None)
        except subprocess.TimeoutExpired:
            return (False, {"score": 0.0, "compiled": True, "error": "Execution timed out"}, 0.0, None)
        except Exception as e:
            return (False, {"score": 0.0, "compiled": True, "error": str(e)}, 0.0, None)