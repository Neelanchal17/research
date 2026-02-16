#!/usr/bin/env python3
"""
Evaluation script for: struct raid Write Hole Bug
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
 10      int parity_disk;
 11      /* Missing: no write log for crash recovery */
 12  };
 13
 14  /* Write to struct raid-5 - has write hole vulnerability */
 15  int raid5_write(struct raid5_array *array, int stripe, int disk,
 16                  uint8_t *new_data) {
 17      /* Read old data and old parity */
 18      uint8_t old_data[BLOCK_SIZE];
 19      uint8_t old_parity[BLOCK_SIZE];
 20      memcpy(old_data, array->disks[disk][stripe], BLOCK_SIZE);
 21      memcpy(old_parity, array->disks[array->parity_disk][stripe], BLOCK_SIZE);
 22
 23      /* Compute new parity: P_new = P_old XOR D_old XOR D_new */
 24      uint8_t new_parity[BLOCK_SIZE];
 25      for (int i = 0; i < BLOCK_SIZE; i++) {
 26          new_parity[i] = old_parity[i] ^ old_data[i] ^ new_data[i];
 27      }
 28
 29      /* Bug: Write data first, then parity - crash between = inconsistent */
 30      memcpy(array->disks[disk][stripe], new_data, BLOCK_SIZE);
 31      /* <-- CRASH HERE CAUSES WRITE HOLE */
 32      memcpy(array->disks[array->parity_disk][stripe], new_parity, BLOCK_SIZE);
 33
 34      return 0;
 35  }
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
    int parity_disk;
    struct {
        int valid;
        int stripe;
        int disk;
        uint8_t old_data[BLOCK_SIZE];
        uint8_t new_data[BLOCK_SIZE];
        uint8_t new_parity[BLOCK_SIZE];
    } write_log;
};

/* Student's fixed implementation */
__STUDENT_CODE__

void setup_stripe(struct raid5_array *array, int stripe) {
    uint8_t d0[] = {0x12, 0x34, 0x56, 0x78, 0x9A, 0xBC, 0xDE, 0xF0};
    uint8_t d1[] = {0xAB, 0xCD, 0xEF, 0x01, 0x23, 0x45, 0x67, 0x89};
    uint8_t d2[] = {0xFF, 0x00, 0xAA, 0x55, 0xCC, 0x33, 0x99, 0x66};
    uint8_t d3[] = {0x11, 0x22, 0x33, 0x44, 0x55, 0x66, 0x77, 0x88};

    memcpy(array->disks[0][stripe], d0, BLOCK_SIZE);
    memcpy(array->disks[1][stripe], d1, BLOCK_SIZE);
    memcpy(array->disks[2][stripe], d2, BLOCK_SIZE);
    memcpy(array->disks[3][stripe], d3, BLOCK_SIZE);

    for (int i = 0; i < BLOCK_SIZE; i++) {
        array->disks[4][stripe][i] = d0[i] ^ d1[i] ^ d2[i] ^ d3[i];
    }
    array->parity_disk = 4;
}

bool verify_parity(struct raid5_array *array, int stripe) {
    uint8_t xor_all[BLOCK_SIZE] = {0};
    for (int d = 0; d < NUM_DISKS; d++) {
        for (int i = 0; i < BLOCK_SIZE; i++) {
            xor_all[i] ^= array->disks[d][stripe][i];
        }
    }
    for (int i = 0; i < BLOCK_SIZE; i++) {
        if (xor_all[i] != 0) return false;
    }
    return true;
}

int main() {
    struct raid5_array array;
    uint8_t new_data[BLOCK_SIZE];
    int passed = 0;

    /* Test 1: Write updates data correctly */
    memset(&array, 0, sizeof(array));
    setup_stripe(&array, 0);
    memset(new_data, 0xBB, BLOCK_SIZE);

    raid5_write(&array, 0, 1, new_data);
    if (memcmp(array.disks[1][0], new_data, BLOCK_SIZE) == 0) {
        printf("Test 1 (data updated): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (data updated): FAIL\\n");
    }

    /* Test 2: Parity is consistent after write */
    if (verify_parity(&array, 0)) {
        printf("Test 2 (parity consistent): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (parity consistent): FAIL\\n");
    }

    /* Test 3: Log is used (has valid entry during write) */
    memset(&array, 0, sizeof(array));
    setup_stripe(&array, 0);
    memset(new_data, 0xCC, BLOCK_SIZE);

    /* Check that log contains write info */
    raid5_write(&array, 0, 2, new_data);
    if (array.write_log.stripe == 0 && array.write_log.disk == 2) {
        printf("Test 3 (log used): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (log used): FAIL\\n");
    }

    /* Test 4: Multiple writes maintain consistency */
    memset(&array, 0, sizeof(array));
    setup_stripe(&array, 0);

    for (int i = 0; i < 10; i++) {
        memset(new_data, i, BLOCK_SIZE);
        raid5_write(&array, 0, i % 4, new_data);
    }

    if (verify_parity(&array, 0)) {
        printf("Test 4 (multiple writes): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (multiple writes): FAIL\\n");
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
8  struct raid5_array {
  9      uint8_t disks[NUM_DISKS][1000][BLOCK_SIZE];
 10      int parity_disk;
 11      /* Add write log for crash recovery */
 12      struct {
 13          int valid;
 14          int stripe;
 15          int disk;
 16          uint8_t old_data[BLOCK_SIZE];
 17          uint8_t new_data[BLOCK_SIZE];
 18          uint8_t new_parity[BLOCK_SIZE];
 19      } write_log;
 20  };
...
 15  int raid5_write(struct raid5_array *array, int stripe, int disk,
 16                  uint8_t *new_data) {
 17      uint8_t old_data[BLOCK_SIZE];
 18      uint8_t old_parity[BLOCK_SIZE];
 19      memcpy(old_data, array->disks[disk][stripe], BLOCK_SIZE);
 20      memcpy(old_parity, array->disks[array->parity_disk][stripe], BLOCK_SIZE);
 21
 22      uint8_t new_parity[BLOCK_SIZE];
 23      for (int i = 0; i < BLOCK_SIZE; i++) {
 24          new_parity[i] = old_parity[i] ^ old_data[i] ^ new_data[i];
 25      }
 26
 27      /* Step 1: Write to log first (journaling) */
 28      array->write_log.stripe = stripe;
 29      array->write_log.disk = disk;
 30      memcpy(array->write_log.old_data, old_data, BLOCK_SIZE);
 31      memcpy(array->write_log.new_data, new_data, BLOCK_SIZE);
 32      memcpy(array->write_log.new_parity, new_parity, BLOCK_SIZE);
 33      array->write_log.valid = 1;
 34      /* sync log to disk */
 35
 36      /* Step 2: Write data and parity */
 37      memcpy(array->disks[disk][stripe], new_data, BLOCK_SIZE);
 38      memcpy(array->disks[array->parity_disk][stripe], new_parity, BLOCK_SIZE);
 39
 40      /* Step 3: Invalidate log */
 41      array->write_log.valid = 0;
 42
 43      return 0;
 44  }
'''
    )
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")
