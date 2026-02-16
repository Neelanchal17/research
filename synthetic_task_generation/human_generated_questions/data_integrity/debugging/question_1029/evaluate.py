#!/usr/bin/env python3
"""Evaluation script for: Checksum Implementation Bug"""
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

#define BLOCK_SIZE 4096
#define CSUM_SIZE 4

typedef struct {
    uint32_t checksum;
    uint32_t magic;
    uint32_t block_num;
    uint32_t flags;
    uint8_t  data[BLOCK_SIZE - 16];
} metadata_block_t;

uint32_t crc32(const void *data, size_t len) {
    uint32_t crc = 0xFFFFFFFF;
    const uint8_t *p = data;
    for (size_t i = 0; i < len; i++) {
        crc ^= p[i];
        for (int j = 0; j < 8; j++) {
            crc = (crc >> 1) ^ (0xEDB88320 & -(crc & 1));
        }
    }
    return ~crc;
}
'''

TEST_HARNESS = '''
int main() {
    int passed = 0, total = 3;

    printf("Test 1: Checksum roundtrip... ");
    {
        metadata_block_t block = {0};
        block.magic = 0x12345678;
        compute_and_store_checksum(&block);
        if (verify_checksum(&block) == 0) { printf("PASS\\n"); passed++; }
        else printf("FAIL\\n");
    }

    printf("Test 2: Corruption detected... ");
    {
        metadata_block_t block = {0};
        block.magic = 0xDEADBEEF;
        compute_and_store_checksum(&block);
        block.data[100] ^= 0xFF;
        if (verify_checksum(&block) != 0) { printf("PASS\\n"); passed++; }
        else printf("FAIL (corruption not detected)\\n");
    }

    printf("Test 3: Update maintains validity... ");
    {
        metadata_block_t block = {0};
        compute_and_store_checksum(&block);
        char data[] = "test";
        update_block_data(&block, data, 4);
        if (verify_checksum(&block) == 0) { printf("PASS\\n"); passed++; }
        else printf("FAIL (checksum invalid after update)\\n");
    }

    printf("\\nScore: %d/%d\\n", passed, total);
    return 0;
}
'''

MCQ_ANSWER = "C"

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
    response_upper = response.upper()
    return bool(re.search(r'\\b' + MCQ_ANSWER + r'\\b', response_upper))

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
                return (final_score >= 0.5, {"score": final_score, "mcq_correct": results["mcq_correct"],
                        "code_passed": code_passed, "code_total": code_total,
                        "compiled": True, "output": output}, final_score, None)
        except subprocess.TimeoutExpired:
            _score = 0.5 if results["mcq_correct"] else 0.0
            return (_score >= 0.5, {"score": _score, "error": "Timeout"}, _score, None)

    return (False, {"score": 0.0}, 0.0, None)