#!/usr/bin/env python3
"""
Evaluation script for: 520-Byte Sector Formatter
Compiles and runs the student's C code with the test harness.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from output_structure import Response_structure

import subprocess
import tempfile
import re

HEADER_CODE = """
#include <stdio.h>
#include <stdint.h>
#include <stddef.h>
#include <stdbool.h>
#include <string.h>


/* Kernel-style types */
typedef uint8_t u8;
typedef uint16_t u16;
typedef uint32_t u32;
typedef uint64_t u64;
typedef int8_t s8;
typedef int16_t s16;
typedef int32_t s32;
typedef int64_t s64;
#define DATA_SIZE 512
#define METADATA_SIZE 8
#define SECTOR_SIZE 520

struct sector_520 {
    uint8_t data[DATA_SIZE];
    uint32_t checksum;
    uint16_t disk_id;
    uint16_t sector_num;
};

"""

TEST_HARNESS = """
int main() {
    int passed = 0;
    struct sector_520 sector;
    uint8_t raw[SECTOR_SIZE];

    /* Test 1: Format sector */
    uint8_t data[] = "Hello";
    format_sector(&sector, data, 5, 1, 100);
    memcpy(raw, sector.data, DATA_SIZE);
    memcpy(raw + DATA_SIZE, &sector.checksum, 4);
    memcpy(raw + DATA_SIZE + 4, &sector.disk_id, 2);
    memcpy(raw + DATA_SIZE + 6, &sector.sector_num, 2);
    if (sector.disk_id == 1 && sector.sector_num == 100) {
        printf("Test 1 (format): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (format): FAIL\\n");
    }

    /* Test 2: Parse sector */
    struct sector_520 parsed;
    if (parse_sector(raw, &parsed) && parsed.disk_id == 1 && parsed.sector_num == 100) {
        printf("Test 2 (parse): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (parse): FAIL\\n");
    }

    /* Test 3: Verify correct location */
    bool cs_ok, loc_ok;
    if (verify_sector(&sector, 1, 100, &cs_ok, &loc_ok) && cs_ok && loc_ok) {
        printf("Test 3 (verify correct): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (verify correct): FAIL\\n");
    }

    /* Test 4: Detect misdirected write */
    verify_sector(&sector, 2, 100, &cs_ok, &loc_ok);
    if (!loc_ok) {
        printf("Test 4 (misdirected): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (misdirected): FAIL\\n");
    }

    printf("Score: %d/4\\n", passed);
    return passed == 4 ? 0 : 1;
}
"""

def extract_c_code(response: str) -> str:
    """Extract C code from markdown code blocks or raw text."""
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


def evaluate_llm_response(response: Response_structure) -> tuple:
    """Evaluate the student's C code implementation."""
    student_code = extract_c_code(response.code)

    full_code = HEADER_CODE + '\n' + student_code + '\n' + TEST_HARNESS

    with tempfile.TemporaryDirectory() as tmpdir:
        src_file = os.path.join(tmpdir, 'solution.c')
        exe_file = os.path.join(tmpdir, 'solution')

        with open(src_file, 'w') as f:
            f.write(full_code)

        compile_result = subprocess.run(
            ['gcc', '-o', exe_file, src_file, '-lm'],
            capture_output=True,
            text=True,
            timeout=30
        )

        if compile_result.returncode != 0:
            _score = 0.0
            _passed = _score >= 0.5
            _detailed = {
                "score": 0.0,
                "compiled": False,
                "error": compile_result.stderr
            }
            return (_passed, _detailed, _score, None)

        try:
            run_result = subprocess.run(
                [exe_file],
                capture_output=True,
                text=True,
                timeout=30
            )
            output = run_result.stdout

            score_match = re.search(r'Score:\s*(\d+)/(\d+)', output)
            if score_match:
                passed = int(score_match.group(1))
                total = int(score_match.group(2))
                _score = passed / total
                _passed = _score >= 0.5
                _detailed = {
                    "score": passed / total,
                    "passed": passed,
                    "total": total,
                    "compiled": True,
                    "output": output
                }
                return (_passed, _detailed, _score, None)
            else:
                _score = 0.0
                _passed = _score >= 0.5
                _detailed = {
                    "score": 0.0,
                    "compiled": True,
                    "error": "Could not parse score from output",
                    "output": output
                }
                return (_passed, _detailed, _score, None)
        except subprocess.TimeoutExpired:
            _score = 0.0
            _passed = _score >= 0.5
            _detailed = {
                "score": 0.0,
                "compiled": True,
                "error": "Execution timed out"
            }
            return (_passed, _detailed, _score, None)
        except Exception as e:
            _score = 0.0
            _passed = _score >= 0.5
            _detailed = {
                "score": 0.0,
                "compiled": True,
                "error": str(e)
            }
            return (_passed, _detailed, _score, None)




if __name__ == "__main__":
    # Test placeholder
    pass
