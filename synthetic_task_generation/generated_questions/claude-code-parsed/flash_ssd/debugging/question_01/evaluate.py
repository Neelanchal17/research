#!/usr/bin/env python3
"""
Evaluation script for: Flash SSD Debugging - Question 01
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
#include <string.h>

#define INVALID_PPA -1
#define NUM_PAGES 100

struct ftl {
int64_t *l2p_map;
    int64_t next_free_page;
    int64_t *log_entries;
    int log_count;
    bool power_lost;
};

static char *flash_data[NUM_PAGES];
static int64_t flash_lba[NUM_PAGES];

void nand_write_with_metadata(int64_t ppa, void *data, uint64_t lba) {
    flash_data[ppa] = strdup((char*)data);
    flash_lba[ppa] = lba;
}

void log_mapping_change(struct ftl *ftl, uint64_t lba, int64_t old_ppa, int64_t new_ppa) {
    ftl->log_entries[ftl->log_count++] = lba;
    ftl->log_entries[ftl->log_count++] = new_ppa;
}

void mark_invalid(struct ftl *ftl, int64_t ppa) { }

/* Student's fixed implementation */
'''

TEST_HARNESS = '''
void ftl_init(struct ftl *ftl) {
    ftl->l2p_map = calloc(NUM_PAGES, sizeof(int64_t));
    for (int i = 0; i < NUM_PAGES; i++) ftl->l2p_map[i] = INVALID_PPA;
    ftl->next_free_page = 0;
    ftl->log_entries = calloc(NUM_PAGES * 2, sizeof(int64_t));
    ftl->log_count = 0;
    ftl->power_lost = false;
}

void simulate_power_loss(struct ftl *ftl) {
    ftl->power_lost = true;
    for (int i = 0; i < NUM_PAGES; i++) ftl->l2p_map[i] = INVALID_PPA;
}

void recover_from_log(struct ftl *ftl) {
    for (int i = 0; i < ftl->log_count; i += 2) {
        int64_t lba = ftl->log_entries[i];
        int64_t ppa = ftl->log_entries[i + 1];
        ftl->l2p_map[lba] = ppa;
    }
}

int main() {
    struct ftl ftl;
    int passed = 0;

    ftl_init(&ftl);

    ftl_write(&ftl, 0, "TestData");

    if (ftl.log_count >= 2) {
        printf("Test 1 (logging enabled): PASS\\n"); passed++;
    } else {
        printf("Test 1 (logging enabled): FAIL\\n");
    }

    simulate_power_loss(&ftl);
    recover_from_log(&ftl);

    if (ftl.l2p_map[0] != INVALID_PPA) {
        printf("Test 2 (recovery works): PASS\\n"); passed++;
    } else {
        printf("Test 2 (recovery works): FAIL\\n");
    }

    ftl_init(&ftl);
    ftl_write(&ftl, 5, "Data5");
    ftl_write(&ftl, 5, "Data5v2");
    simulate_power_loss(&ftl);
    recover_from_log(&ftl);

    if (ftl.l2p_map[5] != INVALID_PPA) {
        printf("Test 3 (overwrite recovery): PASS\\n"); passed++;
    } else {
        printf("Test 3 (overwrite recovery): FAIL\\n");
    }

    printf("Score: %d/3\\n", passed);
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
int64_t get_free_page(struct ftl *ftl) {
    return ftl->next_free_page++;
}

int ftl_write(struct ftl *ftl, uint64_t lba, void *data) {
    int64_t old_ppa = ftl->l2p_map[lba];
    int64_t new_ppa = get_free_page(ftl);

    nand_write_with_metadata(new_ppa, data, lba);

    log_mapping_change(ftl, lba, old_ppa, new_ppa);

    ftl->l2p_map[lba] = new_ppa;

    if (old_ppa != INVALID_PPA) {
        mark_invalid(ftl, old_ppa);
    }

    return 0;
}
'''
    )
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")
