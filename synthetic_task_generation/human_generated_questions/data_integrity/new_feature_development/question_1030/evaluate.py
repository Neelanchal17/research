#!/usr/bin/env python3
"""Evaluation for T10 DIF implementation."""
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

#define SECTOR_SIZE 512
#define DIF_TYPE1 1
#define DIF_TYPE2 2
#define DIF_TYPE3 3

typedef struct __attribute__((packed)) {
    uint16_t guard_tag;
    uint16_t app_tag;
    uint32_t ref_tag;
} dif_tuple_t;

/* Byte swap helpers */
static inline uint16_t htobe16_local(uint16_t x) {
    return ((x & 0xFF) << 8) | ((x >> 8) & 0xFF);
}
static inline uint32_t htobe32_local(uint32_t x) {
    return ((x & 0xFF) << 24) | ((x & 0xFF00) << 8) |
           ((x >> 8) & 0xFF00) | ((x >> 24) & 0xFF);
}
static inline uint16_t be16toh_local(uint16_t x) { return htobe16_local(x); }
static inline uint32_t be32toh_local(uint32_t x) { return htobe32_local(x); }
'''

TEST_HARNESS = '''
int main(void) {
    int passed = 0, total = 4;
    uint8_t sector[SECTOR_SIZE];

    printf("Test 1: CRC calculation... ");
    {
        memset(sector, 0, SECTOR_SIZE);
        uint16_t crc1 = crc_t10dif(sector, SECTOR_SIZE);
        sector[0] = 1;
        uint16_t crc2 = crc_t10dif(sector, SECTOR_SIZE);
        if (crc1 != crc2) { printf("PASS\\n"); passed++; }
        else printf("FAIL\\n");
    }

    printf("Test 2: Tuple generation TYPE1... ");
    {
        memset(sector, 'A', SECTOR_SIZE);
        dif_tuple_t tuple;
        dif_generate_tuple(&tuple, sector, 12345, 0x1234, DIF_TYPE1);
        uint16_t expected_crc = crc_t10dif(sector, SECTOR_SIZE);
        int ok = (be16toh_local(tuple.guard_tag) == expected_crc);
        ok = ok && (be16toh_local(tuple.app_tag) == 0x1234);
        ok = ok && (be32toh_local(tuple.ref_tag) == 12345);
        if (ok) { printf("PASS\\n"); passed++; }
        else printf("FAIL\\n");
    }

    printf("Test 3: Verification detects corruption... ");
    {
        memset(sector, 'B', SECTOR_SIZE);
        dif_tuple_t tuple;
        dif_generate_tuple(&tuple, sector, 100, 0, DIF_TYPE1);
        sector[256] ^= 0xFF;  /* Corrupt data */
        int ret = dif_verify_tuple(&tuple, sector, 100, 0, DIF_TYPE1);
        if (ret == -1) { printf("PASS\\n"); passed++; }
        else printf("FAIL (expected -1, got %d)\\n", ret);
    }

    printf("Test 4: TYPE3 ignores ref_tag... ");
    {
        memset(sector, 'C', SECTOR_SIZE);
        dif_tuple_t tuple;
        dif_generate_tuple(&tuple, sector, 100, 0, DIF_TYPE3);
        int ret = dif_verify_tuple(&tuple, sector, 9999, 0, DIF_TYPE3);
        if (ret == 0) { printf("PASS\\n"); passed++; }
        else printf("FAIL\\n");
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
        return (False, {"error": "No code found", "score": 0.0}, 0.0, None)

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
                p = int(score_match.group(1))
                t = int(score_match.group(2))
                score = p / t
                return (score >= 0.5, {"compiled": True, "passed": p, "total": t, "output": output, "score": score}, score, None)
            return (False, {"compiled": True, "error": "Could not parse score", "output": output, "score": 0.0}, 0.0, None)
        except subprocess.TimeoutExpired:
            return (False, {"compiled": True, "error": "Execution timed out", "score": 0.0}, 0.0, None)