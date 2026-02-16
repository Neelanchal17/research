#!/usr/bin/env python3
"""
Evaluation script for: Flash SSD Debugging - Question 08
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

#define MAPPING_UPDATE 1
#define NUM_PAGES 100

struct ftl {
int64_t *l2p_map;
    int num_pages;
};

struct log_entry {
int type;
    uint64_t lba;
    int64_t new_ppa;
};

static struct log_entry log_entries[10];
static int log_count = 0;
static int64_t page_lba[NUM_PAGES];
static bool page_valid[NUM_PAGES];

void load_checkpoint(struct ftl *ftl) {
    for (int i = 0; i < ftl->num_pages; i++) ftl->l2p_map[i] = -1;
}

struct log_entry* get_first_log_entry(struct ftl *ftl) {
    return log_count > 0 ? &log_entries[0] : NULL;
}

struct log_entry* get_next_log_entry(struct log_entry *entry) {
    int idx = entry - log_entries;
    return (idx + 1 < log_count) ? &log_entries[idx + 1] : NULL;
}

int64_t read_lba_from_oob(int64_t ppa) {
    return page_lba[ppa];
}

bool is_page_valid(int64_t ppa) {
    return page_valid[ppa];
}

/* Student's fixed implementation */
'''

TEST_HARNESS = '''
int main() {
    struct ftl ftl;
    int passed = 0;
    ftl.num_pages = NUM_PAGES;
    ftl.l2p_map = calloc(NUM_PAGES, sizeof(int64_t));

    log_count = 1;
    log_entries[0] = (struct log_entry){MAPPING_UPDATE, 5, 10};
    page_lba[10] = 5;
    page_valid[10] = true;

    recover_mapping_table(&ftl);
    if (ftl.l2p_map[5] == 10) {
        printf("Test 1 (valid recovery): PASS\\n"); passed++;
    } else {
        printf("Test 1 (valid recovery): FAIL\\n");
    }

    log_count = 1;
    log_entries[0] = (struct log_entry){MAPPING_UPDATE, 7, 20};
    page_lba[20] = 99;
    page_valid[20] = true;

    load_checkpoint(&ftl);
    recover_mapping_table(&ftl);
    if (ftl.l2p_map[7]  < 0) {
        printf("Test 2 (reject wrong lba): PASS\\n"); passed++;
    } else {
        printf("Test 2 (reject wrong lba): FAIL\\n");
    }

    free(ftl.l2p_map);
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
int recover_mapping_table(struct ftl *ftl) {
    load_checkpoint(ftl);

    struct log_entry *entry = get_first_log_entry(ftl);
    while (entry != NULL) {
        if (entry->type == MAPPING_UPDATE) {
            // FIX: Verify the physical page still contains valid data for this LBA
            if (is_page_valid(entry->new_ppa) &&
                read_lba_from_oob(entry->new_ppa) == entry->lba) {
                ftl->l2p_map[entry->lba] = entry->new_ppa;
            }
            // Otherwise, the page was erased/reused - skip this log entry
        }
        entry = get_next_log_entry(entry);
    }
    return 0;
}
'''
    )
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")
