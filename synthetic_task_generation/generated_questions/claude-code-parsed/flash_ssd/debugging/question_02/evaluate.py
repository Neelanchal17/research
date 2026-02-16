#!/usr/bin/env python3
"""
Evaluation script for: Flash SSD Debugging - Question 02
"""

import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from output_structure import Response_structure

import subprocess
import tempfile
import os
import re

HEADER_CODE = '''
#include <stdio.h>
#include <stdint.h>
#include <stdbool.h>
#include <stdlib.h>

#define PAGES_PER_BLOCK 4
#define GC_THRESHOLD 2
#define NUM_BLOCKS 4

struct ftl {
int free_pages;
    int reserved_pages;
    bool page_valid[NUM_BLOCKS * PAGES_PER_BLOCK];
    int gc_depth;
    int max_gc_depth;
};

bool is_valid(struct ftl *ftl, int block, int page) {
    return ftl->page_valid[block * PAGES_PER_BLOCK + page];
}

void *nand_read(int block, int page) { return NULL; }
int get_lba(struct ftl *ftl, int block, int page) { return block * PAGES_PER_BLOCK + page; }
void nand_erase(int block) { }
int select_victim_block(struct ftl *ftl) { return 0; }

/* Student's fixed implementation */
'''

TEST_HARNESS = '''
void ftl_init(struct ftl *ftl) {
    ftl->free_pages = NUM_BLOCKS * PAGES_PER_BLOCK;
    ftl->reserved_pages = PAGES_PER_BLOCK;
    for (int i = 0; i < NUM_BLOCKS * PAGES_PER_BLOCK; i++) ftl->page_valid[i] = false;
    ftl->gc_depth = 0;
    ftl->max_gc_depth = 0;
}

int main() {
    struct ftl ftl;
    int passed = 0;

    ftl_init(&ftl);
    ftl.free_pages = 1;
    ftl.page_valid[0] = true;
    ftl.page_valid[1] = true;

    gc_collect_block(&ftl, 0);

    if (ftl.max_gc_depth <= 1) {
        printf("Test 1 (no recursive GC): PASS\\n"); passed++;
    } else {
        printf("Test 1 (no recursive GC): FAIL (depth=%d)\\n", ftl.max_gc_depth);
    }

    ftl_init(&ftl);
    ftl.free_pages = 1;
    for (int i = 0; i < PAGES_PER_BLOCK; i++) ftl.page_valid[i] = true;

    gc_collect_block(&ftl, 0);

    if (ftl.max_gc_depth <= 1) {
        printf("Test 2 (GC uses reserved): PASS\\n"); passed++;
    } else {
        printf("Test 2 (GC uses reserved): FAIL\\n");
    }

    printf("Score: %d/2\\n", passed);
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

    # Check MCQ answer
    results["mcq_correct"] = check_mcq_answer(response.answer)

    # Check code implementation
    student_code = extract_c_code(response.code)
    if not student_code.strip():
        _result = {"score": 0.5 if results["mcq_correct"] else 0.0, "mcq_correct": results["mcq_correct"], "compiled": False, "error": "No code found"}
        _score = _result.get("score", 0.0)
        _passed = _score >= 0.5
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
            _result = {"score": 0.5 if results["mcq_correct"] else 0.0, "mcq_correct": results["mcq_correct"], "compiled": False, "error": compile_result.stderr}
            _score = _result.get("score", 0.0)
            _passed = _score >= 0.5
            return (_passed, _result, _score, None)

        try:
            run_result = subprocess.run([exe_file], capture_output=True, text=True, timeout=30)
            output = run_result.stdout
            score_match = re.search(r'Score:\s*(\d+)/(\d+)', output)
            if score_match:
                passed = int(score_match.group(1))
                total = int(score_match.group(2))
                code_score = passed / total
                # Combined score: MCQ worth 0.5, code worth 0.5
                final_score = (0.5 if results["mcq_correct"] else 0.0) + (0.5 * code_score)
                _result = {"score": final_score, "mcq_correct": results["mcq_correct"], "code_passed": passed, "code_total": total, "compiled": True, "output": output}
                _score = _result.get("score", 0.0)
                _passed = _score >= 0.5
                return (_passed, _result, _score, None)
            _result = {"score": 0.5 if results["mcq_correct"] else 0.0, "mcq_correct": results["mcq_correct"], "compiled": True, "error": "Could not parse score", "output": output}
            _score = _result.get("score", 0.0)
            _passed = _score >= 0.5
            return (_passed, _result, _score, None)
        except subprocess.TimeoutExpired:
            _result = {"score": 0.5 if results["mcq_correct"] else 0.0, "mcq_correct": results["mcq_correct"], "compiled": True, "error": "Execution timed out"}
            _score = _result.get("score", 0.0)
            _passed = _score >= 0.5
            return (_passed, _result, _score, None)
        except Exception as e:
            _result = {"score": 0.5 if results["mcq_correct"] else 0.0, "mcq_correct": results["mcq_correct"], "compiled": True, "error": str(e)}
            _score = _result.get("score", 0.0)
            _passed = _score >= 0.5
            return (_passed, _result, _score, None)


if __name__ == "__main__":
    test_response = Response_structure(
        answer="B",
        code='''
// Fixed implementation using reserved pages for GC writes

int ftl_write_internal(struct ftl *ftl, uint64_t lba, void *data, bool is_gc_write) {
    if (is_gc_write) {
        // Use reserved pages for GC writes - don't trigger more GC
        ftl->reserved_pages--;
    } else {
        ftl->free_pages--;
    }
    return 0;
}

int ftl_write(struct ftl *ftl, uint64_t lba, void *data) {
    return ftl_write_internal(ftl, lba, data, false);
}

int gc_collect_block(struct ftl *ftl, int block) {
    ftl->gc_depth++;
    if (ftl->gc_depth > ftl->max_gc_depth) {
        ftl->max_gc_depth = ftl->gc_depth;
    }

    for (int page = 0; page < PAGES_PER_BLOCK; page++) {
        if (is_valid(ftl, block, page)) {
            void *data = nand_read(block, page);
            uint64_t lba = get_lba(ftl, block, page);
            // Use internal write with GC flag to avoid triggering more GC
            ftl_write_internal(ftl, lba, data, true);
        }
    }
    nand_erase(block);
    ftl->free_pages += PAGES_PER_BLOCK;

    ftl->gc_depth--;
    return 0;
}

void check_gc_needed(struct ftl *ftl) {
    if (ftl->gc_depth == 0 && ftl->free_pages < GC_THRESHOLD) {
        int victim = select_victim_block(ftl);
        gc_collect_block(ftl, victim);
    }
}
'''
    )
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")
