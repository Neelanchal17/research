#!/usr/bin/env python3
"""Evaluation script for: Cylinder Group Locality Optimization"""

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
#include <stdint.h>

#define MAX_CG 64

typedef struct {
    uint32_t cg_free_blocks;
    uint32_t cg_free_inodes;
    uint32_t cg_total_blocks;
} cylinder_group_t;

typedef struct {
    cylinder_group_t cgs[MAX_CG];
    uint32_t num_cgs;
    uint32_t cg_rotor;
} fs_info_t;

fs_info_t *fs_create(int num_cgs, uint32_t blocks_per_cg) {
    fs_info_t *fs = calloc(1, sizeof(fs_info_t));
    fs->num_cgs = num_cgs;
    fs->cg_rotor = 0;
    for (int i = 0; i < num_cgs; i++) {
        fs->cgs[i].cg_total_blocks = blocks_per_cg;
        fs->cgs[i].cg_free_blocks = blocks_per_cg;
        fs->cgs[i].cg_free_inodes = 100;
    }
    return fs;
}
'''

TEST_HARNESS = '''
int main() {
    int passed = 0, total = 5;

    printf("Test 1: Select inode CG prefers parent... ");
    {
        fs_info_t *fs = fs_create(8, 1000);
        int cg = cg_select_for_inode(fs, 3);
        if (cg == 3) {
            printf("PASS\\n"); passed++;
        } else {
            printf("FAIL (got %d, expected 3)\\n", cg);
        }
    }

    printf("Test 2: Select inode CG uses quadratic probe when full... ");
    {
        fs_info_t *fs = fs_create(8, 1000);
        fs->cgs[3].cg_free_inodes = 0;  /* Parent CG is full */
        int cg = cg_select_for_inode(fs, 3);
        /* Should try 3+1=4 (quadratic: 1^2) */
        if (cg == 4) {
            printf("PASS\\n"); passed++;
        } else {
            printf("FAIL (got %d, expected 4)\\n", cg);
        }
    }

    printf("Test 3: Select data CG prefers inode CG... ");
    {
        fs_info_t *fs = fs_create(8, 1000);
        int cg = cg_select_for_data(fs, 5, 10);
        if (cg == 5) {
            printf("PASS\\n"); passed++;
        } else {
            printf("FAIL (got %d, expected 5)\\n", cg);
        }
    }

    printf("Test 4: Find CG with space wraps around... ");
    {
        fs_info_t *fs = fs_create(8, 1000);
        for (int i = 5; i < 8; i++) fs->cgs[i].cg_free_blocks = 0;
        int cg = cg_find_with_space(fs, 5, 10);
        if (cg >= 0 && cg < 5 && fs->cgs[cg].cg_free_blocks >= 10) {
            printf("PASS\\n"); passed++;
        } else {
            printf("FAIL (got %d)\\n", cg);
        }
    }

    printf("Test 5: Returns -1 when no space... ");
    {
        fs_info_t *fs = fs_create(4, 1000);
        for (int i = 0; i < 4; i++) fs->cgs[i].cg_free_blocks = 5;
        int cg = cg_find_with_space(fs, 0, 100);
        if (cg == -1) {
            printf("PASS\\n"); passed++;
        } else {
            printf("FAIL (got %d, expected -1)\\n", cg);
        }
    }

    printf("\\nScore: %d/%d\\n", passed, total);
    return 0;
}
'''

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

def evaluate_llm_response(response: Response_structure):
    student_code = extract_c_code(response.code)
    if not student_code.strip():
        return (False, {"score": 0.0, "compiled": False, "error": "No code found"}, 0.0, None)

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
            return (False, {"score": 0.0, "compiled": False, "error": compile_result.stderr}, 0.0, None)

        try:
            run_result = subprocess.run([exe_file], capture_output=True, text=True, timeout=30)
            output = run_result.stdout
            score_match = re.search(r'Score:\s*(\d+)/(\d+)', output)
            if score_match:
                p = int(score_match.group(1))
                t = int(score_match.group(2))
                score = p / t
                return (score >= 0.5, {"score": score, "passed": p, "total": t, "compiled": True, "output": output}, score, None)
            return (False, {"score": 0.0, "compiled": True, "error": "Could not parse score", "output": output}, 0.0, None)
        except subprocess.TimeoutExpired:
            return (False, {"score": 0.0, "compiled": True, "error": "Execution timed out"}, 0.0, None)
        except Exception as e:
            return (False, {"score": 0.0, "compiled": True, "error": str(e)}, 0.0, None)
