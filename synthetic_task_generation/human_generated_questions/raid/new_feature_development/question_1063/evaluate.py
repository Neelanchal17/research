#!/usr/bin/env python3
"""Evaluation for RAID-6 dual parity implementation."""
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

#define BLOCK_SIZE 64
#define NUM_DATA_DISKS 3

typedef struct {
    int num_data_disks;
    void **disks;  /* num_data_disks + 2 (for P and Q) */
} raid6_t;

/* GF(2^8) multiplication using generator polynomial 0x11d */
uint8_t gf_mul(uint8_t a, uint8_t b) {
    uint8_t result = 0;
    while (b) {
        if (b & 1) result ^= a;
        a = (a << 1) ^ ((a & 0x80) ? 0x1d : 0);
        b >>= 1;
    }
    return result;
}

/* Generator coefficients: g^i for Q computation */
uint8_t gen_coeff(int i) {
    uint8_t g = 2;  /* Generator */
    uint8_t r = 1;
    for (int j = 0; j < i; j++) r = gf_mul(r, g);
    return r;
}

static int write_calls = 0;

void disk_write(void *disk, uint64_t off, const void *buf, size_t len) {
    write_calls++;
    memcpy((char*)disk + off, buf, len);
}

raid6_t *raid6_create(void) {
    raid6_t *r = calloc(1, sizeof(*r));
    r->num_data_disks = NUM_DATA_DISKS;
    r->disks = calloc(NUM_DATA_DISKS + 2, sizeof(void*));
    for (int i = 0; i < NUM_DATA_DISKS + 2; i++) {
        r->disks[i] = calloc(1024, 1);
    }
    return r;
}
'''

TEST_HARNESS = '''
int main(void) {
    int passed = 0, total = 4;
    uint8_t d0[BLOCK_SIZE], d1[BLOCK_SIZE], d2[BLOCK_SIZE];
    const void *data[3] = {d0, d1, d2};
    uint8_t p[BLOCK_SIZE], q[BLOCK_SIZE];

    printf("Test 1: P is XOR of data blocks... ");
    {
        memset(d0, 0xAA, BLOCK_SIZE);
        memset(d1, 0x55, BLOCK_SIZE);
        memset(d2, 0x00, BLOCK_SIZE);
        raid6_compute_p(data, 3, p, BLOCK_SIZE);
        /* 0xAA ^ 0x55 ^ 0x00 = 0xFF */
        if (p[0] == 0xFF) { printf("PASS\\n"); passed++; }
        else printf("FAIL (p[0]=0x%02X)\\n", p[0]);
    }

    printf("Test 2: Q uses GF multiplication... ");
    {
        memset(d0, 1, BLOCK_SIZE);
        memset(d1, 0, BLOCK_SIZE);
        memset(d2, 0, BLOCK_SIZE);
        raid6_compute_q(data, 3, q, BLOCK_SIZE);
        /* Q = d0*g^0 + d1*g^1 + d2*g^2 = 1*1 + 0 + 0 = 1 */
        if (q[0] == 1) { printf("PASS\\n"); passed++; }
        else printf("FAIL (q[0]=%d)\\n", q[0]);
    }

    printf("Test 3: Write stripe calls disk_write... ");
    {
        raid6_t *r = raid6_create();
        memset(d0, 1, BLOCK_SIZE);
        memset(d1, 2, BLOCK_SIZE);
        memset(d2, 3, BLOCK_SIZE);
        write_calls = 0;
        raid6_write_stripe(r, 0, data);
        if (write_calls == 5) { printf("PASS\\n"); passed++; }  /* 3 data + P + Q */
        else printf("FAIL (write_calls=%d)\\n", write_calls);
    }

    printf("Test 4: P and Q are different... ");
    {
        memset(d0, 0x12, BLOCK_SIZE);
        memset(d1, 0x34, BLOCK_SIZE);
        memset(d2, 0x56, BLOCK_SIZE);
        raid6_compute_p(data, 3, p, BLOCK_SIZE);
        raid6_compute_q(data, 3, q, BLOCK_SIZE);
        if (memcmp(p, q, BLOCK_SIZE) != 0) { printf("PASS\\n"); passed++; }
        else printf("FAIL (P == Q)\\n");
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
