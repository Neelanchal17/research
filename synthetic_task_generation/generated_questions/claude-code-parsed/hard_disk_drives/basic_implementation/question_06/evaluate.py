#!/usr/bin/env python3
"""
Evaluation script for: CHS to LBA Address Converter
Compiles and runs the student's C code with the test harness.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import subprocess
import tempfile
import re

from output_structure import Response_structure



TEST_HARNESS = '''
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>


typedef struct {
    int cylinders;
    int heads;
    int sectors_per_track;
} DiskAddressConverter;

// === __STUDENT_CODE__ ===

int main(void) {
    int passed = 0;
    int total = 8;

    DiskAddressConverter conv;
    addr_conv_init(&conv, 1024, 16, 63);

    // CHS to LBA tests
    if (addr_conv_chs_to_lba(&conv, 0, 0, 1) == 0) {
        printf("Test 1 (CHS 0,0,1 -> LBA 0): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (CHS 0,0,1 -> LBA 0): FAIL\\n");
    }

    if (addr_conv_chs_to_lba(&conv, 0, 0, 63) == 62) {
        printf("Test 2 (CHS 0,0,63 -> LBA 62): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (CHS 0,0,63 -> LBA 62): FAIL\\n");
    }

    if (addr_conv_chs_to_lba(&conv, 0, 1, 1) == 63) {
        printf("Test 3 (CHS 0,1,1 -> LBA 63): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (CHS 0,1,1 -> LBA 63): FAIL\\n");
    }

    if (addr_conv_chs_to_lba(&conv, 1, 0, 1) == 1008) {
        printf("Test 4 (CHS 1,0,1 -> LBA 1008): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (CHS 1,0,1 -> LBA 1008): FAIL\\n");
    }

    if (addr_conv_chs_to_lba(&conv, 100, 5, 32) == 101146) {
        printf("Test 5 (CHS 100,5,32 -> LBA 101146): PASS\\n");
        passed++;
    } else {
        printf("Test 5 (CHS 100,5,32 -> LBA 101146): FAIL\\n");
    }

    // LBA to CHS tests
    int c, h, s;
    if (addr_conv_lba_to_chs(&conv, 0, &c, &h, &s) == 0 && c == 0 && h == 0 && s == 1) {
        printf("Test 6 (LBA 0 -> CHS 0,0,1): PASS\\n");
        passed++;
    } else {
        printf("Test 6 (LBA 0 -> CHS 0,0,1): FAIL\\n");
    }

    if (addr_conv_lba_to_chs(&conv, 63, &c, &h, &s) == 0 && c == 0 && h == 1 && s == 1) {
        printf("Test 7 (LBA 63 -> CHS 0,1,1): PASS\\n");
        passed++;
    } else {
        printf("Test 7 (LBA 63 -> CHS 0,1,1): FAIL\\n");
    }

    if (addr_conv_lba_to_chs(&conv, 1008, &c, &h, &s) == 0 && c == 1 && h == 0 && s == 1) {
        printf("Test 8 (LBA 1008 -> CHS 1,0,1): PASS\\n");
        passed++;
    } else {
        printf("Test 8 (LBA 1008 -> CHS 1,0,1): FAIL\\n");
    }

    printf("\\nScore: %d/%d\\n", passed, total);
    return (passed == total) ? 0 : 1;
}

'''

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
    """Evaluate the LLM response and return (passed, details, score, None)."""
    # Extract code from response
    response_text = response.code

    # Call the original evaluate logic
    result = _evaluate_impl(response_text)
    score = result.get("score", 0.0)
    passed = score >= 0.5
    return (passed, result, score, None)


def _evaluate_impl(response: str) -> dict:
    """Evaluate the student's C code implementation."""
    student_code = extract_c_code(response)
    # Replace the placeholder with student code
    full_code = TEST_HARNESS.replace('// === __STUDENT_CODE__ ===', student_code)

    with tempfile.TemporaryDirectory() as tmpdir:
        src_file = os.path.join(tmpdir, 'solution.c')
        exe_file = os.path.join(tmpdir, 'solution')

        with open(src_file, 'w') as f:
            f.write(full_code)

        compile_result = subprocess.run(
            ['gcc', '-o', exe_file, src_file, '-lm'],
            capture_output=True, text=True, timeout=30
        )

        if compile_result.returncode != 0:
            return {"score": 0.0, "compiled": False, "error": compile_result.stderr}

        try:
            run_result = subprocess.run(
                [exe_file], capture_output=True, text=True, timeout=30
            )
            output = run_result.stdout
            score_match = re.search(r'Score:\s*(\d+)/(\d+)', output)
            if score_match:
                passed = int(score_match.group(1))
                total = int(score_match.group(2))
                return {"score": passed / total, "passed": passed, "total": total, "compiled": True, "output": output}
            return {"score": 0.0, "compiled": True, "error": "Could not parse score", "output": output}
        except subprocess.TimeoutExpired:
            return {"score": 0.0, "compiled": True, "error": "Execution timed out"}
        except Exception as e:
            return {"score": 0.0, "compiled": True, "error": str(e)}



if __name__ == "__main__":
    # Test with a sample response
    pass
