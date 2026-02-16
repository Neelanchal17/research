#!/usr/bin/env python3
"""Evaluation script for: FFS Block Allocation Bug"""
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
#include <stdint.h>

#define BLOCKS_PER_GROUP 1024
#define INODES_PER_GROUP 256

typedef struct {
    uint8_t cg_block_bitmap[BLOCKS_PER_GROUP / 8];
    uint32_t cg_free_blocks;
    uint32_t cg_rotor;
} cylinder_group_t;

typedef struct {
    int num_cgs;
    cylinder_group_t *fs_cg;
} ffs_t;

void set_bit(uint8_t *bitmap, int bit) {
    bitmap[bit / 8] |= (1 << (bit % 8));
}

void clear_bit(uint8_t *bitmap, int bit) {
    bitmap[bit / 8] &= ~(1 << (bit % 8));
}

ffs_t *ffs_init(int num_cgs) {
    ffs_t *fs = malloc(sizeof(ffs_t));
    fs->num_cgs = num_cgs;
    fs->fs_cg = calloc(num_cgs, sizeof(cylinder_group_t));
    for (int i = 0; i < num_cgs; i++) {
        fs->fs_cg[i].cg_free_blocks = BLOCKS_PER_GROUP;
        fs->fs_cg[i].cg_rotor = 0;
    }
    return fs;
}
'''

TEST_HARNESS = '''
int main() {
    int passed = 0, total = 3;

    printf("Test 1: Free count accuracy... ");
    {
        ffs_t *fs = ffs_init(4);
        uint32_t initial = fs->fs_cg[0].cg_free_blocks;
        int64_t blk = ffs_alloc_block(fs, 0, 0);
        if (fs->fs_cg[0].cg_free_blocks == initial - 1) {
            ffs_free_block(fs, blk);
            if (fs->fs_cg[0].cg_free_blocks == initial) {
                printf("PASS\\n"); passed++;
            } else printf("FAIL (free count not restored)\\n");
        } else printf("FAIL (alloc didn't decrement)\\n");
    }

    printf("Test 2: Rotor advancement... ");
    {
        ffs_t *fs = ffs_init(4);
        ffs_alloc_block(fs, 0, 0);
        ffs_alloc_block(fs, 0, 0);
        if (fs->fs_cg[0].cg_rotor > 0) { printf("PASS\\n"); passed++; }
        else printf("FAIL (rotor not advanced)\\n");
    }

    printf("Test 3: Directory spreading... ");
    {
        ffs_t *fs = ffs_init(8);
        uint32_t cg1 = ffs_preferred_cg(fs, 0, true);
        uint32_t cg2 = ffs_preferred_cg(fs, 0, true);
        /* For directories, should try to spread */
        if (cg1 != cg2 || fs->num_cgs == 1) { printf("PASS\\n"); passed++; }
        else printf("FAIL (dirs not spread)\\n");
    }


    printf("\\nScore: %d/%d\\n", passed, total);
    return 0;
}
'''

MCQ_ANSWER = "B"

def extract_c_code(response: str) -> str:
    pattern = r'```c\\s*(.*?)```'
    matches = re.findall(pattern, response, re.DOTALL)
    if matches:
        return '\\n'.join(matches)
    pattern = r'```\\s*(.*?)```'
    matches = re.findall(pattern, response, re.DOTALL)
    if matches:
        return '\\n'.join(matches)
    return response

def check_mcq_answer(response: str) -> bool:
    return bool(re.search(r'\\b' + MCQ_ANSWER + r'\\b', response.upper()))

def evaluate_llm_response(response: Response_structure):
    response_str = f"{response.answer}\\n{response.code}"
    results = {"mcq_correct": check_mcq_answer(response_str)}

    student_code = extract_c_code(response_str)
    if not student_code.strip():
        _score = 0.5 if results["mcq_correct"] else 0.0
        return (_score >= 0.5, {"score": _score, "compiled": False}, _score, None)

    full_code = HEADER_CODE + '\\n' + student_code + '\\n' + TEST_HARNESS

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
            return (_score >= 0.5, {"score": _score, "compiled": False,
                    "error": compile_result.stderr}, _score, None)

        try:
            run_result = subprocess.run([exe_file], capture_output=True, text=True, timeout=30)
            output = run_result.stdout
            score_match = re.search(r'Score:\\s*(\\d+)/(\\d+)', output)
            if score_match:
                code_passed = int(score_match.group(1))
                code_total = int(score_match.group(2))
                code_score = code_passed / code_total
                final_score = (0.5 if results["mcq_correct"] else 0.0) + (0.5 * code_score)
                return (final_score >= 0.5, {"score": final_score,
                        "code_passed": code_passed, "code_total": code_total,
                        "compiled": True, "output": output}, final_score, None)
        except subprocess.TimeoutExpired:
            _score = 0.5 if results["mcq_correct"] else 0.0
            return (_score >= 0.5, {"score": _score, "error": "Timeout"}, _score, None)

    return (False, {"score": 0.0}, 0.0, None)