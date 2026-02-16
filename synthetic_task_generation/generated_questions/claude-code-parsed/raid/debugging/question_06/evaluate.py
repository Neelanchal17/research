#!/usr/bin/env python3
"""
Evaluation script for: struct raid Write Atomicity Bug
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
  8  struct raid1_array {
  9      uint8_t disk0[NUM_BLOCKS][BLOCK_SIZE];
 10      uint8_t disk1[NUM_BLOCKS][BLOCK_SIZE];
 11      uint8_t write_intent_log[10][BLOCK_SIZE]; /* Crash recovery log */
 12      int log_head;
 13  };
 14
 15  /* Simulated disk write */
 16  void disk_write(uint8_t *dest, uint8_t *src, size_t size) {
 17      memcpy(dest, src, size);
 18  }
 19
 20  /* Write to mirrored array - BUG: not crash safe */
 21  int raid1_write(struct raid1_array *array, int block, uint8_t *data) {
 22      /* Write to first mirror */
 23      disk_write(array->disk0[block], data, BLOCK_SIZE);
 24
 25      /* Bug: If crash here, mirrors are inconsistent */
 26      /* Missing: log intent, flush, then write to second mirror */
 27
 28      /* Write to second mirror */
 29      disk_write(array->disk1[block], data, BLOCK_SIZE);
 30
 31      return 0;
 32  }
'''

TEST_HARNESS = '''
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdbool.h>
#include <stdint.h>
#define BLOCK_SIZE 64
#define NUM_BLOCKS 100

struct raid1_array {
    uint8_t disk0[NUM_BLOCKS][BLOCK_SIZE];
    uint8_t disk1[NUM_BLOCKS][BLOCK_SIZE];
    uint8_t write_intent_log[10][BLOCK_SIZE];
    int log_head;
};

void disk_write(uint8_t *dest, uint8_t *src, size_t size) {
    memcpy(dest, src, size);
}

/* Student's fixed implementation */
__STUDENT_CODE__

int main() {
    struct raid1_array array;
    memset(&array, 0, sizeof(array));
    int passed = 0;

    /* Test 1: Basic write works */
    uint8_t data[BLOCK_SIZE];
    memset(data, 0xAA, BLOCK_SIZE);
    raid1_write(&array, 5, data);

    if (memcmp(array.disk0[5], data, BLOCK_SIZE) == 0 &&
        memcmp(array.disk1[5], data, BLOCK_SIZE) == 0) {
        printf("Test 1 (basic write): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (basic write): FAIL\\n");
    }

    /* Test 2: Mirrors are consistent after write */
    memset(data, 0xBB, BLOCK_SIZE);
    raid1_write(&array, 10, data);

    if (memcmp(array.disk0[10], array.disk1[10], BLOCK_SIZE) == 0) {
        printf("Test 2 (mirrors consistent): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (mirrors consistent): FAIL\\n");
    }

    /* Test 3: Log is used (log_head increments) */
    int initial_head = array.log_head;
    memset(data, 0xCC, BLOCK_SIZE);
    raid1_write(&array, 15, data);

    if (array.log_head > initial_head) {
        printf("Test 3 (log used): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (log used): FAIL\\n");
    }

    /* Test 4: Multiple writes don't corrupt */
    for (int i = 0; i < 20; i++) {
        memset(data, i, BLOCK_SIZE);
        raid1_write(&array, i, data);
    }

    int all_match = 1;
    for (int i = 0; i < 20; i++) {
        if (memcmp(array.disk0[i], array.disk1[i], BLOCK_SIZE) != 0) {
            all_match = 0;
            break;
        }
    }
    if (all_match) {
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
21  int raid1_write(struct raid1_array *array, int block, uint8_t *data) {
 22      /* Step 1: Log the write intent with block number */
 23      int log_slot = array->log_head % 10;
 24      memcpy(array->write_intent_log[log_slot], data, BLOCK_SIZE);
 25      ((int*)array->write_intent_log[log_slot])[0] = block;  /* Store block# */
 26      array->log_head++;
 27
 28      /* Step 2: Flush log to make it durable */
 29      /* sync(); - simulated */
 30
 31      /* Step 3: Write to both mirrors */
 32      disk_write(array->disk0[block], data, BLOCK_SIZE);
 33      disk_write(array->disk1[block], data, BLOCK_SIZE);
 34
 35      /* Step 4: Mark log entry as complete */
 36      ((int*)array->write_intent_log[log_slot])[0] = -1;  /* Invalidate */
 37
 38      return 0;
 39  }
'''
    )
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")
