#!/usr/bin/env python3
"""
Evaluation script for: Journal Replay Bug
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
#include <stdbool.h>
#include <stdint.h>

#define JBD2_MAGIC_NUMBER  0xC03B3998
#define JBD2_DESCRIPTOR_BLOCK  1
#define JBD2_COMMIT_BLOCK      2

typedef struct {
    uint32_t h_magic;
    uint32_t h_blocktype;
    uint32_t h_sequence;
} journal_header_t;

typedef struct {
    int j_first;
    int j_last;
    int j_tail_sequence;
    void *j_dev;
} journal_t;

/* Mock functions for testing */
int blocks_read[100];
int read_count = 0;
int checksum_verified = 0;
int sequence_checked = 0;

void *read_block(void *dev, int block) {
    static journal_header_t header;
    blocks_read[read_count++] = block;
    header.h_magic = 0xC03B3998;
    header.h_blocktype = JBD2_COMMIT_BLOCK;
    header.h_sequence = 1;
    return &header;
}

uint32_t be32_to_cpu(uint32_t val) { return val; }
uint32_t crc32c(uint32_t crc, void *data, int len) {
    checksum_verified = 1;
    return 0x12345678;
}
'''

TEST_HARNESS = '''
int main() {
    int passed = 0, total = 3;

    printf("Test 1: Checksum verification called... ");
    {
        checksum_verified = 0;
        journal_t j = {0, 10, 1, NULL};
        journal_replay(&j);
        if (checksum_verified) { printf("PASS\\n"); passed++; }
        else printf("FAIL (checksum not verified)\\n");
    }

    printf("Test 2: Sequence number handling... ");
    {
        journal_t j = {0, 5, 1, NULL};
        int ret = journal_replay(&j);
        if (ret == 0) { printf("PASS\\n"); passed++; }
        else printf("FAIL\\n");
    }

    printf("Test 3: Block reading... ");
    {
        read_count = 0;
        journal_t j = {0, 3, 1, NULL};
        journal_replay(&j);
        if (read_count > 0) { printf("PASS\\n"); passed++; }
        else printf("FAIL (no blocks read)\\n");
    }

    printf("\\nScore: %d/%d\\n", passed, total);
    return 0;
}
'''

MCQ_ANSWER = "D"

def extract_c_code(response: str) -> str:
    pattern = r'```c\s*(.*?)```'
    matches = re.findall(pattern, response, re.DOTALL)
    if matches:
        return '\\n'.join(matches)
    pattern = r'```\s*(.*?)```'
    matches = re.findall(pattern, response, re.DOTALL)
    if matches:
        return '\\n'.join(matches)
    return response

def check_mcq_answer(response: str) -> bool:
    response_upper = response.upper()
    if re.search(r'\\b' + MCQ_ANSWER + r'\\b', response_upper):
        return True
    return False

def evaluate_llm_response(response: Response_structure):
    response_str = f"{response.answer}\\n{response.code}"
    results = {"mcq_correct": False, "code_score": 0.0}

    results["mcq_correct"] = check_mcq_answer(response_str)

    student_code = extract_c_code(response_str)
    if not student_code.strip():
        _score = 0.5 if results["mcq_correct"] else 0.0
        return (_score >= 0.5, {"score": _score, "mcq_correct": results["mcq_correct"],
                "compiled": False, "error": "No code found"}, _score, None)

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
            return (_score >= 0.5, {"score": _score, "mcq_correct": results["mcq_correct"],
                    "compiled": False, "error": compile_result.stderr}, _score, None)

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

    return (False, {"score": 0.0, "error": "Unknown error"}, 0.0, None)