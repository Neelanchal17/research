#!/usr/bin/env python3
"""
Evaluation script for: FFS Block Allocation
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
#include <stdint.h>
#include <stdbool.h>

#define BLOCKS_PER_GROUP 8192

typedef struct {
    uint32_t cg_num;
    uint32_t cg_free_blocks;
    uint32_t cg_rotor;
    uint8_t  cg_block_bitmap[BLOCKS_PER_GROUP / 8];
} cylinder_group_t;

typedef struct {
    uint32_t fs_ncg;
    cylinder_group_t *fs_cg;
} ffs_t;

static void set_bit(uint8_t *bitmap, int bit) {
    bitmap[bit / 8] |= (1 << (bit % 8));
}

static void clear_bit(uint8_t *bitmap, int bit) {
    bitmap[bit / 8] &= ~(1 << (bit % 8));
}

static int find_free_bit(uint8_t *bitmap, int size) {
    for (int i = 0; i < size; i++) {
        if (bitmap[i] != 0xFF) {
            for (int j = 0; j < 8; j++) {
                if (!(bitmap[i] & (1 << j))) {
                    return i * 8 + j;
                }
            }
        }
    }
    return -1;
}

static ffs_t *ffs_init(uint32_t num_groups) {
    ffs_t *fs = calloc(1, sizeof(ffs_t));
    fs->fs_ncg = num_groups;
    fs->fs_cg = calloc(num_groups, sizeof(cylinder_group_t));
    for (uint32_t i = 0; i < num_groups; i++) {
        fs->fs_cg[i].cg_num = i;
        fs->fs_cg[i].cg_free_blocks = BLOCKS_PER_GROUP;
        fs->fs_cg[i].cg_rotor = 0;
    }
    return fs;
}
'''

TEST_HARNESS = '''
int main() {
    int passed = 0, total = 4;

    printf("Test 1: Basic allocation in preferred group... ");
    {
        ffs_t *fs = ffs_init(4);
        int64_t blk1 = ffs_alloc_block(fs, 0, 0);
        int64_t blk2 = ffs_alloc_block(fs, 0, 0);
        if (blk1 >= 0 && blk1 < BLOCKS_PER_GROUP &&
            blk2 >= 0 && blk2 < BLOCKS_PER_GROUP && blk1 != blk2) {
            printf("PASS\\n"); passed++;
        } else {
            printf("FAIL\\n");
        }
        free(fs->fs_cg); free(fs);
    }

    printf("Test 2: Rotor advances after allocation... ");
    {
        ffs_t *fs = ffs_init(4);
        ffs_alloc_block(fs, 0, 0);
        uint32_t rotor_after = fs->fs_cg[0].cg_rotor;
        if (rotor_after > 0) {
            printf("PASS\\n"); passed++;
        } else {
            printf("FAIL (rotor=%u)\\n", rotor_after);
        }
        free(fs->fs_cg); free(fs);
    }

    printf("Test 3: Falls back to another group when full... ");
    {
        ffs_t *fs = ffs_init(4);
        /* Fill up CG 0 */
        for (int i = 0; i < BLOCKS_PER_GROUP; i++) {
            ffs_alloc_block(fs, 0, 0);
        }
        int64_t blk = ffs_alloc_block(fs, 0, 0);
        if (blk >= BLOCKS_PER_GROUP) {
            printf("PASS\\n"); passed++;
        } else {
            printf("FAIL (blk=%ld)\\n", (long)blk);
        }
        free(fs->fs_cg); free(fs);
    }

    printf("Test 4: Returns -1 when all groups full... ");
    {
        ffs_t *fs = ffs_init(2);
        /* Fill all groups */
        for (int g = 0; g < 2; g++) {
            for (int i = 0; i < BLOCKS_PER_GROUP; i++) {
                ffs_alloc_block(fs, g, 0);
            }
        }
        int64_t blk = ffs_alloc_block(fs, 0, 0);
        if (blk == -1) {
            printf("PASS\\n"); passed++;
        } else {
            printf("FAIL (expected -1, got %ld)\\n", (long)blk);
        }
        free(fs->fs_cg); free(fs);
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
                code_passed = int(score_match.group(1))
                code_total = int(score_match.group(2))
                score = code_passed / code_total
                passed = score >= 0.5
                return (passed, {"score": score, "code_passed": code_passed, "code_total": code_total, "compiled": True, "output": output}, score, None)
            return (False, {"score": 0.0, "compiled": True, "error": "Could not parse score", "output": output}, 0.0, None)
        except subprocess.TimeoutExpired:
            return (False, {"score": 0.0, "compiled": True, "error": "Execution timed out"}, 0.0, None)
        except Exception as e:
            return (False, {"score": 0.0, "compiled": True, "error": str(e)}, 0.0, None)