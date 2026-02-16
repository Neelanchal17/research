#!/usr/bin/env python3
"""
Evaluation script for: FTL Write Implementation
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

#define PAGES_PER_BLOCK 64
#define VALID 1

typedef struct {
    uint32_t f_block;
    uint16_t f_page;
    uint16_t f_flags;
} ftl_mapping_t;

typedef struct {
    uint16_t b_valid_pages;
    uint8_t  b_page_valid[PAGES_PER_BLOCK / 8];
} block_info_t;

typedef struct ftl {
    ftl_mapping_t *l2p;
    block_info_t *blocks;
    uint32_t num_blocks;
    uint32_t num_pages;
} ftl_t;

static uint32_t next_free_block = 0;
static uint32_t next_free_page = 0;
static int program_count = 0;

int find_free_page(ftl_t *ftl, uint32_t *pblk, uint32_t *ppage) {
    if (next_free_block >= ftl->num_blocks) return -1;
    *pblk = next_free_block;
    *ppage = next_free_page;
    next_free_page++;
    if (next_free_page >= PAGES_PER_BLOCK) {
        next_free_page = 0;
        next_free_block++;
    }
    return 0;
}

void flash_program(uint32_t page, const void *buf) {
    (void)page; (void)buf;
    program_count++;
}

void set_bit(uint8_t *bitmap, int bit) {
    bitmap[bit / 8] |= (1 << (bit % 8));
}

void clear_bit(uint8_t *bitmap, int bit) {
    bitmap[bit / 8] &= ~(1 << (bit % 8));
}

ftl_t *ftl_init(uint32_t num_blocks, uint32_t num_pages) {
    ftl_t *ftl = calloc(1, sizeof(ftl_t));
    ftl->num_blocks = num_blocks;
    ftl->num_pages = num_pages;
    ftl->l2p = calloc(num_pages, sizeof(ftl_mapping_t));
    ftl->blocks = calloc(num_blocks, sizeof(block_info_t));
    return ftl;
}
'''

TEST_HARNESS = '''
int main() {
    int passed = 0, total = 4;

    printf("Test 1: First write succeeds... ");
    {
        next_free_block = 0; next_free_page = 0; program_count = 0;
        ftl_t *ftl = ftl_init(4, 256);
        int ret = ftl_write(ftl, 0, "data");
        if (ret == 0 && program_count == 1 && (ftl->l2p[0].f_flags & VALID)) {
            printf("PASS\\n"); passed++;
        } else {
            printf("FAIL\\n");
        }
    }

    printf("Test 2: Mapping updated correctly... ");
    {
        next_free_block = 0; next_free_page = 0; program_count = 0;
        ftl_t *ftl = ftl_init(4, 256);
        ftl_write(ftl, 5, "data");
        if (ftl->l2p[5].f_block == 0 && ftl->l2p[5].f_page == 0 &&
            ftl->l2p[5].f_flags == VALID) {
            printf("PASS\\n"); passed++;
        } else {
            printf("FAIL\\n");
        }
    }

    printf("Test 3: Overwrite invalidates old mapping... ");
    {
        next_free_block = 0; next_free_page = 0; program_count = 0;
        ftl_t *ftl = ftl_init(4, 256);
        ftl_write(ftl, 0, "data1");
        uint16_t old_valid = ftl->blocks[0].b_valid_pages;
        ftl_write(ftl, 0, "data2");
        if (ftl->blocks[0].b_valid_pages == old_valid && program_count == 2) {
            printf("PASS\\n"); passed++;
        } else {
            printf("FAIL (valid_pages=%d)\\n", ftl->blocks[0].b_valid_pages);
        }
    }

    printf("Test 4: Returns error when full... ");
    {
        next_free_block = 100; next_free_page = 0;
        ftl_t *ftl = ftl_init(4, 256);
        int ret = ftl_write(ftl, 0, "data");
        if (ret != 0) {
            printf("PASS\\n"); passed++;
        } else {
            printf("FAIL\\n");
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