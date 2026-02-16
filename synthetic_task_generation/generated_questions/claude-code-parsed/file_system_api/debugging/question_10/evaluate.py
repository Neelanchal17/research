#!/usr/bin/env python3
"""
Evaluation script for debugging question 10: Directory Empty Check Bug
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from output_structure import Response_structure

import re
import subprocess
import tempfile

MCQ_ANSWER = "B"

TEST_HARNESS = """
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdbool.h>
#include <stdint.h>

#define MAX_ENTRIES 100
#define MAX_NAME 256

typedef struct directory {
    char names[MAX_ENTRIES][MAX_NAME];
    int32_t count;
} directory_t;

void init_dir(directory_t *dir) {
    memset(dir, 0, sizeof(*dir));
}

void add_entry(directory_t *dir, const char *name) {
    if (dir->count < MAX_ENTRIES) {
        strcpy(dir->names[dir->count++], name);
    }
}

/* Student code */
__STUDENT_CODE__

int main() {
    int passed = 0;
    directory_t dir;

    /* Test 1: Empty directory (no entries at all) - should be considered empty */
    init_dir(&dir);
    if (is_dir_empty(&dir) == true) {
        printf("Test 1 (truly empty): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (truly empty): FAIL\\n");
    }

    /* Test 2: Directory with only . and .. - should be considered empty */
    init_dir(&dir);
    add_entry(&dir, ".");
    add_entry(&dir, "..");
    if (is_dir_empty(&dir) == true) {
        printf("Test 2 (only . and ..): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (only . and ..): FAIL\\n");
    }

    /* Test 3: Directory with . and .. and one file - not empty */
    init_dir(&dir);
    add_entry(&dir, ".");
    add_entry(&dir, "..");
    add_entry(&dir, "file.txt");
    if (is_dir_empty(&dir) == false) {
        printf("Test 3 (has file): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (has file): FAIL\\n");
    }

    /* Test 4: count_real_entries should skip both . and .. */
    init_dir(&dir);
    add_entry(&dir, ".");
    add_entry(&dir, "..");
    add_entry(&dir, "a");
    add_entry(&dir, "b");
    int real_count = count_real_entries(&dir);
    if (real_count == 2) {
        printf("Test 4 (count_real_entries): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (count_real_entries): FAIL (got %d, expected 2)\\n", real_count);
    }

    printf("Score: %d/4\\n", passed);
    return passed == 4 ? 0 : 1;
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
    """Evaluate the response and return a tuple (passed, details, score, None)."""
    line_score = check_mcq_answer(response.answer)

    student_code = extract_c_code(response.code)
    if not student_code.strip():
        score = line_score
        return (score >= 0.5, {"score": score, "line_score": line_score, "compiled": False, "error": "No code found"}, score, None)

    full_code = TEST_HARNESS.replace("__STUDENT_CODE__", student_code)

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
            score = line_score
            return (score >= 0.5, {"score": score, "line_score": line_score, "compiled": False, "error": "Compilation timed out"}, score, None)

        if compile_result.returncode != 0:
            score = line_score + 0.2
            return (score >= 0.5, {"score": score, "line_score": line_score, "compiled": False, "error": compile_result.stderr[:500]}, score, None)

        try:
            run_result = subprocess.run([exe_file], capture_output=True, text=True, timeout=30)
            output = run_result.stdout

            score_match = re.search(r'Score:\s*(\d+)/(\d+)', output)
            if score_match:
                tests_passed = int(score_match.group(1))
                total = int(score_match.group(2))
                code_score = 0.2 + 0.5 * (tests_passed / total) if total > 0 else 0.2
                score = line_score + code_score
                return (score >= 0.5, {"score": score, "line_score": line_score, "compiled": True, "passed": tests_passed, "total": total, "output": output}, score, None)

            score = line_score + 0.2
            return (score >= 0.5, {"score": score, "line_score": line_score, "compiled": True, "error": "Could not parse score", "output": output}, score, None)
        except subprocess.TimeoutExpired:
            score = line_score + 0.2
            return (score >= 0.5, {"score": score, "line_score": line_score, "compiled": True, "error": "Execution timed out"}, score, None)
        except Exception as e:
            score = line_score + 0.2
            return (score >= 0.5, {"score": score, "line_score": line_score, "compiled": True, "error": str(e)}, score, None)


if __name__ == "__main__":
    test_response = Response_structure(
        answer="B",
        code='''bool is_dir_empty(directory_t *dir) {
    return count_real_entries(dir) == 0;
}

int32_t count_real_entries(directory_t *dir) {
    int32_t count = 0;
    int32_t i;
    for (i = 0; i < dir->count; i++) {
        /* Skip both . and .. */
        if (strcmp(dir->names[i], ".") != 0 && strcmp(dir->names[i], "..") != 0) {
            count++;
        }
    }
    return count;
}'''
    )
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")
