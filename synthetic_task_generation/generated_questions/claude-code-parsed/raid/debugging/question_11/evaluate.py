#!/usr/bin/env python3
"""
Evaluation script for: struct raid Degraded Mode Read Logic Error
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
  2  #include <stdbool.h>
  3  #include <string.h>
  4
  5  #define BLOCK_SIZE 4096
  6  #define NUM_DISKS 5
  7
  8  struct raid5_array {
  9      uint8_t disks[NUM_DISKS][1000][BLOCK_SIZE];
 10      bool disk_failed[NUM_DISKS];
 11  };
 12
 13  /* Reconstruct block via XOR */
 14  void reconstruct(struct raid5_array *array, int stripe, int failed,
 15                   uint8_t *output) {
 16      memset(output, 0, BLOCK_SIZE);
 17      for (int d = 0; d < NUM_DISKS; d++) {
 18          if (d != failed) {
 19              for (int i = 0; i < BLOCK_SIZE; i++) {
 20                  output[i] ^= array->disks[d][stripe][i];
 21              }
 22          }
 23      }
 24  }
 25
 26  /* Read from struct raid-5 in degraded mode */
 27  int raid5_degraded_read(struct raid5_array *array, int stripe, int disk,
 28                          uint8_t *output) {
 29      /* Bug: Wrong condition - reads from failed disk instead of reconstructing */
 30      if (!array->disk_failed[disk]) {
 31          /* struct disk is healthy, read directly */
 32          memcpy(output, array->disks[disk][stripe], BLOCK_SIZE);
 33          return 0;
 34      }
 35
 36      /* Bug: This condition is backwards */
 37      if (array->disk_failed[disk]) {
 38          /* Try to read anyway - WRONG! Should reconstruct */
 39          memcpy(output, array->disks[disk][stripe], BLOCK_SIZE);
 40          return 0;
 41      }
 42
 43      /* Should reconstruct but never reaches here */
 44      reconstruct(array, stripe, disk, output);
 45      return 0;
 46  }
'''

TEST_HARNESS = '''
#include <stdio.h>
#include <stdint.h>
#include <stdbool.h>
#include <string.h>

#define BLOCK_SIZE 8
#define NUM_DISKS 5

struct raid5_array {
    uint8_t disks[NUM_DISKS][100][BLOCK_SIZE];
    bool disk_failed[NUM_DISKS];
};

void reconstruct(struct raid5_array *array, int stripe, int failed,
                 uint8_t *output) {
    memset(output, 0, BLOCK_SIZE);
    for (int d = 0; d < NUM_DISKS; d++) {
        if (d != failed) {
            for (int i = 0; i < BLOCK_SIZE; i++) {
                output[i] ^= array->disks[d][stripe][i];
            }
        }
    }
}

/* Student's fixed implementation */
__STUDENT_CODE__

void setup_stripe(struct raid5_array *array, int stripe) {
    /* Setup valid parity stripe */
    uint8_t d0[] = {0x12, 0x34, 0x56, 0x78, 0x9A, 0xBC, 0xDE, 0xF0};
    uint8_t d1[] = {0xAB, 0xCD, 0xEF, 0x01, 0x23, 0x45, 0x67, 0x89};
    uint8_t d2[] = {0xFF, 0x00, 0xAA, 0x55, 0xCC, 0x33, 0x99, 0x66};
    uint8_t d3[] = {0x11, 0x22, 0x33, 0x44, 0x55, 0x66, 0x77, 0x88};

    memcpy(array->disks[0][stripe], d0, BLOCK_SIZE);
    memcpy(array->disks[1][stripe], d1, BLOCK_SIZE);
    memcpy(array->disks[2][stripe], d2, BLOCK_SIZE);
    memcpy(array->disks[3][stripe], d3, BLOCK_SIZE);

    /* Parity = XOR of all data */
    for (int i = 0; i < BLOCK_SIZE; i++) {
        array->disks[4][stripe][i] = d0[i] ^ d1[i] ^ d2[i] ^ d3[i];
    }
}

int main() {
    struct raid5_array array;
    uint8_t output[BLOCK_SIZE];
    int passed = 0;

    /* Test 1: Read from healthy disk */
    memset(&array, 0, sizeof(array));
    setup_stripe(&array, 0);

    raid5_degraded_read(&array, 0, 0, output);
    if (memcmp(output, array.disks[0][0], BLOCK_SIZE) == 0) {
        printf("Test 1 (healthy disk read): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (healthy disk read): FAIL\\n");
    }

    /* Test 2: Reconstruct failed disk 0 */
    uint8_t original_d0[BLOCK_SIZE];
    memcpy(original_d0, array.disks[0][0], BLOCK_SIZE);
    array.disk_failed[0] = true;
    memset(array.disks[0][0], 0xFF, BLOCK_SIZE);  /* Corrupt failed disk */

    raid5_degraded_read(&array, 0, 0, output);
    if (memcmp(output, original_d0, BLOCK_SIZE) == 0) {
        printf("Test 2 (reconstruct disk 0): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (reconstruct disk 0): FAIL\\n");
    }

    /* Test 3: Reconstruct failed disk 2 */
    memset(&array, 0, sizeof(array));
    setup_stripe(&array, 0);
    uint8_t original_d2[BLOCK_SIZE];
    memcpy(original_d2, array.disks[2][0], BLOCK_SIZE);
    array.disk_failed[2] = true;
    memset(array.disks[2][0], 0xFF, BLOCK_SIZE);

    raid5_degraded_read(&array, 0, 2, output);
    if (memcmp(output, original_d2, BLOCK_SIZE) == 0) {
        printf("Test 3 (reconstruct disk 2): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (reconstruct disk 2): FAIL\\n");
    }

    /* Test 4: Read healthy disk when another is failed */
    memset(&array, 0, sizeof(array));
    setup_stripe(&array, 0);
    array.disk_failed[3] = true;

    raid5_degraded_read(&array, 0, 0, output);
    if (memcmp(output, array.disks[0][0], BLOCK_SIZE) == 0) {
        printf("Test 4 (healthy with other failed): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (healthy with other failed): FAIL\\n");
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
        answer="B",
        code='''
26  int raid5_degraded_read(struct raid5_array *array, int stripe, int disk,
 27                          uint8_t *output) {
 28      if (!array->disk_failed[disk]) {
 29          /* Disk is healthy, read directly */
 30          memcpy(output, array->disks[disk][stripe], BLOCK_SIZE);
 31          return 0;
 32      }
 33
 34      /* Disk has failed, must reconstruct */
 35      reconstruct(array, stripe, disk, output);
 36      return 0;
 37  }
'''
    )
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")
