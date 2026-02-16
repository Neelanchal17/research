#!/usr/bin/env python3
"""
Evaluation script for: struct raid Capacity Integer Overflow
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
  3
  4  #define KB (1024)
  5  #define MB (1024 * KB)
  6  #define GB (1024 * MB)
  7  #define TB (1024 * GB)
  8
  9  typedef enum { RAID_0, RAID_1, RAID_5, RAID_6 } RaidLevel;
 10
 11  struct raid_config {
 12      RaidLevel level;
 13      int num_disks;
 14      int disk_size_gb;  /* Size of each disk in GB */
 15  };
 16
 17  /* Calculate usable capacity in bytes */
 18  uint64_t calculate_capacity(struct raid_config *cfg) {
 19      /* Bug: Using int arithmetic causes overflow for large disks */
 20      int total_disk_bytes = cfg->num_disks * cfg->disk_size_gb * GB;
 21
 22      switch (cfg->level) {
 23          case RAID_0:
 24              return total_disk_bytes;
 25          case RAID_1:
 26              return total_disk_bytes / 2;
 27          case RAID_5:
 28              return (cfg->num_disks - 1) * cfg->disk_size_gb * GB;
 29          case RAID_6:
 30              return (cfg->num_disks - 2) * cfg->disk_size_gb * GB;
 31      }
 32      return 0;
 33  }
'''

TEST_HARNESS = '''
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdbool.h>
#include <stdint.h>
#define KB (1024ULL)
#define MB (1024ULL * KB)
#define GB (1024ULL * MB)
#define TB (1024ULL * GB)

typedef enum { RAID_0, RAID_1, RAID_5, RAID_6 } RaidLevel;

struct raid_config {
    RaidLevel level;
    int num_disks;
    int disk_size_gb;
};

/* Student's fixed implementation */
__STUDENT_CODE__

int main() {
    struct raid_config cfg;
    int passed = 0;
    uint64_t capacity;

    /* Test 1: Small array (4 x 100GB struct raid-0 = 400GB) */
    cfg = (struct raid_config){RAID_0, 4, 100};
    capacity = calculate_capacity(&cfg);
    if (capacity == 400ULL * GB) {
        printf("Test 1 (small struct raid-0): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (small struct raid-0): FAIL (got %llu)\\n\\n",
               (unsigned long long)capacity);
    }

    /* Test 2: Large array (8 x 1TB struct raid-0 = 8TB) */
    cfg = (struct raid_config){RAID_0, 8, 1000};
    capacity = calculate_capacity(&cfg);
    if (capacity == 8000ULL * GB) {
        printf("Test 2 (large struct raid-0): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (large struct raid-0): FAIL (got %llu)\\n\\n",
               (unsigned long long)capacity);
    }

    /* Test 3: struct raid-5 (5 x 2TB = 8TB usable) */
    cfg = (struct raid_config){RAID_5, 5, 2000};
    capacity = calculate_capacity(&cfg);
    if (capacity == 8000ULL * GB) {
        printf("Test 3 (large struct raid-5): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (large struct raid-5): FAIL (got %llu)\\n\\n",
               (unsigned long long)capacity);
    }

    /* Test 4: struct raid-1 (2 x 4TB = 4TB usable) */
    cfg = (struct raid_config){RAID_1, 2, 4000};
    capacity = calculate_capacity(&cfg);
    if (capacity == 4000ULL * GB) {
        printf("Test 4 (large struct raid-1): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (large struct raid-1): FAIL (got %llu)\\n\\n",
               (unsigned long long)capacity);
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
5  #define MB (1024ULL * KB)
  6  #define GB (1024ULL * MB)
  7  #define TB (1024ULL * GB)
...
 17  uint64_t calculate_capacity(struct raid_config *cfg) {
 18      /* Fixed: Use uint64_t throughout */
 19      uint64_t disk_bytes = (uint64_t)cfg->disk_size_gb * GB;
 20      uint64_t total_disk_bytes = (uint64_t)cfg->num_disks * disk_bytes;
'''
    )
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")
