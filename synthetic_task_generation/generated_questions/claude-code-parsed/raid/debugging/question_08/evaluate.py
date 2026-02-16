#!/usr/bin/env python3
"""
Evaluation script for: struct raid-10 Mirror Selection Bug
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
  5  #define NUM_DISKS 8
  6  #define BLOCK_SIZE 4096
  7
  8  struct raid10_array {
  9      uint8_t disks[NUM_DISKS][1000][BLOCK_SIZE];
 10      bool disk_failed[NUM_DISKS];
 11      int read_count[NUM_DISKS];
 12  };
 13
 14  /* Select which mirror to read from in a pair */
 15  int select_mirror(struct raid10_array *array, int pair, int block) {
 16      int primary = pair * 2;
 17      int secondary = pair * 2 + 1;
 18
 19      /* Bug: Always selects primary, ignoring failures and load balancing */
 20      return primary;
 21  }
 22
 23  /* Read from struct raid-10 array */
 24  int raid10_read(struct raid10_array *array, int logical_block,
 25                  uint8_t *buffer) {
 26      int num_pairs = NUM_DISKS / 2;
 27      int pair = logical_block % num_pairs;
 28      int offset = logical_block / num_pairs;
 29
 30      int disk = select_mirror(array, pair, logical_block);
 31
 32      /* Check if selected disk failed - but doesn't failover! */
 33      if (array->disk_failed[disk]) {
 34          return -1;  /* Should failover to other mirror */
 35      }
 36
 37      memcpy(buffer, array->disks[disk][offset], BLOCK_SIZE);
 38      array->read_count[disk]++;
 39      return 0;
 40  }
'''

TEST_HARNESS = '''
#include <stdio.h>
#include <stdint.h>
#include <stdbool.h>
#include <string.h>

#define NUM_DISKS 8
#define BLOCK_SIZE 8

struct raid10_array {
    uint8_t disks[NUM_DISKS][100][BLOCK_SIZE];
    bool disk_failed[NUM_DISKS];
    int read_count[NUM_DISKS];
};

/* Student's fixed implementation */
__STUDENT_CODE__

int raid10_read(struct raid10_array *array, int logical_block,
                uint8_t *buffer) {
    int num_pairs = NUM_DISKS / 2;
    int pair = logical_block % num_pairs;
    int offset = logical_block / num_pairs;

    int disk = select_mirror(array, pair, logical_block);
    if (disk < 0) return -1;

    if (array->disk_failed[disk]) {
        /* Try other mirror */
        int other = (disk % 2 == 0) ? disk + 1 : disk - 1;
        if (array->disk_failed[other]) return -1;
        disk = other;
    }

    memcpy(buffer, array->disks[disk][offset], BLOCK_SIZE);
    array->read_count[disk]++;
    return 0;
}

void init_array(struct raid10_array *array) {
    memset(array, 0, sizeof(*array));
    for (int d = 0; d < NUM_DISKS; d++) {
        for (int b = 0; b < 100; b++) {
            memset(array->disks[d][b], d * 10 + b, BLOCK_SIZE);
        }
    }
}

int main() {
    struct raid10_array array;
    uint8_t buffer[BLOCK_SIZE];
    int passed = 0;

    /* Test 1: Failover to secondary when primary fails */
    init_array(&array);
    array.disk_failed[0] = true;  /* Fail disk 0 (pair 0 primary) */

    int result = raid10_read(&array, 0, buffer);  /* struct block 0 -> pair 0 */
    if (result == 0 && array.read_count[1] > 0) {
        printf("Test 1 (failover to secondary): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (failover to secondary): FAIL\\n");
    }

    /* Test 2: Failover to primary when secondary fails */
    init_array(&array);
    array.disk_failed[3] = true;  /* Fail disk 3 (pair 1 secondary) */

    result = raid10_read(&array, 1, buffer);  /* struct block 1 -> pair 1 */
    if (result == 0 && array.read_count[2] > 0) {
        printf("Test 2 (failover to primary): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (failover to primary): FAIL\\n");
    }

    /* Test 3: Return error when both in pair fail */
    init_array(&array);
    array.disk_failed[4] = true;
    array.disk_failed[5] = true;

    result = raid10_read(&array, 2, buffer);
    if (result  < 0) {
        printf("Test 3 (double failure detection): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (double failure detection): FAIL\\n");
    }

    /* Test 4: Load balancing (reads distributed) */
    init_array(&array);
    for (int i = 0; i < 100; i++) {
        raid10_read(&array, 0, buffer);  /* All to pair 0 */
    }
    int diff = array.read_count[0] - array.read_count[1];
    if (diff < 0) diff = -diff;
    if (diff <= 2) {
        printf("Test 4 (load balancing): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (load balancing): FAIL (diff=%d)\\n\\n", diff);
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
15  int select_mirror(struct raid10_array *array, int pair, int block) {
 16      int primary = pair * 2;
 17      int secondary = pair * 2 + 1;
 18
 19      /* Check for failures first */
 20      if (array->disk_failed[primary] && !array->disk_failed[secondary]) {
 21          return secondary;
 22      }
 23      if (array->disk_failed[secondary] && !array->disk_failed[primary]) {
 24          return primary;
 25      }
 26      if (array->disk_failed[primary] && array->disk_failed[secondary]) {
 27          return -1;  /* Both failed */
 28      }
 29
 30      /* Load balance between healthy mirrors */
 31      if (array->read_count[primary] <= array->read_count[secondary]) {
 32          return primary;
 33      }
 34      return secondary;
 35  }
'''
    )
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")
