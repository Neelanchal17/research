#!/usr/bin/env python3
"""
Evaluation script for: Basic Implementation Question 7: File Read Path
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

#define BLOCK_SIZE 512
#define MAX_BLOCKS 16

typedef struct {
    uint32_t size;
    uint32_t num_blocks;
    int32_t block_pointers[MAX_BLOCKS];
} Inode;

typedef struct {
    int32_t imap_addr;
    uint32_t log_end;
} CRData;

typedef struct {
    uint8_t *disk;
    size_t disk_size;
    int32_t *imap;
    size_t imap_size;
    CRData cr;
} LFSReader;
'''

TEST_HARNESS = '''
int main(){
    int passed = 0;

/* Setup disk with test data */
    uint8_t disk[4096];
    memset(disk, 0, sizeof(disk));

    /* Place inode at block 1 (offset 512) */
    Inode *inode1 = (Inode*)(disk + 512);
    inode1->size = 100;
    inode1->num_blocks = 1;
    inode1->block_pointers[0] = 2;  /* Data at block 2 */

    /* Place data at block 2 (offset 1024) */
    memset(disk + 1024, 'A', 512);

    int32_t imap[10];
    memset(imap, -1, sizeof(imap));
    imap[1] = 1;  /* Inode 1 at block 1 */

    LFSReader r;
    reader_init(&r, disk, sizeof(disk), imap, 10);
    reader_set_cr(&r, 0, 100);

    /* Test 1: Read inode */
    Inode out;
    if (reader_read_inode(&r, 1, &out) != NULL && out.size == 100) {
        printf("Test 1 (read inode): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (read inode): FAIL\\n");
    }

    /* Test 2: Get file size */
    if (reader_get_file_size(&r, 1) == 100) {
        printf("Test 2 (file size): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (file size): FAIL\\n");
    }

    /* Test 3: Read file data */
    uint8_t buf[200];
    size_t bytes = reader_read_file(&r, 1, buf, 200);
    if (bytes == 100 && buf[0] == 'A') {
        printf("Test 3 (read file): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (read file): FAIL\\n");
    }

    /* Test 4: Non-existent file */
    if (reader_get_file_size(&r, 99) == -1) {
        printf("Test 4 (not found): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (not found): FAIL\\n");
    }

    /* Test 5: Read inode of non-existent */
    if (reader_read_inode(&r, 99, &out) == NULL) {
        printf("Test 5 (inode not found): PASS\\n");
        passed++;
    } else {
        printf("Test 5 (inode not found): FAIL\\n");
    }

    printf("Score: %d/5\\n", passed);
    return passed == 5 ? 0 : 1;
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
