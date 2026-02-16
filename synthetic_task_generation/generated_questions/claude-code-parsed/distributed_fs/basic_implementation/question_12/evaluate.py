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


#define MAX_MOUNTS 16
#define MAX_PATH 256

typedef enum { FS_LOCAL, FS_NFS, FS_AFS } fs_type_t;

typedef struct {
    char mount_point[MAX_PATH];
    fs_type_t fs_type;
    char server[64];
    char export_path[MAX_PATH];
    bool mounted;
} mount_entry_t;

typedef struct {
    mount_entry_t mounts[MAX_MOUNTS];
    int mount_count;
} mount_table_t;

"""

TEST_HARNESS = """

int main() {
    int passed = 0;
    mount_table_t table;
    char mount_point[MAX_PATH], server[64], export_path[MAX_PATH];

    /* Test 1: Initialize table */
    mount_init(&table);
    if (table.mount_count == 0) {
        printf("Test 1 (init): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (init): FAIL\\n");
    }

    /* Test 2: Add NFS mount */
    if (mount_add(&table, "/mnt/nfs", FS_NFS, "server1", "/export") == 0) {
        printf("Test 2 (add): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (add): FAIL\\n");
    }

    /* Test 3: Lookup mount */
    fs_type_t fs = mount_lookup(&table, "/mnt/nfs/file.txt", mount_point);
    if (fs == FS_NFS && strcmp(mount_point, "/mnt/nfs") == 0) {
        printf("Test 3 (lookup): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (lookup): FAIL\\n");
    }

    /* Test 4: Check mount point */
    if (mount_is_mountpoint(&table, "/mnt/nfs") && !mount_is_mountpoint(&table, "/mnt/nfs/subdir")) {
        printf("Test 4 (is mountpoint): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (is mountpoint): FAIL\\n");
    }

    /* Test 5: Get NFS info */
    if (mount_get_nfs_info(&table, "/mnt/nfs", server, export_path) == 0 &&
        strcmp(server, "server1") == 0 && strcmp(export_path, "/export") == 0) {
        printf("Test 5 (get info): PASS\\n");
        passed++;
    } else {
        printf("Test 5 (get info): FAIL\\n");
    }

    /* Test 6: Unmount */
    if (mount_remove(&table, "/mnt/nfs") == 0 && !mount_is_mountpoint(&table, "/mnt/nfs")) {
        printf("Test 6 (unmount): PASS\\n");
        passed++;
    } else {
        printf("Test 6 (unmount): FAIL\\n");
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
