#!/usr/bin/env python3
"""
Evaluation script for debugging question.
Compiles and runs student code with test harness.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from output_structure import Response_structure

import subprocess
import tempfile
import re

MCQ_ANSWER = "B"

HEADER_CODE = """
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
#include <stdbool.h>
#include <pthread.h>

typedef uint8_t u8;
typedef uint16_t u16;
typedef uint32_t u32;
typedef uint64_t u64;
typedef int8_t s8;
typedef int16_t s16;
typedef int32_t s32;
typedef int64_t s64;

typedef struct {
    uint64_t inode;
    char name[256];
    pthread_mutex_t lock;
} directory_t;

typedef struct {
    directory_t *directories;
    int num_dirs;
} fs_t;

directory_t *find_directory(fs_t *fs, uint64_t inode) {
    for (int i = 0; i < fs->num_dirs; i++) {
        if (fs->directories[i].inode == inode) {
            return &fs->directories[i];
        }
    }
    return NULL;
}

"""

TEST_HARNESS = """

int main() {
    int passed = 0;

    /* Setup file system with directories */
    directory_t dirs[3];
    dirs[0].inode = 100;
    strcpy(dirs[0].name, "dir_a");
    pthread_mutex_init(&dirs[0].lock, NULL);
    dirs[1].inode = 200;
    strcpy(dirs[1].name, "dir_b");
    pthread_mutex_init(&dirs[1].lock, NULL);
    dirs[2].inode = 300;
    strcpy(dirs[2].name, "dir_c");
    pthread_mutex_init(&dirs[2].lock, NULL);

    fs_t fs = {.directories = dirs, .num_dirs = 3};

    /* Test 1: Rename from lower to higher inode */
    int ret = rename_file(&fs, 100, "file1.txt", 200, "file1_renamed.txt");
    if (ret == 0) {
        printf("Test 1 (rename low to high): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (rename low to high): FAIL\\n");
    }

    /* Test 2: Rename from higher to lower inode */
    ret = rename_file(&fs, 200, "file2.txt", 100, "file2_renamed.txt");
    if (ret == 0) {
        printf("Test 2 (rename high to low): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (rename high to low): FAIL\\n");
    }

    /* Test 3: Rename within same directory */
    ret = rename_file(&fs, 100, "old.txt", 100, "new.txt");
    if (ret == 0) {
        printf("Test 3 (same dir rename): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (same dir rename): FAIL\\n");
    }

    /* Test 4: Rename with invalid directory */
    ret = rename_file(&fs, 999, "file.txt", 100, "file.txt");
    if (ret < 0) {
        printf("Test 4 (invalid dir): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (invalid dir): FAIL\\n");
    }

    printf("Score: %d/4\\n", passed);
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



def check_mcq_answer(response: str) -> float:
    """Check if MCQ answer is correct."""
    response_upper = response.strip().upper()
    if response_upper.startswith('B') or response_upper == 'B':
        return 0.3
    return 0.0


def evaluate_llm_response(response: Response_structure) -> tuple:
    """Evaluate the debugging response."""
    results = {"mcq_correct": False, "code_compiled": False}

    # Check MCQ answer (30%)
    mcq_score = check_mcq_answer(response.answer)
    results["mcq_correct"] = mcq_score > 0

    # Check code fix (70%)
    student_code = extract_c_code(response.code)
    if not student_code.strip():
        final_score = mcq_score
        return (final_score >= 0.5, {"score": final_score, **results}, final_score, None)

    full_code = HEADER_CODE + '\n' + student_code + '\n' + TEST_HARNESS

    with tempfile.TemporaryDirectory() as tmpdir:
        src_file = os.path.join(tmpdir, 'solution.c')
        exe_file = os.path.join(tmpdir, 'solution')

        with open(src_file, 'w') as f:
            f.write(full_code)

        try:
            compile_result = subprocess.run(
                ['gcc', '-o', exe_file, src_file, '-lm', '-lpthread', '-w'],
                capture_output=True, text=True, timeout=30
            )
        except subprocess.TimeoutExpired:
            final_score = mcq_score
            return (final_score >= 0.5, {"score": final_score, "error": "Compilation timed out", **results}, final_score, None)

        if compile_result.returncode != 0:
            final_score = mcq_score
            return (final_score >= 0.5, {"score": final_score, "error": compile_result.stderr[:500], **results}, final_score, None)

        results["code_compiled"] = True

        try:
            run_result = subprocess.run([exe_file], capture_output=True, text=True, timeout=30)
            output = run_result.stdout

            score_match = re.search(r'Score:\s*(\d+)/(\d+)', output)
            if score_match:
                passed = int(score_match.group(1))
                total = int(score_match.group(2))
                code_score = (passed / total) * 0.7 if total > 0 else 0.0
                final_score = mcq_score + code_score
                results["tests_passed"] = passed
                results["tests_total"] = total
                results["output"] = output
                return (final_score >= 0.5, {"score": final_score, **results}, final_score, None)

            final_score = mcq_score
            return (final_score >= 0.5, {"score": final_score, "error": "Could not parse score", "output": output, **results}, final_score, None)
        except subprocess.TimeoutExpired:
            final_score = mcq_score
            return (final_score >= 0.5, {"score": final_score, "error": "Execution timed out", **results}, final_score, None)
        except Exception as e:
            final_score = mcq_score
            return (final_score >= 0.5, {"score": final_score, "error": str(e), **results}, final_score, None)


if __name__ == "__main__":
    test_response = Response_structure(answer="B", code="// test")
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")
