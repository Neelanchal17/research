#!/usr/bin/env python3
"""
Evaluation script for: struct raid-1 Mirror Sync Race Condition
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
 11      bool disk0_failed;
 12      bool disk1_failed;
 13      bool block_valid[2][NUM_BLOCKS];
 14  };
 15
 16  /* Rebuild failed disk from surviving mirror */
 17  int rebuild_disk(struct raid1_array *array, int failed_disk) {
 18      int source_disk = (failed_disk == 0) ? 1 : 0;
 19      int blocks_rebuilt = 0;
 20      
 21      /* Bug: Loop starts from 1 instead of 0, missing first block */
 22      for (int block = 1; block < NUM_BLOCKS; block++) {
 23          if (!array->block_valid[source_disk][block]) {
 24              continue;  /* Source block not valid, skip */
 25          }
 26          
 27          if (failed_disk == 0) {
 28              memcpy(array->disk0[block], array->disk1[block], BLOCK_SIZE);
 29              array->block_valid[0][block] = true;
 30          } else {
 31              memcpy(array->disk1[block], array->disk0[block], BLOCK_SIZE);
 32              array->block_valid[1][block] = true;
 33          }
 34          blocks_rebuilt++;
 35      }
 36      
 37      return blocks_rebuilt;
 38  }
'''

TEST_HARNESS = '''
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdbool.h>
#include <stdint.h>
#define BLOCK_SIZE 8
#define NUM_BLOCKS 10

struct raid1_array {
    uint8_t disk0[NUM_BLOCKS][BLOCK_SIZE];
    uint8_t disk1[NUM_BLOCKS][BLOCK_SIZE];
    bool disk0_failed;
    bool disk1_failed;
    bool block_valid[2][NUM_BLOCKS];
};

/* Student's fixed implementation */
__STUDENT_CODE__

void init_array(struct raid1_array *array) {
    memset(array, 0, sizeof(*array));
    
    /* Write pattern to disk1: block_num in each byte */
    for (int b = 0; b < NUM_BLOCKS; b++) {
        for (int i = 0; i < BLOCK_SIZE; i++) {
            array->disk1[b][i] = b;
        }
        array->block_valid[1][b] = true;
    }
}

int main() {
    struct raid1_array array;
    int passed = 0;
    
    init_array(&array);
    array.disk0_failed = true;
    
    /* Test 1: Rebuild returns correct count */
    int rebuilt = rebuild_disk(&array, 0);
    if (rebuilt == NUM_BLOCKS) {
        printf("Test 1 (rebuild count): PASS");
        passed++;
    } else {
        printf("Test 1 (rebuild count): FAIL (got %d, expected %d)\\n",
               rebuilt, NUM_BLOCKS);
    }
    
    /* Test 2: First block (block 0) was rebuilt */
    int correct = 1;
    for (int i = 0; i < BLOCK_SIZE; i++) {
        if (array.disk0[0][i] != 0) correct = 0;
    }
    if (correct && array.block_valid[0][0]) {
        printf("Test 2 (block 0 rebuilt): PASS");
        passed++;
    } else {
        printf("Test 2 (block 0 rebuilt): FAIL");
    }
    
    /* Test 3: Middle block was rebuilt correctly */
    correct = 1;
    for (int i = 0; i < BLOCK_SIZE; i++) {
        if (array.disk0[5][i] != 5) correct = 0;
    }
    if (correct) {
        printf("Test 3 (middle block): PASS");
        passed++;
    } else {
        printf("Test 3 (middle block): FAIL");
    }
    
    /* Test 4: All blocks match source */
    correct = 1;
    for (int b = 0; b < NUM_BLOCKS; b++) {
        if (memcmp(array.disk0[b], array.disk1[b], BLOCK_SIZE) != 0) {
            correct = 0;
            break;
        }
    }
    if (correct) {
        printf("Test 4 (all blocks match): PASS");
        passed++;
    } else {
        printf("Test 4 (all blocks match): FAIL");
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
        answer="52",
        code='''
21      /* Fixed: Loop starts from 0 to include first block */
 22      for (int block = 0; block < NUM_BLOCKS; block++) {
'''
    )
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")
