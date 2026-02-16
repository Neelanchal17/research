#!/usr/bin/env python3
"""
Evaluation script for debugging question 12: Hard Link Count Underflow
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

struct inode {
    int nlink;
    bool in_use;
    uint8_t data[256];
};

/* Student code */
__STUDENT_CODE__

int main() {
    int passed = 0;
    struct inode node;

    /* Test 1: Basic link/unlink */
    inode_init(&node);
    if (node.nlink == 1 && node.in_use == true) {
        printf("Test 1 (init): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (init): FAIL\\n");
    }

    /* Test 2: Link increments, unlink decrements */
    inode_init(&node);
    inode_link(&node);
    if (node.nlink == 2) {
        int ret = inode_unlink(&node);
        if (ret == 1 && node.nlink == 1) {
            printf("Test 2 (link/unlink): PASS\\n");
            passed++;
        } else {
            printf("Test 2 (link/unlink): FAIL\\n");
        }
    } else {
        printf("Test 2 (link/unlink): FAIL\\n");
    }

    /* Test 3: Unlink to zero triggers should_free */
    inode_init(&node);  /* nlink = 1 */
    inode_unlink(&node);  /* nlink = 0 */
    if (inode_should_free(&node) == true && node.nlink == 0) {
        printf("Test 3 (should free): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (should free): FAIL\\n");
    }

    /* Test 4: Underflow protection - unlink when already 0 should not go negative */
    inode_init(&node);
    node.nlink = 0;  /* Simulate already unlinked */
    int ret = inode_unlink(&node);
    /* After attempted underflow, nlink should not be negative */
    /* Return value should indicate error or nlink should remain >= 0 */
    if (node.nlink >= 0) {
        printf("Test 4 (underflow protection): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (underflow protection): FAIL (nlink=%d)\\n", node.nlink);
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
        code='''void inode_init(struct inode *inode) {
    inode->nlink = 1;  /* Initial link (from directory entry) */
    inode->in_use = true;
}

void inode_link(struct inode *inode) {
    inode->nlink++;
}

int inode_unlink(struct inode *inode) {
    /* Protect against underflow */
    if (inode->nlink <= 0) {
        return inode->nlink;  /* Already at 0 or below */
    }
    inode->nlink--;
    if (inode->nlink == 0) {
        inode->in_use = false;
    }
    return inode->nlink;
}

bool inode_should_free(struct inode *inode) {
    return inode->nlink == 0;
}'''
    )
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")
