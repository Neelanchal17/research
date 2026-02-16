#!/usr/bin/env python3
import sys
import os

# Add current directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from output_structure import Response_structure

"""
Evaluation script for: Debugging Question 6: struct device Register Access Width Bug
Debugging question with MCQ and code fix.
"""

import subprocess
import tempfile
import re

HEADER_CODE = '''
#include <stdio.h>
#include <stdint.h>
#include <string.h>

#define CONFIG_OFFSET 0x100

static uint8_t fake_mmio[0x200];
static int write_count = 0;
static int last_write_size = 0;
static uint32_t written_value = 0;

struct device {
    uintptr_t base;
};

/* Intercept memory writes to track access patterns */
void record_write(int size, uint32_t value) {
    write_count++;
    last_write_size = size;
    written_value = value;
}

/* Student's fixed implementation - but we need to verify behavior */
'''

MCQ_ANSWER = "B"

TEST_HARNESS = '''
/* Wrapper to test the implementation */
void test_write_config(struct device *dev, uint32_t config) {
    write_count = 0;
    last_write_size = 0;
    written_value = 0;

    write_device_config(dev, config);

    /* Check the memory at CONFIG_OFFSET */
    volatile uint32_t *check = (uint32_t*)(dev->base + CONFIG_OFFSET);
    written_value = *check;
}

int main() {
    int passed = 0;

    /* Setup fake MMIO region */
    struct device dev = {(uintptr_t)fake_mmio};

    /* Test 1: Write value 0xDEADBEEF */
    memset(fake_mmio, 0, sizeof(fake_mmio));
    write_device_config(&dev, 0xDEADBEEF);
    uint32_t *result = (uint32_t*)(fake_mmio + CONFIG_OFFSET);
    if (*result == 0xDEADBEEF) {
        printf("Test 1 (write 0xDEADBEEF): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (write 0xDEADBEEF): FAIL (got 0x%X)\\n", *result);
    }

    /* Test 2: Write value 0x12345678 */
    memset(fake_mmio, 0, sizeof(fake_mmio));
    write_device_config(&dev, 0x12345678);
    if (*result == 0x12345678) {
        printf("Test 2 (write 0x12345678): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (write 0x12345678): FAIL (got 0x%X)\\n", *result);
    }

    /* Test 3: Write zero */
    memset(fake_mmio, 0xFF, sizeof(fake_mmio));
    write_device_config(&dev, 0x00000000);
    if (*result == 0x00000000) {
        printf("Test 3 (write zero): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (write zero): FAIL (got 0x%X)\\n", *result);
    }

    /* Test 4: Write all ones */
    memset(fake_mmio, 0, sizeof(fake_mmio));
    write_device_config(&dev, 0xFFFFFFFF);
    if (*result == 0xFFFFFFFF) {
        printf("Test 4 (write 0xFFFFFFFF): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (write 0xFFFFFFFF): FAIL (got 0x%X)\\n", *result);
    }

    /* Test 5: Multiple consecutive writes */
    write_device_config(&dev, 0xAAAAAAAA);
    write_device_config(&dev, 0x55555555);
    if (*result == 0x55555555) {
        printf("Test 5 (consecutive writes): PASS\\n");
        passed++;
    } else {
        printf("Test 5 (consecutive writes): FAIL (got 0x%X)\\n", *result);
    }

    printf("Score: %d/5\\n", passed);
    return passed == 5 ? 0 : 1;
}
'''

CORRECT_LINES = ['11', '14']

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


def check_mcq_answer(response: str) -> float:
    """Check if MCQ answer is correct."""
    response_upper = response.strip().upper()
    if response_upper.startswith('B') or response_upper == 'B':
        return 0.3
    return 0.0



def evaluate_llm_response(response: Response_structure) -> tuple:
    """Evaluate debugging answer: line identification + code fix."""
    # Extract the response field
    response_text = response.answer

    results = {"line_correct": False, "code_score": 0.0}

    # Check line identification (50% weight)
    results["line_correct"] = check_mcq_answer(response_text)

    # Check code fix (50% weight)
    student_code = extract_c_code(response.code)
    if not student_code.strip():
        line_score = 0.5 if results["line_correct"] else 0.0
        _score = line_score
        _passed = _score >= 0.5
        _result = {"score": line_score, "line_correct": results["line_correct"], "compiled": False, "error": "No code found"}
        return (_passed, _result, _score, None)

    full_code = HEADER_CODE + '\n' + student_code + '\n' + TEST_HARNESS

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
            line_score = 0.5 if results["line_correct"] else 0.0
            _score = line_score
            _passed = _score >= 0.5
            _result = {"score": line_score, "line_correct": results["line_correct"], "compiled": False, "error": compile_result.stderr}
            return (_passed, _result, _score, None)

        try:
            run_result = subprocess.run([exe_file], capture_output=True, text=True, timeout=30)
            output = run_result.stdout
            score_match = re.search(r'Score:\s*(\d+)/(\d+)', output)
            if score_match:
                passed = int(score_match.group(1))
                total = int(score_match.group(2))
                code_score = passed / total
                line_score = 0.5 if results["line_correct"] else 0.0
                final_score = line_score + (0.5 * code_score)
                _score = final_score
                _passed = _score >= 0.5
                _result = {"score": final_score, "line_correct": results["line_correct"], "code_passed": passed, "code_total": total, "compiled": True, "output": output}
                return (_passed, _result, _score, None)
            line_score = 0.5 if results["line_correct"] else 0.0
            _score = line_score
            _passed = _score >= 0.5
            _result = {"score": line_score, "line_correct": results["line_correct"], "compiled": True, "error": "Could not parse score", "output": output}
            return (_passed, _result, _score, None)
        except subprocess.TimeoutExpired:
            line_score = 0.5 if results["line_correct"] else 0.0
            _score = line_score
            _passed = _score >= 0.5
            _result = {"score": line_score, "line_correct": results["line_correct"], "compiled": True, "error": "Execution timed out"}
            return (_passed, _result, _score, None)
        except Exception as e:
            line_score = 0.5 if results["line_correct"] else 0.0
            _score = line_score
            _passed = _score >= 0.5
            _result = {"score": line_score, "line_correct": results["line_correct"], "compiled": True, "error": str(e)}
            return (_passed, _result, _score, None)


if __name__ == "__main__":
    test_response = Response_structure(
        answer="11",
        code='''
void write_device_config(struct device *dev, uint32_t config) {
/* Device requires single 32-bit write */
volatile uint32_t *reg = (uint32_t*)(dev->base + CONFIG_OFFSET);
*reg = config;
}
'''
    )
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")
