#!/usr/bin/env python3
"""
Evaluation script for: Flash SSD Debugging - Question 05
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

struct wear_leveler {
uint32_t *erase_counts;
    uint32_t *data_update_freq;
    int num_blocks;
    int threshold;
};

static int swap_count = 0;

void swap_data(int block1, int block2) {
    swap_count++;
}

/* Student's fixed implementation */
'''

TEST_HARNESS = '''
int main() {
    struct wear_leveler wl;
    int passed = 0;
    wl.num_blocks = 4;
    wl.threshold = 100;
    wl.erase_counts = calloc(4, sizeof(uint32_t));
    wl.data_update_freq = calloc(4, sizeof(uint32_t));

    wl.erase_counts[0] = 500;
    wl.erase_counts[1] = 100;
    wl.erase_counts[2] = 200;
    wl.erase_counts[3] = 300;

    wl.data_update_freq[0] = 1000;
    wl.data_update_freq[1] = 5;
    wl.data_update_freq[2] = 10;
    wl.data_update_freq[3] = 20;

    swap_count = 0;
    check_wear_leveling(&wl);

    if (swap_count > 0) {
        printf("Test 1 (swap triggered): PASS\\n"); passed++;
    } else {
        printf("Test 1 (swap triggered): FAIL\\n");
    }

    wl.erase_counts[0] = 100;
    wl.erase_counts[1] = 105;
    wl.erase_counts[2] = 110;
    wl.erase_counts[3] = 115;

    swap_count = 0;
    check_wear_leveling(&wl);

    if (swap_count == 0) {
        printf("Test 2 (no swap needed): PASS\\n"); passed++;
    } else {
        printf("Test 2 (no swap needed): FAIL\\n");
    }

    free(wl.erase_counts);
    free(wl.data_update_freq);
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
void check_wear_leveling(struct wear_leveler *wl) {
    uint32_t max_ec = 0, min_ec = UINT32_MAX;
    int hot_block = 0, cold_block = 0;

    for (int i = 0; i < wl->num_blocks; i++) {
        if (wl->erase_counts[i] > max_ec) {
            max_ec = wl->erase_counts[i];
            hot_block = i;
        }
        if (wl->erase_counts[i] < min_ec) {
            min_ec = wl->erase_counts[i];
            cold_block = i;
        }
    }

    if (max_ec - min_ec < (uint32_t)wl->threshold) {
        return;
    }

    // FIX: Only swap if data on cold_block is actually cold (low update frequency)
    // This prevents moving hot data to the low-erase-count block
    if (wl->data_update_freq[cold_block] < wl->data_update_freq[hot_block]) {
        swap_data(hot_block, cold_block);
    }
}
'''
    )
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")
