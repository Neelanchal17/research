#!/usr/bin/env python3
"""
Evaluation script for: Unknown
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import subprocess
import tempfile
import re

from output_structure import Response_structure


HEADER_CODE = '''
#include <stdio.h>
#include <stdint.h>
struct disk_geometry {
int heads_per_cylinder; int sectors_per_track; };
'''

TEST_HARNESS = '''
int main() {
    struct disk_geometry g = {16, 63}; int passed = 0;
    uint32_t lba = chs_to_lba(&g, 0, 0, 1);
    if (lba == 0) { printf("Test 1 PASS\\n"); passed++; } else { printf("Test 1 FAIL lba=%u\\n", lba); }
    lba = chs_to_lba(&g, 0, 0, 63);
    if (lba == 62) { printf("Test 2 PASS\\n"); passed++; } else { printf("Test 2 FAIL lba=%u\\n", lba); }
    int c, h, s;
    lba_to_chs(&g, 0, &c, &h, &s);
    if (c == 0 && h == 0 && s == 1) { printf("Test 3 PASS\\n"); passed++; } else { printf("Test 3 FAIL c=%d h=%d s=%d\\n", c, h, s); }
    lba_to_chs(&g, 63, &c, &h, &s);
    if (c == 0 && h == 1 && s == 1) { printf("Test 4 PASS\\n"); passed++; } else { printf("Test 4 FAIL\\n"); }
    printf("Score: %d/4\\n", passed);
    return passed == 4 ? 0 : 1;
}

'''


def extract_c_code(response: str) -> str:
    """Extract C code from response, handling markdown code blocks."""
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
    """Evaluate the LLM response and return (passed, details, score, None)."""
    results = {"mcq_correct": False, "code_score": 0.0}
    
    # Check MCQ answer
    results["mcq_correct"] = check_mcq_answer(response.answer)
    
    # Extract code from code field
    student_code = extract_c_code(response.code)
    if not student_code.strip():
        score = 0.3 if results["mcq_correct"] else 0.0
        return (score >= 0.5, {"score": score, "mcq_correct": results["mcq_correct"], "compiled": False, "error": "No code found"}, score, None)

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
            score = 0.3 if results["mcq_correct"] else 0.0
            return (score >= 0.5, {"score": score, "mcq_correct": results["mcq_correct"], "compiled": False, "error": compile_result.stderr}, score, None)

        try:
            run_result = subprocess.run([exe_file], capture_output=True, text=True, timeout=30)
            output = run_result.stdout
            score_match = re.search(r'Score:\s*(\d+)/(\d+)', output)
            if score_match:
                passed_tests = int(score_match.group(1))
                total_tests = int(score_match.group(2))
                code_score = passed_tests / total_tests
                # MCQ: 30%, Compilation: 20%, Tests: 50%
                final_score = (0.3 if results["mcq_correct"] else 0.0) + 0.2 + (0.5 * code_score)
                return (final_score >= 0.5, {"score": final_score, "mcq_correct": results["mcq_correct"], "code_passed": passed_tests, "code_total": total_tests, "compiled": True, "output": output}, final_score, None)
            score = 0.5 if results["mcq_correct"] else 0.2
            return (score >= 0.5, {"score": score, "mcq_correct": results["mcq_correct"], "compiled": True, "error": "Could not parse score", "output": output}, score, None)
        except subprocess.TimeoutExpired:
            score = 0.3 if results["mcq_correct"] else 0.0
            return (score >= 0.5, {"score": score, "mcq_correct": results["mcq_correct"], "compiled": True, "error": "Execution timed out"}, score, None)
        except Exception as e:
            score = 0.3 if results["mcq_correct"] else 0.0
            return (score >= 0.5, {"score": score, "mcq_correct": results["mcq_correct"], "compiled": True, "error": str(e)}, score, None)


if __name__ == "__main__":
    test_response = Response_structure(
        answer="B",
        code='''
uint32_t chs_to_lba(struct disk_geometry *g, int cyl, int head, int sector) {
    uint32_t lba = (cyl * g->heads_per_cylinder + head) * g->sectors_per_track + (sector - 1);
    return lba;
}

void lba_to_chs(struct disk_geometry *g, uint32_t lba, int *cyl, int *head, int *sector) {
    int spc = g->heads_per_cylinder * g->sectors_per_track;
    *cyl = lba / spc;
    int rem = lba % spc;
    *head = rem / g->sectors_per_track;
    *sector = (rem % g->sectors_per_track) + 1;
}
'''
    )
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")
