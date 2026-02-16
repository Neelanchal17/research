#!/usr/bin/env python3
"""
Evaluation script for: struct block Reuse Race Condition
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

struct inode {
int data_block;
    int num_blocks;
};

struct fs {
void *journal;
    int *block_bitmap;
};

int revoke_calls = 0;
int revoked_blocks[10];
int data_write_before_commit = 0;
int commit_called = 0;

void journal_add_revoke(void *journal, int block_id) { revoked_blocks[revoke_calls++] = block_id; }
void journal_write_metadata(void *journal, void *m) {}
void journal_commit(void *journal) { commit_called = 1; }
struct inode * lookup(const char *p) { static struct inode i = {50, 1}; return &i; }
int alloc_block(struct fs *fs) { return 50; }
void free_block(struct fs *fs, int b) {}
struct inode * alloc_inode(struct fs *fs) { static struct inode i; return &i; }
void free_inode(struct fs *fs, struct inode *i) {}
void write_block(int b, void *d) { if (!commit_called) data_write_before_commit = 1; }
'''

TEST_HARNESS = '''
int main() {
    int passed = 0, total = 3;

    printf("Test 1: Revoke record added... ");
    {
        revoke_calls = 0; commit_called = 0; data_write_before_commit = 0;
        struct fs fs = {0};
        delete_and_create_file(&fs, "old", "new", (void*)"data");
        if (revoke_calls > 0) { printf("PASS\\n"); passed++; }
        else printf("FAIL (no revoke record)\\n");
    }

    printf("Test 2: Freed block revoked... ");
    {
        revoke_calls = 0;
        struct fs fs = {0};
        delete_and_create_file(&fs, "old", "new", (void*)"data");
        bool found = false;
        for (int i = 0; i < revoke_calls; i++) if (revoked_blocks[i] == 50) found = true;
        if (found) { printf("PASS\\n"); passed++; }
        else printf("FAIL (block 50 not revoked)\\n");
    }

    printf("Test 3: Data written before commit... ");
    {
        revoke_calls = 0; commit_called = 0; data_write_before_commit = 0;
        struct fs fs = {0};
        delete_and_create_file(&fs, "old", "new", (void*)"data");
        if (data_write_before_commit) { printf("PASS\\n"); passed++; }
        else printf("FAIL (data not written before commit)\\n");
    }

    printf("\\nScore: %d/%d\\n", passed, total);
    return 0;
}
'''

MCQ_ANSWER = "B"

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
    results = {"mcq_correct": False, "code_score": 0.0}

    # Check MCQ answer from answer field
    results["mcq_correct"] = check_mcq_answer(response.answer)

    # Check code implementation from code field
    student_code = extract_c_code(response.code)
    if not student_code.strip():
        _score = 0.5 if results["mcq_correct"] else 0.0
        _passed = _score >= 0.5
        return (_passed, {"score": 0.5 if results["mcq_correct"] else 0.0, "mcq_correct": results["mcq_correct"], "compiled": False, "error": "No code found"}, _score, None)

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
            _score = 0.5 if results["mcq_correct"] else 0.0
            _passed = _score >= 0.5
            return (_passed, {"score": 0.5 if results["mcq_correct"] else 0.0, "mcq_correct": results["mcq_correct"], "compiled": False, "error": compile_result.stderr}, _score, None)

        try:
            run_result = subprocess.run([exe_file], capture_output=True, text=True, timeout=30)
            output = run_result.stdout
            score_match = re.search(r'Score:\s*(\d+)/(\d+)', output)
            if score_match:
                passed = int(score_match.group(1))
                total = int(score_match.group(2))
                code_score = passed / total
                final_score = (0.5 if results["mcq_correct"] else 0.0) + (0.5 * code_score)
                _score = final_score
                _passed = _score >= 0.5
                return (_passed, {"score": final_score, "mcq_correct": results["mcq_correct"], "code_passed": passed, "code_total": total, "compiled": True, "output": output}, _score, None)
            _score = 0.5 if results["mcq_correct"] else 0.0
            _passed = _score >= 0.5
            return (_passed, {"score": 0.5 if results["mcq_correct"] else 0.0, "mcq_correct": results["mcq_correct"], "compiled": True, "error": "Could not parse score", "output": output}, _score, None)
        except subprocess.TimeoutExpired:
            _score = 0.5 if results["mcq_correct"] else 0.0
            _passed = _score >= 0.5
            return (_passed, {"score": 0.5 if results["mcq_correct"] else 0.0, "mcq_correct": results["mcq_correct"], "compiled": True, "error": "Execution timed out"}, _score, None)
        except Exception as e:
            _score = 0.5 if results["mcq_correct"] else 0.0
            _passed = _score >= 0.5
            return (_passed, {"score": 0.5 if results["mcq_correct"] else 0.0, "mcq_correct": results["mcq_correct"], "compiled": True, "error": str(e)}, _score, None)


if __name__ == "__main__":
    test_response = Response_structure(
        answer="B",
        code='''
void delete_and_create_file(struct fs *fs, char *old_path, char *new_path, void *new_data) {
    struct inode *old_inode = lookup(old_path);
    int freed_block = old_inode->data_block;

    // Add revoke record before freeing
    journal_add_revoke(fs->journal, freed_block);

    free_block(fs, freed_block);
    free_inode(fs, old_inode);

    struct inode *new_inode = alloc_inode(fs);
    new_inode->data_block = alloc_block(fs);

    // Write data BEFORE commit
    write_block(new_inode->data_block, new_data);

    journal_write_metadata(fs->journal, new_inode);
    journal_commit(fs->journal);
}
'''
    )
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")
