#!/usr/bin/env python3
"""
Evaluation script for: RAID-5 Write Coalescing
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

#define MAX_STRIPES 64
#define CHUNK_SIZE 64

typedef struct {
    int num_disks;
    uint64_t pending_bitmap[MAX_STRIPES];
    char data[MAX_STRIPES][8][CHUNK_SIZE];
} coalesce_buffer_t;

void init_buffer(coalesce_buffer_t *buf, int num_disks) {
    memset(buf, 0, sizeof(*buf));
    buf->num_disks = num_disks;
}
'''

TEST_HARNESS = '''
int main() {
    int passed = 0, total = 4;
    coalesce_buffer_t buf;

    printf("Test 1: Add write sets bitmap... ");
    {
        init_buffer(&buf, 4);
        char data[CHUNK_SIZE] = "test";
        add_to_coalesce_buffer(&buf, 0, 1, data);
        if (buf.pending_bitmap[0] & (1ULL << 1)) { printf("PASS\\n"); passed++; }
        else printf("FAIL (bitmap not set)\\n");
    }

    printf("Test 2: Partial stripe not ready... ");
    {
        init_buffer(&buf, 4);
        char data[CHUNK_SIZE] = "test";
        add_to_coalesce_buffer(&buf, 0, 0, data);
        if (!should_flush(&buf, 0)) { printf("PASS\\n"); passed++; }
        else printf("FAIL (should not flush partial)\\n");
    }

    printf("Test 3: Full stripe ready to flush... ");
    {
        init_buffer(&buf, 4);
        char data[CHUNK_SIZE] = "test";
        add_to_coalesce_buffer(&buf, 0, 0, data);
        add_to_coalesce_buffer(&buf, 0, 1, data);
        add_to_coalesce_buffer(&buf, 0, 2, data);
        if (should_flush(&buf, 0)) { printf("PASS\\n"); passed++; }
        else printf("FAIL (should flush full stripe)\\n");
    }

    printf("Test 4: Data stored in buffer... ");
    {
        init_buffer(&buf, 4);
        char data[CHUNK_SIZE] = "stored_data";
        add_to_coalesce_buffer(&buf, 1, 2, data);
        if (memcmp(buf.data[1][2], "stored_data", 11) == 0) { printf("PASS\\n"); passed++; }
        else printf("FAIL (data not stored)\\n");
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
    response_str = response.code
    student_code = extract_c_code(response_str)
    if not student_code.strip():
        return (False, {"compiled": False, "error": "No code found", "score": 0.0}, 0.0, None)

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
            return (False, {"compiled": False, "error": compile_result.stderr, "score": 0.0}, 0.0, None)

        try:
            run_result = subprocess.run([exe_file], capture_output=True, text=True, timeout=30)
            output = run_result.stdout
            score_match = re.search(r'Score:\s*(\d+)/(\d+)', output)
            if score_match:
                passed_tests = int(score_match.group(1))
                total_tests = int(score_match.group(2))
                score = passed_tests / total_tests
                return (score >= 0.5, {"compiled": True, "passed": passed_tests, "total": total_tests, "output": output, "score": score}, score, None)
            return (False, {"compiled": True, "error": "Could not parse score", "output": output, "score": 0.0}, 0.0, None)
        except subprocess.TimeoutExpired:
            return (False, {"compiled": True, "error": "Execution timed out", "score": 0.0}, 0.0, None)