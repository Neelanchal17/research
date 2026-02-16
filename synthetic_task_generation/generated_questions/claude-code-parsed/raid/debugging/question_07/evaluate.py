#!/usr/bin/env python3
"""
Evaluation script for: struct raid Rebuild Data Corruption Bug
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
  4  #define BLOCK_SIZE 64
  5  #define NUM_DISKS 5
  6
  7  struct raid5_array {
  8      uint8_t disks[NUM_DISKS][1000][BLOCK_SIZE];
  9      int failed_disk;
 10  };
 11
 12  /* Reconstruct a block from failed disk using XOR */
 13  void reconstruct_block(struct raid5_array *array, int stripe,
 14                         uint8_t *output) {
 15      /* Initialize output to first surviving disk */
 16      int first = (array->failed_disk == 0) ? 1 : 0;
 17      memcpy(output, array->disks[first][stripe], BLOCK_SIZE);
 18
 19      /* XOR with remaining surviving disks */
 20      /* Bug: Loop starts from first+1 but should include all surviving disks */
 21      for (int d = first + 1; d < NUM_DISKS; d++) {
 22          if (d == array->failed_disk) continue;
 23          /* Bug: Should XOR into output, not copy */
 24          for (int i = 0; i < BLOCK_SIZE; i++) {
 25              output[i] = array->disks[d][stripe][i];  /* Wrong! */
 26          }
 27      }
 28  }
'''

TEST_HARNESS = '''
#include <stdio.h>
#include <stdint.h>
#include <string.h>

#define BLOCK_SIZE 8
#define NUM_DISKS 5

struct raid5_array {
    uint8_t disks[NUM_DISKS][100][BLOCK_SIZE];
    int failed_disk;
};

/* Student's fixed implementation */
__STUDENT_CODE__

void setup_stripe(struct raid5_array *array, int stripe) {
    /* Set up data on disks 0-3, parity on disk 4 */
    uint8_t d0[] = {0x12, 0x34, 0x56, 0x78, 0x9A, 0xBC, 0xDE, 0xF0};
    uint8_t d1[] = {0xAB, 0xCD, 0xEF, 0x01, 0x23, 0x45, 0x67, 0x89};
    uint8_t d2[] = {0xFF, 0x00, 0xAA, 0x55, 0xCC, 0x33, 0x99, 0x66};
    uint8_t d3[] = {0x11, 0x22, 0x33, 0x44, 0x55, 0x66, 0x77, 0x88};

    memcpy(array->disks[0][stripe], d0, BLOCK_SIZE);
    memcpy(array->disks[1][stripe], d1, BLOCK_SIZE);
    memcpy(array->disks[2][stripe], d2, BLOCK_SIZE);
    memcpy(array->disks[3][stripe], d3, BLOCK_SIZE);

    /* Compute parity = D0 XOR D1 XOR D2 XOR D3 */
    for (int i = 0; i < BLOCK_SIZE; i++) {
        array->disks[4][stripe][i] = d0[i] ^ d1[i] ^ d2[i] ^ d3[i];
    }
}

int main() {
    struct raid5_array array;
    uint8_t reconstructed[BLOCK_SIZE];
    int passed = 0;

    /* Test 1: Reconstruct disk 0 */
    memset(&array, 0, sizeof(array));
    setup_stripe(&array, 0);
    uint8_t original_d0[BLOCK_SIZE];
    memcpy(original_d0, array.disks[0][0], BLOCK_SIZE);
    array.failed_disk = 0;

    reconstruct_block(&array, 0, reconstructed);
    if (memcmp(reconstructed, original_d0, BLOCK_SIZE) == 0) {
        printf("Test 1 (reconstruct disk 0): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (reconstruct disk 0): FAIL\\n");
    }

    /* Test 2: Reconstruct disk 2 */
    memset(&array, 0, sizeof(array));
    setup_stripe(&array, 0);
    uint8_t original_d2[BLOCK_SIZE];
    memcpy(original_d2, array.disks[2][0], BLOCK_SIZE);
    array.failed_disk = 2;

    reconstruct_block(&array, 0, reconstructed);
    if (memcmp(reconstructed, original_d2, BLOCK_SIZE) == 0) {
        printf("Test 2 (reconstruct disk 2): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (reconstruct disk 2): FAIL\\n");
    }

    /* Test 3: Reconstruct parity disk (disk 4) */
    memset(&array, 0, sizeof(array));
    setup_stripe(&array, 0);
    uint8_t original_parity[BLOCK_SIZE];
    memcpy(original_parity, array.disks[4][0], BLOCK_SIZE);
    array.failed_disk = 4;

    reconstruct_block(&array, 0, reconstructed);
    if (memcmp(reconstructed, original_parity, BLOCK_SIZE) == 0) {
        printf("Test 3 (reconstruct parity): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (reconstruct parity): FAIL\\n");
    }

    /* Test 4: Verify XOR property (all blocks XOR to 0) */
    memset(&array, 0, sizeof(array));
    setup_stripe(&array, 0);
    uint8_t xor_all[BLOCK_SIZE] = {0};
    for (int d = 0; d < NUM_DISKS; d++) {
        for (int i = 0; i < BLOCK_SIZE; i++) {
            xor_all[i] ^= array.disks[d][0][i];
        }
    }
    int all_zero = 1;
    for (int i = 0; i < BLOCK_SIZE; i++) {
        if (xor_all[i] != 0) all_zero = 0;
    }
    if (all_zero) {
        printf("Test 4 (XOR property): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (XOR property): FAIL\\n");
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
        answer="52",
        code='''
24          for (int i = 0; i < BLOCK_SIZE; i++) {
 25              output[i] ^= array->disks[d][stripe][i];  /* XOR, not assign */
 26          }
'''
    )
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")
