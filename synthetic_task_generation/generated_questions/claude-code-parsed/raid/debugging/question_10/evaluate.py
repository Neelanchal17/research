#!/usr/bin/env python3
"""
Evaluation script for: struct raid Hot Spare Activation Race Condition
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
  6  #define NUM_BLOCKS 1000
  7
  8  typedef enum {
  9      SPARE_STANDBY,
 10      SPARE_ACTIVATING,
 11      SPARE_ACTIVE,
 12      SPARE_FAILED
 13  } SpareState;
 14
 15  struct hot_spare {
 16      uint8_t data[NUM_BLOCKS][BLOCK_SIZE];
 17      SpareState state;
 18      int blocks_initialized;
 19  };
 20
 21  struct raid_array {
 22      struct hot_spare spare;
 23      int failed_disk;
 24  };
 25
 26  /* Initialize spare with data from surviving disks */
 27  int init_spare_block(struct hot_spare *spare, int block, uint8_t *data) {
 28      memcpy(spare->data[block], data, BLOCK_SIZE);
 29      spare->blocks_initialized++;
 30      return 0;
 31  }
 32
 33  /* Activate hot spare - Bug: sets ACTIVE before initialization complete */
 34  int activate_spare(struct raid_array *array) {
 35      if (array->spare.state != SPARE_STANDBY) {
 36          return -1;
 37      }
 38
 39      /* Bug: Setting to ACTIVE immediately, before blocks initialized */
 40      array->spare.state = SPARE_ACTIVE;
 41
 42      /* Now initialize blocks... but state is already ACTIVE! */
 43      for (int b = 0; b < NUM_BLOCKS; b++) {
 44          uint8_t reconstructed[BLOCK_SIZE];
 45          /* Reconstruct block from other disks... */
 46          memset(reconstructed, 0, BLOCK_SIZE);
 47          init_spare_block(&array->spare, b, reconstructed);
 48      }
 49
 50      return 0;
 51  }
'''

TEST_HARNESS = '''
#include <stdio.h>
#include <stdint.h>
#include <stdbool.h>
#include <string.h>

#define BLOCK_SIZE 8
#define NUM_BLOCKS 10

typedef enum {
    SPARE_STANDBY,
    SPARE_ACTIVATING,
    SPARE_ACTIVE,
    SPARE_FAILED
} SpareState;

struct hot_spare {
    uint8_t data[NUM_BLOCKS][BLOCK_SIZE];
    SpareState state;
    int blocks_initialized;
};

struct raid_array {
    struct hot_spare spare;
    int failed_disk;
};

/* Student's fixed implementation */
__STUDENT_CODE__

int main() {
    struct raid_array array;
    int passed = 0;

    /* Test 1: Initial state is standby */
    memset(&array, 0, sizeof(array));
    array.spare.state = SPARE_STANDBY;
    if (array.spare.state == SPARE_STANDBY) {
        printf("Test 1 (initial standby): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (initial standby): FAIL\\n");
    }

    /* Test 2: State is ACTIVE only after full init */
    memset(&array, 0, sizeof(array));
    array.spare.state = SPARE_STANDBY;
    activate_spare(&array);

    if (array.spare.state == SPARE_ACTIVE &&
        array.spare.blocks_initialized == NUM_BLOCKS) {
        printf("Test 2 (active after init): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (active after init): FAIL (state=%d, init=%d)\\n\\n",
               array.spare.state, array.spare.blocks_initialized);
    }

    /* Test 3: Cannot activate twice */
    int ret = activate_spare(&array);
    if (ret  < 0) {
        printf("Test 3 (no double activate): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (no double activate): FAIL\\n");
    }

    /* Test 4: All blocks initialized */
    int all_init = 1;
    for (int b = 0; b < NUM_BLOCKS; b++) {
        /* Check blocks are zeroed (our test pattern) */
        for (int i = 0; i < BLOCK_SIZE; i++) {
            if (array.spare.data[b][i] != 0) {
                all_init = 0;
                break;
            }
        }
    }
    if (all_init) {
        printf("Test 4 (all blocks init): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (all blocks init): FAIL\\n");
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
        answer="70",
        code='''
33  int activate_spare(struct raid_array *array) {
 34      if (array->spare.state != SPARE_STANDBY) {
 35          return -1;
 36      }
 37
 38      /* First set to ACTIVATING state */
 39      array->spare.state = SPARE_ACTIVATING;
 40      array->spare.blocks_initialized = 0;
 41
 42      /* Initialize all blocks first */
 43      for (int b = 0; b < NUM_BLOCKS; b++) {
 44          uint8_t reconstructed[BLOCK_SIZE];
 45          memset(reconstructed, 0, BLOCK_SIZE);
 46          init_spare_block(&array->spare, b, reconstructed);
 47      }
 48
 49      /* Only set ACTIVE after all blocks initialized */
 50      if (array->spare.blocks_initialized == NUM_BLOCKS) {
 51          array->spare.state = SPARE_ACTIVE;
 52          return 0;
 53      }
 54
 55      array->spare.state = SPARE_FAILED;
 56      return -1;
 57  }
'''
    )
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")
