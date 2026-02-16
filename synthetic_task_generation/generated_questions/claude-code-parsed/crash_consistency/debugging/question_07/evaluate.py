#!/usr/bin/env python3
"""
Evaluation script for: FSCK Bitmap Inconsistency
"""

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
#include <stdbool.h>

#define MAX_BLOCKS 256

struct bitmap_fixer {
bool bitmap[MAX_BLOCKS];
    bool referenced[MAX_BLOCKS];
    int ref_inode[MAX_BLOCKS];
};
'''

TEST_HARNESS = '''
int main() {
    int passed = 0, total = 4;

    printf("Test 1: Find space leak... ");
    {
        struct bitmap_fixer f;
        fixer_init(&f);
        fixer_set_bitmap(&f, 100, false);
        fixer_add_reference(&f, 100, 15);
        int leaks[10];
        if (fixer_find_leaks(&f, leaks, 10) == 1 && leaks[0] == 100) { printf("PASS\\n"); passed++; }
        else printf("FAIL\\n");
    }

    printf("Test 2: Find orphan... ");
    {
        struct bitmap_fixer f;
        fixer_init(&f);
        fixer_set_bitmap(&f, 200, true);
        int orphans[10];
        if (fixer_find_orphans(&f, orphans, 10) == 1 && orphans[0] == 200) { printf("PASS\\n"); passed++; }
        else printf("FAIL\\n");
    }

    printf("Test 3: Fix leak (set allocated)... ");
    {
        struct bitmap_fixer f;
        fixer_init(&f);
        fixer_set_bitmap(&f, 100, false);
        fixer_add_reference(&f, 100, 5);
        fixer_fix_all(&f);
        if (f.bitmap[100] == true) { printf("PASS\\n"); passed++; }
        else printf("FAIL\\n");
    }

    printf("Test 4: Fix orphan (set free)... ");
    {
        struct bitmap_fixer f;
        fixer_init(&f);
        fixer_set_bitmap(&f, 200, true);
        fixer_fix_all(&f);
        if (f.bitmap[200] == false) { printf("PASS\\n"); passed++; }
        else printf("FAIL\\n");
    }

    printf("\\nScore: %d/%d\\n", passed, total);
    return 0;
}
'''

MCQ_ANSWERS = ["B", "A"]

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
    
    results = {"mcq_score": 0.0, "code_score": 0.0}

    results["mcq_score"] = check_mcq_answer(response.answer)

    student_code = extract_c_code(response.code)
    if not student_code.strip():
        _score = results["mcq_score"]
        _passed = _score >= 0.5
        return (_passed, {"score": results["mcq_score"], "mcq_score": results["mcq_score"], "compiled": False, "error": "No code found"}, _score, None)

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
            _score = results["mcq_score"]
            _passed = _score >= 0.5
            return (_passed, {"score": results["mcq_score"], "mcq_score": results["mcq_score"], "compiled": False, "error": compile_result.stderr}, _score, None)

        try:
            run_result = subprocess.run([exe_file], capture_output=True, text=True, timeout=30)
            output = run_result.stdout
            score_match = re.search(r'Score:\s*(\d+)/(\d+)', output)
            if score_match:
                passed = int(score_match.group(1))
                total = int(score_match.group(2))
                code_score = passed / total
                final_score = (results["mcq_score"]) + (0.7 * code_score)
                _score = final_score
                _passed = _score >= 0.5
                return (_passed, {"score": final_score, "mcq_score": results["mcq_score"], "code_passed": passed, "code_total": total, "compiled": True, "output": output}, _score, None)
            _score = results["mcq_score"]
            _passed = _score >= 0.5
            return (_passed, {"score": results["mcq_score"], "mcq_score": results["mcq_score"], "compiled": True, "error": "Could not parse score", "output": output}, _score, None)
        except subprocess.TimeoutExpired:
            _score = results["mcq_score"]
            _passed = _score >= 0.5
            return (_passed, {"score": results["mcq_score"], "mcq_score": results["mcq_score"], "compiled": True, "error": "Execution timed out"}, _score, None)
        except Exception as e:
            _score = results["mcq_score"]
            _passed = _score >= 0.5
            return (_passed, {"score": results["mcq_score"], "mcq_score": results["mcq_score"], "compiled": True, "error": str(e)}, _score, None)


if __name__ == "__main__":
    test_response = "B, A"
    result = evaluate(test_response)
    print(f"Test result: {result}")
