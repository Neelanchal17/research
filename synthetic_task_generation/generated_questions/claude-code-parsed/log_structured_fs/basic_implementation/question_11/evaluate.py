#!/usr/bin/env python3
"""
Evaluation script for: Basic Implementation Question 11: Roll Forward Recovery
Compiles and runs the student's C code with the test harness.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from output_structure import Response_structure
import re
import subprocess
import tempfile


HEADER_CODE = '''
#include <stdio.h>
#include <stdint.h>
#include <stdbool.h>
#include <stddef.h>
#include <string.h>

#define SEGMENT_MAGIC 0x4C465330

typedef struct {
    uint32_t magic;
    uint32_t seq_num;
    uint32_t checksum;
    uint32_t num_blocks;
} SegmentHeader;

typedef struct {
    size_t segment_size;
    size_t block_size;
    size_t header_size;
} RecoveryContext;

/* Function prototypes */
bool recovery_parse_header(const uint8_t *segment, SegmentHeader *hdr);
'''

TEST_HARNESS = '''
int main(){
    int passed = 0;
    RecoveryContext rc;
    recovery_init(&rc, 4096, 512);

    /* Test 1: Checksum calculation */
    uint8_t data[] = {1, 2, 3, 4};
    if (recovery_checksum(data, 4) == 10) {
        printf("Test 1 (checksum): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (checksum): FAIL\\n");
    }

    /* Test 2: Create header */
    SegmentHeader hdr;
    recovery_create_header(&hdr, 5, 1000, 3);
    if (hdr.magic == SEGMENT_MAGIC && hdr.seq_num == 5 &&
        hdr.checksum == 1000 && hdr.num_blocks == 3) {
        printf("Test 2 (create header): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (create header): FAIL\\n");
    }

    /* Test 3: Validate valid segment */
    uint8_t segment[4096];
    memset(segment, 0x10, sizeof(segment));
    uint32_t data_checksum = recovery_checksum(segment + 16, 3 * 512);
    SegmentHeader *seg_hdr = (SegmentHeader*)segment;
    seg_hdr->magic = SEGMENT_MAGIC;
    seg_hdr->seq_num = 1;
    seg_hdr->checksum = data_checksum;
    seg_hdr->num_blocks = 3;
    if (recovery_validate_segment(&rc, segment, 1)) {
        printf("Test 3 (validate valid): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (validate valid): FAIL\\n");
    }

    /* Test 4: Invalid magic */
    seg_hdr->magic = 0xBAD;
    if (!recovery_validate_segment(&rc, segment, 1)) {
        printf("Test 4 (bad magic): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (bad magic): FAIL\\n");
    }

    /* Test 5: Wrong sequence */
    seg_hdr->magic = SEGMENT_MAGIC;
    if (!recovery_validate_segment(&rc, segment, 2)) {
        printf("Test 5 (wrong seq): PASS\\n");
        passed++;
    } else {
        printf("Test 5 (wrong seq): FAIL\\n");
    }

    /* Test 6: Parse header */
    seg_hdr->magic = SEGMENT_MAGIC;
    seg_hdr->seq_num = 10;
    SegmentHeader parsed;
    if (recovery_parse_header(segment, &parsed) && parsed.seq_num == 10) {
        printf("Test 6 (parse header): PASS\\n");
        passed++;
    } else {
        printf("Test 6 (parse header): FAIL\\n");
    }

    printf("Score: %d/6\\n", passed);
    return passed == 6 ? 0 : 1;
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
    response_str = response.code

    """Evaluate the student's C code implementation."""
    student_code = extract_c_code(response_str)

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
            result_score = 0.0
            passed = result_score >= 0.5
            return (passed, {"score": result_score}, result_score, None)

        try:
            run_result = subprocess.run(
                [exe_file], capture_output=True, text=True, timeout=30
            )
            output = run_result.stdout

            score_match = re.search(r'Score:\s*(\d+)/(\d+)', output)
            if score_match:
                passed = int(score_match.group(1))
                total = int(score_match.group(2))
                result_score = passed / total
                passed = result_score >= 0.5
                return (passed, {"score": result_score}, result_score, None)
            result_score = 0.0
            passed = result_score >= 0.5
            return (passed, {"score": result_score}, result_score, None)
        except subprocess.TimeoutExpired:
            result_score = 0.0
            passed = result_score >= 0.5
            return (passed, {"score": result_score}, result_score, None)
        except Exception as e:
            result_score = 0.0
            passed = result_score >= 0.5
            return (passed, {"score": result_score}, result_score, None)


if __name__ == "__main__":
    # Simple test
    test_response = Response_structure(code="test code")
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")
