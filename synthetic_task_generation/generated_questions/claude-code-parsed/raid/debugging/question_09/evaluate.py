#!/usr/bin/env python3
"""
Evaluation script for: struct raid Stripe Alignment Bug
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
  4  #define NUM_DISKS 4
  5  #define STRIPE_SIZE 4096
  6  #define STRIPE_WIDTH (NUM_DISKS * STRIPE_SIZE)
  7
  8  struct raid_io {
  9      uint64_t offset;
 10      size_t length;
 11      int first_stripe;
 12      int last_stripe;
 13      int num_stripes;
 14  };
 15
 16  /* Calculate which stripes an I/O touches */
 17  int calculate_stripe_range(uint64_t offset, size_t length,
 18                             struct raid_io *io) {
 19      io->offset = offset;
 20      io->length = length;
 21
 22      /* Bug: Using wrong divisor - should be STRIPE_SIZE, not STRIPE_WIDTH */
 23      io->first_stripe = offset / STRIPE_WIDTH;
 24      io->last_stripe = (offset + length) / STRIPE_WIDTH;
 25
 26      /* Bug: Off-by-one when length is exactly aligned */
 27      io->num_stripes = io->last_stripe - io->first_stripe + 1;
 28
 29      return io->num_stripes;
 30  }
 31
 32  /* Check if I/O is stripe-aligned */
 33  int is_stripe_aligned(uint64_t offset, size_t length) {
 34      return (offset % STRIPE_SIZE == 0) && (length % STRIPE_SIZE == 0);
 35  }
'''

TEST_HARNESS = '''
#include <stdio.h>
#include <stdint.h>
#include <string.h>

#define NUM_DISKS 4
#define STRIPE_SIZE 4096
#define STRIPE_WIDTH (NUM_DISKS * STRIPE_SIZE)

struct raid_io {
    uint64_t offset;
    size_t length;
    int first_stripe;
    int last_stripe;
    int num_stripes;
};

/* Student's fixed implementation */
__STUDENT_CODE__

int main() {
    struct raid_io io;
    int passed = 0;

    /* Test 1: Single aligned stripe */
    calculate_stripe_range(0, STRIPE_SIZE, &io);
    if (io.first_stripe == 0 && io.last_stripe == 0 && io.num_stripes == 1) {
        printf("Test 1 (single stripe): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (single stripe): FAIL (first=%d, last=%d, num=%d)\\n\\n",
               io.first_stripe, io.last_stripe, io.num_stripes);
    }

    /* Test 2: I/O spanning two stripes */
    calculate_stripe_range(STRIPE_SIZE - 100, 200, &io);
    if (io.num_stripes == 2) {
        printf("Test 2 (two stripes): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (two stripes): FAIL (num=%d)\\n\\n", io.num_stripes);
    }

    /* Test 3: I/O starting at second stripe */
    calculate_stripe_range(STRIPE_SIZE, STRIPE_SIZE, &io);
    if (io.first_stripe == 1 && io.last_stripe == 1 && io.num_stripes == 1) {
        printf("Test 3 (second stripe): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (second stripe): FAIL (first=%d, last=%d)\\n\\n",
               io.first_stripe, io.last_stripe);
    }

    /* Test 4: Large I/O spanning 4 stripes */
    calculate_stripe_range(0, 4 * STRIPE_SIZE, &io);
    if (io.num_stripes == 4) {
        printf("Test 4 (four stripes): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (four stripes): FAIL (num=%d)\\n\\n", io.num_stripes);
    }

    /* Test 5: Alignment check */
    if (is_stripe_aligned(0, STRIPE_SIZE) &&
        is_stripe_aligned(STRIPE_SIZE, STRIPE_SIZE) &&
        !is_stripe_aligned(100, STRIPE_SIZE) &&
        !is_stripe_aligned(0, 100)) {
        printf("Test 5 (alignment check): PASS\\n");
        passed++;
    } else {
        printf("Test 5 (alignment check): FAIL\\n");
    }

    printf("Score: %d/5\\n", passed);
    return passed == 5 ? 0 : 1;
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
        answer="B",
        code='''
22      /* Fixed: Use STRIPE_SIZE for individual stripe boundaries */
 23      io->first_stripe = offset / STRIPE_SIZE;
 24      uint64_t end_offset = offset + length;
 25      io->last_stripe = (end_offset > 0) ? (end_offset - 1) / STRIPE_SIZE : 0;
 26
 27      io->num_stripes = io->last_stripe - io->first_stripe + 1;
'''
    )
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")
