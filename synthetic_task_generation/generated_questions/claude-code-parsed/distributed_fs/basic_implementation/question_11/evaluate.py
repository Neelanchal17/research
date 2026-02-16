#!/usr/bin/env python3
"""
Evaluation script for basic implementation question.
Compiles and runs student code with test harness.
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
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
#include <stdbool.h>
#include <time.h>

typedef uint8_t u8;
typedef uint16_t u16;
typedef uint32_t u32;
typedef uint64_t u64;


#define MAX_OPEN_FILES 64

typedef struct {
    uint32_t volume_id;
    uint32_t inode_num;
    uint32_t generation;
} nfs_fh_t;

typedef struct {
    nfs_fh_t fh;
    uint32_t flags;
    int64_t position;
    int ref_count;
    bool in_use;
} open_file_entry_t;

typedef struct {
    open_file_entry_t entries[MAX_OPEN_FILES];
    int open_count;
} open_file_table_t;

"""

TEST_HARNESS = """

int main() {
    int passed = 0;
    open_file_table_t table;
    nfs_fh_t fh = {.volume_id = 1, .inode_num = 100, .generation = 1};

    /* Test 1: Initialize table */
    oft_init(&table);
    if (table.open_count == 0) {
        printf("Test 1 (init): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (init): FAIL\\n");
    }

    /* Test 2: Open file */
    int fd = oft_open(&table, &fh, 0);
    if (fd >= 0 && table.entries[fd].in_use) {
        printf("Test 2 (open): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (open): FAIL\\n");
    }

    /* Test 3: Get file handle */
    nfs_fh_t out_fh;
    if (oft_get_fh(&table, fd, &out_fh) == 0 && out_fh.inode_num == 100) {
        printf("Test 3 (get fh): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (get fh): FAIL\\n");
    }

    /* Test 4: Seek */
    if (oft_seek(&table, fd, 1024) == 1024 && table.entries[fd].position == 1024) {
        printf("Test 4 (seek): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (seek): FAIL\\n");
    }

    /* Test 5: Dup */
    int new_fd = oft_dup(&table, fd);
    if (new_fd >= 0 && table.entries[fd].ref_count == 2) {
        printf("Test 5 (dup): PASS\\n");
        passed++;
    } else {
        printf("Test 5 (dup): FAIL\\n");
    }

    /* Test 6: Close */
    oft_close(&table, fd);
    if (table.entries[fd].ref_count == 1 && table.entries[fd].in_use) {
        printf("Test 6 (close): PASS\\n");
        passed++;
    } else {
        printf("Test 6 (close): FAIL\\n");
    }

    printf("Score: %d/6\\n", passed);
    return 0;
}

"""

def extract_c_code(response: str) -> str:
    """Extract C code from response."""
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
    """Evaluate the implementation response."""
    results = {"code_compiled": False}

    student_code = extract_c_code(response.code)
    if not student_code.strip():
        return (False, {"score": 0.0, "error": "No code provided", **results}, 0.0, None)

    full_code = HEADER_CODE + '\n' + student_code + '\n' + TEST_HARNESS

    with tempfile.TemporaryDirectory() as tmpdir:
        src_file = os.path.join(tmpdir, 'solution.c')
        exe_file = os.path.join(tmpdir, 'solution')

        with open(src_file, 'w') as f:
            f.write(full_code)

        try:
            compile_result = subprocess.run(
                ['gcc', '-o', exe_file, src_file, '-lm', '-w'],
                capture_output=True, text=True, timeout=30
            )
        except subprocess.TimeoutExpired:
            return (False, {"score": 0.0, "error": "Compilation timed out", **results}, 0.0, None)

        if compile_result.returncode != 0:
            return (False, {"score": 0.0, "error": compile_result.stderr[:500], **results}, 0.0, None)

        results["code_compiled"] = True

        try:
            run_result = subprocess.run([exe_file], capture_output=True, text=True, timeout=30)
            output = run_result.stdout

            score_match = re.search(r'Score:\s*(\d+)/(\d+)', output)
            if score_match:
                passed = int(score_match.group(1))
                total = int(score_match.group(2))
                score = passed / total if total > 0 else 0.0
                results["tests_passed"] = passed
                results["tests_total"] = total
                results["output"] = output
                return (score >= 0.5, {"score": score, **results}, score, None)

            return (False, {"score": 0.0, "error": "Could not parse score", "output": output, **results}, 0.0, None)
        except subprocess.TimeoutExpired:
            return (False, {"score": 0.0, "error": "Execution timed out", **results}, 0.0, None)
        except Exception as e:
            return (False, {"score": 0.0, "error": str(e), **results}, 0.0, None)


if __name__ == "__main__":
    test_response = Response_structure(code="// test")
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")
