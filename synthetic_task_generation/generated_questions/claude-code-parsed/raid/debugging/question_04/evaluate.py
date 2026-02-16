#!/usr/bin/env python3
"""
Evaluation script for: struct raid-5 Incorrect Parity struct disk Calculation
Debugging question with line identification and code fix.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from output_structure import Response_structure

import re
import subprocess
import tempfile

BUGGY_CODE = '''
1  #include <stdint.h>
  2  #include <string.h>
  3
  4  #define NUM_DISKS 5
  5  #define BLOCKS_PER_DISK 1000
  6
  7  struct raid5_config {
  8      int num_disks;
  9      int rotation;  /* left-symmetric, left-asymmetric, etc. */
 10  };
 11
 12  /* Get parity disk for a given stripe - left-symmetric layout */
 13  int get_parity_disk(struct raid5_config *cfg, int stripe_num) {
 14      /* Bug: Using modulo of stripe by (num_disks - 1) instead of num_disks */
 15      return stripe_num % (cfg->num_disks - 1);
 16  }
 17
 18  /* Map logical block to physical disk */
 19  int get_data_disk(struct raid5_config *cfg, int logical_block) {
 20      int data_disks = cfg->num_disks - 1;
 21      int stripe = logical_block / data_disks;
 22      int pos_in_stripe = logical_block % data_disks;
 23      int parity_disk = get_parity_disk(cfg, stripe);
 24
 25      /* Data disk: skip parity disk */
 26      if (pos_in_stripe >= parity_disk) {
 27          return pos_in_stripe + 1;
 28      }
 29      return pos_in_stripe;
 30  }
'''

TEST_HARNESS = '''
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdbool.h>
#include <stdint.h>
#define NUM_DISKS 5

struct raid5_config {
    int num_disks;
    int rotation;
};

/* Student's fixed implementation */
__STUDENT_CODE__

int main() {
    struct raid5_config cfg = {NUM_DISKS, 0};
    int passed = 0;

    /* Test 1: Parity rotation covers all 5 disks */
    int parity_on_disk[NUM_DISKS] = {0};
    for (int s = 0; s < NUM_DISKS; s++) {
        int pd = get_parity_disk(&cfg, s);
        parity_on_disk[pd] = 1;
    }
    int all_covered = 1;
    for (int d = 0; d < NUM_DISKS; d++) {
        if (!parity_on_disk[d]) all_covered = 0;
    }
    if (all_covered) {
        printf("Test 1 (parity rotation): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (parity rotation): FAIL\\n");
    }

    /* Test 2: Parity disk 0 for stripe 0 */
    if (get_parity_disk(&cfg, 0) == 0) {
        printf("Test 2 (stripe 0 parity): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (stripe 0 parity): FAIL (got %d)\\n\\n",
               get_parity_disk(&cfg, 0));
    }

    /* Test 3: Parity disk 4 for stripe 4 */
    if (get_parity_disk(&cfg, 4) == 4) {
        printf("Test 3 (stripe 4 parity): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (stripe 4 parity): FAIL (got %d)\\n\\n",
               get_parity_disk(&cfg, 4));
    }

    /* Test 4: Data disk mapping avoids parity */
    int data_disk = get_data_disk(&cfg, 0);
    int parity = get_parity_disk(&cfg, 0);
    if (data_disk != parity && data_disk < NUM_DISKS) {
        printf("Test 4 (data avoids parity): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (data avoids parity): FAIL\\n");
    }

    printf("Score: %d/4\\n", passed);
    return passed == 4 ? 0 : 1;
}
'''

MCQ_ANSWER = "B"

def extract_c_code(response: str) -> str:
    """Extract C code from markdown code blocks."""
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


def check_line_answer(response: str) -> bool:
    """Check if response identifies the correct line."""
    # Look for line number mentions
    if re.search(r'line\s*' + MCQ_ANSWER, response.lower()):
        return True
    if re.search(r'\b' + MCQ_ANSWER + r'\b', response):
        return True
    return False

def check_mcq_answer(response: str) -> float:
    """Check if MCQ answer is correct."""
    response_upper = response.strip().upper()
    if response_upper.startswith('B') or response_upper == 'B':
        return 0.3
    return 0.0

def evaluate_llm_response(response: Response_structure) -> tuple:
    response_str = response.answer

    results = {"line_correct": False, "code_score": 0.0}

    # Check line identification (50% weight)
    mcq_score = check_mcq_answer(response.answer)
    results["line_correct"] = mcq_score > 0

    # Check code implementation (50% weight)
    student_code = extract_c_code(response.code)
    if not student_code.strip():
        line_score = mcq_score
        _result = {"score": line_score, "line_correct": results["line_correct"], "compiled": False, "error": "No code found"}

        _score = _result["score"]

        _passed = _score >= 0.5

        return (_passed, _result, _score, None)
    full_code = TEST_HARNESS.replace('__STUDENT_CODE__', student_code)

    with tempfile.TemporaryDirectory() as tmpdir:
        src_file = os.path.join(tmpdir, 'solution.c')
        exe_file = os.path.join(tmpdir, 'solution')

        with open(src_file, 'w') as f:
            f.write(full_code)

        try:
            compile_result = subprocess.run(
                ['gcc', '-o', exe_file, src_file, '-lm'],
                capture_output=True, text=True, timeout=30
            )
        except subprocess.TimeoutExpired:
            line_score = mcq_score
            _result = {"score": line_score, "line_correct": results["line_correct"], "compiled": False, "error": "Compilation timed out"}

            _score = _result["score"]

            _passed = _score >= 0.5

            return (_passed, _result, _score, None)
        if compile_result.returncode != 0:
            line_score = mcq_score
            _result = {"score": line_score, "line_correct": results["line_correct"], "compiled": False, "error": compile_result.stderr}

            _score = _result["score"]

            _passed = _score >= 0.5

            return (_passed, _result, _score, None)
        try:
            run_result = subprocess.run([exe_file], capture_output=True, text=True, timeout=30)
            output = run_result.stdout
            score_match = re.search(r'Score:\s*(\d+)/(\d+)', output)
            if score_match:
                passed = int(score_match.group(1))
                total = int(score_match.group(2))
                code_score = passed / total
                # Combined: line worth 0.5, code worth 0.5
                final_score = mcq_score + (0.7 * code_score)
                _result = {"score": final_score, "line_correct": results["line_correct"], "code_passed": passed, "code_total": total, "compiled": True, "output": output}

                _score = _result["score"]

                _passed = _score >= 0.5

                return (_passed, _result, _score, None)
            line_score = mcq_score
            _result = {"score": line_score, "line_correct": results["line_correct"], "compiled": True, "error": "Could not parse score", "output": output}

            _score = _result["score"]

            _passed = _score >= 0.5

            return (_passed, _result, _score, None)
        except subprocess.TimeoutExpired:
            line_score = mcq_score
            _result = {"score": line_score, "line_correct": results["line_correct"], "compiled": True, "error": "Execution timed out"}

            _score = _result["score"]

            _passed = _score >= 0.5

            return (_passed, _result, _score, None)
        except Exception as e:
            line_score = mcq_score
            _result = {"score": line_score, "line_correct": results["line_correct"], "compiled": True, "error": str(e)}

            _score = _result["score"]

            _passed = _score >= 0.5

            return (_passed, _result, _score, None)


if __name__ == "__main__":
    test_response = Response_structure(
        answer="46",
        code='''
13  int get_parity_disk(struct raid5_config *cfg, int stripe_num) {
 14      /* Correct: Parity rotates across ALL disks */
 15      return stripe_num % cfg->num_disks;
 16  }
'''
    )
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")
