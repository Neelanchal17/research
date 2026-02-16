#!/usr/bin/env python3
"""Evaluation script for: FTL Garbage Collection Bug"""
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

#define PAGES_PER_BLOCK 256
#define INVALID_LBA ((uint64_t)-1)

typedef struct {
    uint32_t pblk;
    uint16_t ppage;
} ftl_mapping_t;

typedef struct {
    uint32_t b_erase_count;
    uint16_t b_valid_pages;
    uint8_t b_page_valid[PAGES_PER_BLOCK / 8];
} block_info_t;

typedef struct ftl {
    ftl_mapping_t *l2p;
    block_info_t *blocks;
    uint32_t num_blocks;
    uint32_t free_blocks;
} ftl_t;

int mapping_updated_before_erase = 0;
int erase_called = 0;

uint32_t find_victim_block(ftl_t *ftl) { return 0; }
uint64_t reverse_lookup(ftl_t *ftl, uint64_t ppa) { return 0; }
void find_free_page(ftl_t *ftl, uint32_t *blk, uint32_t *page) {
    *blk = 1; *page = 0;
}
void *flash_read(uint64_t ppa) {
    static char buf[4096];
    return buf;
}
void flash_program(uint64_t ppa, void *data) {
    mapping_updated_before_erase = 1;
}
void flash_erase(uint32_t block) {
    erase_called = 1;
}
'''

TEST_HARNESS = '''
int main() {
    int passed = 0, total = 3;

    printf("Test 1: L2P updated before erase... ");
    {
        mapping_updated_before_erase = 0;
        erase_called = 0;
        ftl_t ftl = {0};
        ftl.blocks = calloc(4, sizeof(block_info_t));
        ftl.blocks[0].b_valid_pages = 1;
        ftl.blocks[0].b_page_valid[0] = 1;
        ftl.l2p = calloc(1024, sizeof(ftl_mapping_t));
        ftl_gc(&ftl);
        if (mapping_updated_before_erase) { printf("PASS\\n"); passed++; }
        else printf("FAIL (mapping not updated)\\n");
    }

    printf("Test 2: Erase count incremented... ");
    {
        ftl_t ftl = {0};
        ftl.blocks = calloc(4, sizeof(block_info_t));
        ftl.l2p = calloc(1024, sizeof(ftl_mapping_t));
        uint32_t old_count = ftl.blocks[0].b_erase_count;
        ftl_gc(&ftl);
        if (ftl.blocks[0].b_erase_count == old_count + 1) { printf("PASS\\n"); passed++; }
        else printf("FAIL\\n");
    }

    printf("Test 3: Free blocks incremented... ");
    {
        ftl_t ftl = {0};
        ftl.blocks = calloc(4, sizeof(block_info_t));
        ftl.l2p = calloc(1024, sizeof(ftl_mapping_t));
        uint32_t old_free = ftl.free_blocks;
        ftl_gc(&ftl);
        if (ftl.free_blocks == old_free + 1) { printf("PASS\\n"); passed++; }
        else printf("FAIL\\n");
    }

    printf("\\nScore: %d/%d\\n", passed, total);
    return 0;
}
'''

MCQ_ANSWER = "D"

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
