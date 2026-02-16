#!/usr/bin/env python3
"""
Evaluation script for: FSCK Directory Entry Corruption
"""

import subprocess
import tempfile
import re

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from output_structure import Response_structure


HEADER_CODE = '''
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdbool.h>

#define MAX_ENTRIES 64
#define NAME_LEN 32

struct dir_entry {
    char name[NAME_LEN];
    int inode;
    bool valid;
};

struct directory_checker {
    int inode_id;
    int parent_inode;
    struct dir_entry entries[MAX_ENTRIES];
    int entry_count;
    bool inode_allocated[1024];
};
'''

TEST_HARNESS = '''
int main() {
    int passed = 0, total = 4;

    printf("Test 1: Detect wrong parent... ");
    {
        struct directory_checker dc;
        dir_checker_init(&dc, 100, 2);
        dir_checker_add_entry(&dc, "..", 50);
        if (dir_checker_check(&dc) > 0) { printf("PASS\\n"); passed++; }
        else printf("FAIL\\n");
    }

    printf("Test 2: Detect entry to free inode... ");
    {
        struct directory_checker dc;
        dir_checker_init(&dc, 100, 2);
        dir_checker_add_entry(&dc, "..", 2);
        dir_checker_add_entry(&dc, "file.txt", 999);
        dir_checker_set_inode_state(&dc, 999, false);
        if (dir_checker_check(&dc) > 0) { printf("PASS\\n"); passed++; }
        else printf("FAIL\\n");
    }

    printf("Test 3: Fix parent pointer... ");
    {
        struct directory_checker dc;
        dir_checker_init(&dc, 100, 2);
        dir_checker_add_entry(&dc, "..", 50);
        dir_checker_fix(&dc);
        bool found_correct = false;
        for (int i = 0; i < dc.entry_count; i++) {
            if (strcmp(dc.entries[i].name, "..") == 0 && dc.entries[i].inode == 2)
                found_correct = true;
        }
        if (found_correct) { printf("PASS\\n"); passed++; }
        else printf("FAIL\\n");
    }

    printf("Test 4: Remove invalid entry... ");
    {
        struct directory_checker dc;
        dir_checker_init(&dc, 100, 2);
        dir_checker_add_entry(&dc, "bad.txt", 888);
        dir_checker_set_inode_state(&dc, 888, false);
        dir_checker_fix(&dc);
        bool found = false;
        for (int i = 0; i < dc.entry_count; i++) {
            if (strcmp(dc.entries[i].name, "bad.txt") == 0 && dc.entries[i].valid)
                found = true;
        }
        if (!found) { printf("PASS\\n"); passed++; }
        else printf("FAIL\\n");
    }

    printf("\\nScore: %d/%d\\n", passed, total);
    return 0;
}
'''

MCQ_ANSWERS = ["B", "B"]

def extract_c_code(response: str) -> str:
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
    
    results = {"mcq_score": 0.0, "code_score": 0.0}

    results["mcq_score"] = check_mcq_answer(response.answer)

    student_code = extract_c_code(response.code)
    if not student_code.strip():
        _score = results["mcq_score"]
        _passed = _score >= 0.5
        return (_passed, {"score": results["mcq_score"], "mcq_score": results["mcq_score"], "compiled": False, "error": "No code found"}, _score, None)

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
            _score = results["mcq_score"]
            _passed = _score >= 0.5
            return (_passed, {"score": results["mcq_score"], "mcq_score": results["mcq_score"], "compiled": False, "error": compile_result.stderr}, _score, None)

        try:
            run_result = subprocess.run([exe_file], capture_output=True, text=True, timeout=30)
            output = run_result.stdout
            score_match = re.search(r'Score:\s*(\d+)/(\d+)', output)
            if score_match:
                passed = int(score_match.group(1))
                total = int(score_match.group(2))
                code_score = passed / total
                final_score = (results["mcq_score"]) + (0.7 * code_score)
                _score = final_score
                _passed = _score >= 0.5
                return (_passed, {"score": final_score, "mcq_score": results["mcq_score"], "code_passed": passed, "code_total": total, "compiled": True, "output": output}, _score, None)
            _score = results["mcq_score"]
            _passed = _score >= 0.5
            return (_passed, {"score": results["mcq_score"], "mcq_score": results["mcq_score"], "compiled": True, "error": "Could not parse score", "output": output}, _score, None)
        except subprocess.TimeoutExpired:
            _score = results["mcq_score"]
            _passed = _score >= 0.5
            return (_passed, {"score": results["mcq_score"], "mcq_score": results["mcq_score"], "compiled": True, "error": "Execution timed out"}, _score, None)
        except Exception as e:
            _score = results["mcq_score"]
            _passed = _score >= 0.5
            return (_passed, {"score": results["mcq_score"], "mcq_score": results["mcq_score"], "compiled": True, "error": str(e)}, _score, None)


if __name__ == "__main__":
    test_response = "B"
    result = evaluate(test_response)
    print(f"Test result: {result}")
