#!/usr/bin/env python3
"""
Evaluation script for: struct raid-5 Parity Calculation Bug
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
  4  #define BLOCK_SIZE 4096
  5  #define NUM_DATA_DISKS 3
  6
  7  struct raid5_stripe {
  8      uint8_t data[NUM_DATA_DISKS][BLOCK_SIZE];
  9      uint8_t parity[BLOCK_SIZE];
 10  };
 11
 12  /* XOR two blocks */
 13  void xor_blocks(uint8_t *dst, uint8_t *src, size_t size) {
 14      for (size_t i = 0; i < size; i++) {
 15          dst[i] ^= src[i];
 16      }
 17  }
 18
 19  /* Update parity when a single data block changes */
 20  void update_parity_on_write(struct raid5_stripe *stripe,
 21                              int disk_num, uint8_t *new_data) {
 22      /* Read-Modify-Write for parity update:
 23       * new_parity = old_parity XOR old_data XOR new_data
 24       */
 25      xor_blocks(stripe->parity, stripe->data[disk_num], BLOCK_SIZE);
 26      
 27      /* Update the data block */
 28      memcpy(stripe->data[disk_num], new_data, BLOCK_SIZE);
 29      
 30      /* Bug: forgot to XOR with new_data! */
 31  }
 32
 33  /* Compute full parity from all data blocks */
 34  void compute_full_parity(struct raid5_stripe *stripe) {
 35      memset(stripe->parity, 0, BLOCK_SIZE);
 36      for (int i = 0; i < NUM_DATA_DISKS; i++) {
 37          xor_blocks(stripe->parity, stripe->data[i], BLOCK_SIZE);
 38      }
 39  }
'''

TEST_HARNESS = '''
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdbool.h>
#include <stdint.h>
#define BLOCK_SIZE 4
#define NUM_DATA_DISKS 3

struct raid5_stripe {
    uint8_t data[NUM_DATA_DISKS][BLOCK_SIZE];
    uint8_t parity[BLOCK_SIZE];
};

void xor_blocks(uint8_t *dst, uint8_t *src, size_t size) {
    for (size_t i = 0; i < size; i++) {
        dst[i] ^= src[i];
    }
}

/* Student's fixed implementation */
__STUDENT_CODE__

void compute_full_parity(struct raid5_stripe *stripe) {
    memset(stripe->parity, 0, BLOCK_SIZE);
    for (int i = 0; i < NUM_DATA_DISKS; i++) {
        xor_blocks(stripe->parity, stripe->data[i], BLOCK_SIZE);
    }
}

int arrays_equal(uint8_t *a, uint8_t *b, size_t size) {
    return memcmp(a, b, size) == 0;
}

int main() {
    struct raid5_stripe stripe;
    int passed = 0;
    
    /* Initialize stripe with known data */
    uint8_t d0[] = {0x12, 0x34, 0x56, 0x78};
    uint8_t d1[] = {0xAB, 0xCD, 0xEF, 0x01};
    uint8_t d2[] = {0xFF, 0x00, 0xAA, 0x55};
    memcpy(stripe.data[0], d0, BLOCK_SIZE);
    memcpy(stripe.data[1], d1, BLOCK_SIZE);
    memcpy(stripe.data[2], d2, BLOCK_SIZE);
    compute_full_parity(&stripe);
    
    /* Test 1: Update block and verify parity */
    uint8_t new_d0[] = {0x00, 0x11, 0x22, 0x33};
    update_parity_on_write(&stripe, 0, new_d0);
    
    /* Compute expected parity */
    uint8_t expected[BLOCK_SIZE];
    for (int i = 0; i < BLOCK_SIZE; i++) {
        expected[i] = new_d0[i] ^ d1[i] ^ d2[i];
    }
    
    if (arrays_equal(stripe.parity, expected, BLOCK_SIZE)) {
        printf("Test 1 (parity after update): PASS");
        passed++;
    } else {
        printf("Test 1 (parity after update): FAIL");
    }
    
    /* Test 2: Data block was updated correctly */
    if (arrays_equal(stripe.data[0], new_d0, BLOCK_SIZE)) {
        printf("Test 2 (data block updated): PASS");
        passed++;
    } else {
        printf("Test 2 (data block updated): FAIL");
    }
    
    /* Test 3: Multiple updates */
    uint8_t new_d1[] = {0x99, 0x88, 0x77, 0x66};
    update_parity_on_write(&stripe, 1, new_d1);
    for (int i = 0; i < BLOCK_SIZE; i++) {
        expected[i] = new_d0[i] ^ new_d1[i] ^ d2[i];
    }
    if (arrays_equal(stripe.parity, expected, BLOCK_SIZE)) {
        printf("Test 3 (multiple updates): PASS");
        passed++;
    } else {
        printf("Test 3 (multiple updates): FAIL");
    }
    
    /* Test 4: Verify full parity matches incremental */
    uint8_t incremental_parity[BLOCK_SIZE];
    memcpy(incremental_parity, stripe.parity, BLOCK_SIZE);
    compute_full_parity(&stripe);
    if (arrays_equal(stripe.parity, incremental_parity, BLOCK_SIZE)) {
        printf("Test 4 (incremental equals full): PASS");
        passed++;
    } else {
        printf("Test 4 (incremental equals full): FAIL");
    }
    
    printf("Score: %d/4", passed);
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
        answer="61",
        code='''
19  /* Update parity when a single data block changes */
 20  void update_parity_on_write(struct raid5_stripe *stripe,
 21                              int disk_num, uint8_t *new_data) {
 22      /* Read-Modify-Write for parity update:
 23       * new_parity = old_parity XOR old_data XOR new_data
 24       */
 25      xor_blocks(stripe->parity, stripe->data[disk_num], BLOCK_SIZE);
 26      
 27      /* Update the data block */
 28      memcpy(stripe->data[disk_num], new_data, BLOCK_SIZE);
 29      
 30      /* XOR with new data to complete parity update */
 31      xor_blocks(stripe->parity, new_data, BLOCK_SIZE);
 32  }
'''
    )
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")
