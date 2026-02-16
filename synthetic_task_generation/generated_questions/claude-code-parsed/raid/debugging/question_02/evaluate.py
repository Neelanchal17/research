#!/usr/bin/env python3
"""
Evaluation script for: struct raid-0 Stripe Boundary Bug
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
  6  #define BLOCKS_PER_DISK 1000
  7
  8  struct raid0_array {
  9      uint8_t disks[NUM_DISKS][BLOCKS_PER_DISK * STRIPE_SIZE];
 10  };
 11
 12  /* Read data spanning multiple stripes */
 13  int raid0_read(struct raid0_array *array, uint64_t offset,
 14                 uint8_t *buffer, size_t length) {
 15      size_t bytes_read = 0;
 16      
 17      while (bytes_read < length) {
 18          /* Calculate which stripe and position within stripe */
 19          uint64_t logical_pos = offset + bytes_read;
 20          uint64_t stripe_num = logical_pos / STRIPE_SIZE;
 21          uint64_t stripe_offset = logical_pos % STRIPE_SIZE;
 22          
 23          /* Calculate disk and block within disk */
 24          int disk = stripe_num % NUM_DISKS;
 25          uint64_t disk_block = stripe_num / NUM_DISKS;
 26          
 27          /* BUG: Using > instead of >= causes reading past stripe boundary */
 28          size_t bytes_in_stripe = STRIPE_SIZE - stripe_offset;
 29          size_t to_read = length - bytes_read;
 30          if (to_read > bytes_in_stripe) {
 31              to_read = bytes_in_stripe;
 32          }
 33          
 34          /* Bug is actually here - disk offset calculation is wrong */
 35          uint64_t disk_offset = disk_block * STRIPE_SIZE + stripe_offset + 1;
 36          
 37          memcpy(buffer + bytes_read,
 38                 array->disks[disk] + disk_offset,
 39                 to_read);
 40          
 41          bytes_read += to_read;
 42      }
 43      
 44      return 0;
 45  }
'''

TEST_HARNESS = '''
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdbool.h>
#include <stdint.h>
#define NUM_DISKS 4
#define STRIPE_SIZE 8
#define BLOCKS_PER_DISK 100

struct raid0_array {
    uint8_t disks[NUM_DISKS][BLOCKS_PER_DISK * STRIPE_SIZE];
};

/* Student's fixed implementation */
__STUDENT_CODE__

void init_array(struct raid0_array *array) {
    /* Fill with pattern: disk_num * 16 + position */
    for (int d = 0; d < NUM_DISKS; d++) {
        for (int i = 0; i < BLOCKS_PER_DISK * STRIPE_SIZE; i++) {
            array->disks[d][i] = (d * 16) + (i % 16);
        }
    }
}

int main() {
    struct raid0_array array;
    int passed = 0;
    
    init_array(&array);
    
    /* Test 1: Read from start of first stripe */
    uint8_t buffer[32];
    raid0_read(&array, 0, buffer, 8);
    
    /* First 8 bytes should be from disk 0, offset 0-7 */
    int correct = 1;
    for (int i = 0; i < 8; i++) {
        if (buffer[i] != (0 * 16) + i) {
            correct = 0;
            break;
        }
    }
    if (correct) {
        printf("Test 1 (first stripe read): PASS");
        passed++;
    } else {
        printf("Test 1 (first stripe read): FAIL");
    }
    
    /* Test 2: Read spanning two stripes (disk 0 and disk 1) */
    raid0_read(&array, 4, buffer, 8);
    
    /* Bytes 4-7 from disk 0, then bytes 0-3 from disk 1 */
    correct = 1;
    for (int i = 0; i < 4; i++) {
        if (buffer[i] != (0 * 16) + (4 + i)) correct = 0;
    }
    for (int i = 0; i < 4; i++) {
        if (buffer[4 + i] != (1 * 16) + i) correct = 0;
    }
    if (correct) {
        printf("Test 2 (cross stripe read): PASS");
        passed++;
    } else {
        printf("Test 2 (cross stripe read): FAIL");
    }
    
    /* Test 3: Read from second round of stripes */
    raid0_read(&array, 32, buffer, 8);  /* Offset 32 = stripe 4 = disk 0, block 1 */
    
    correct = 1;
    for (int i = 0; i < 8; i++) {
        if (buffer[i] != (0 * 16) + (8 + i) % 16) correct = 0;
    }
    if (correct) {
        printf("Test 3 (second stripe round): PASS");
        passed++;
    } else {
        printf("Test 3 (second stripe round): FAIL");
    }
    
    /* Test 4: Read exactly at stripe boundary */
    raid0_read(&array, 8, buffer, 8);  /* Start of stripe 1 = disk 1 */
    
    correct = 1;
    for (int i = 0; i < 8; i++) {
        if (buffer[i] != (1 * 16) + i) correct = 0;
    }
    if (correct) {
        printf("Test 4 (stripe boundary read): PASS");
        passed++;
    } else {
        printf("Test 4 (stripe boundary read): FAIL");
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
        answer="65",
        code='''
34          /* Correct disk offset calculation */
 35          uint64_t disk_offset = disk_block * STRIPE_SIZE + stripe_offset;
'''
    )
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")
