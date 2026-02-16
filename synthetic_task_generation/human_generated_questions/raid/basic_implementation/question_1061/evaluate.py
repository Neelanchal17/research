#!/usr/bin/env python3
"""
Evaluation script for: RAID-5 Write Implementation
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

#define CHUNK_SIZE 64

typedef struct raid5 {
    int num_disks;
    void **disks;
} raid5_t;

static char disk_data[4][1024];
static int read_count = 0;
static int write_count = 0;

int parity_disk(raid5_t *r, uint64_t stripe) {
    return (r->num_disks - 1) - (stripe % r->num_disks);
}

void disk_read(void *disk, uint64_t off, void *buf, size_t len) {
    int d = (int)(intptr_t)disk;
    memcpy(buf, &disk_data[d][off], len);
    read_count++;
}

void disk_write(void *disk, uint64_t off, const void *buf, size_t len) {
    int d = (int)(intptr_t)disk;
    memcpy(&disk_data[d][off], buf, len);
    write_count++;
}

void xor_buffers(void *dst, const void *src, size_t len) {
    unsigned char *d = (unsigned char *)dst;
    const unsigned char *s = (const unsigned char *)src;
    for (size_t i = 0; i < len; i++) d[i] ^= s[i];
}

void init_disks() {
    memset(disk_data, 0, sizeof(disk_data));
    read_count = 0;
    write_count = 0;
}
'''

TEST_HARNESS = '''
int main() {
    int passed = 0, total = 4;
    void *disks[4] = {(void*)0, (void*)1, (void*)2, (void*)3};
    raid5_t r = {.num_disks = 4, .disks = disks};

    printf("Test 1: Reads old data and parity... ");
    {
        init_disks();
        char data[CHUNK_SIZE];
        memset(data, 0xAA, CHUNK_SIZE);
        raid5_write_chunk(&r, 0, 0, data);
        if (read_count == 2) {
            printf("PASS\\n"); passed++;
        } else {
            printf("FAIL (reads=%d, expected 2)\\n", read_count);
        }
    }

    printf("Test 2: Writes data and parity... ");
    {
        init_disks();
        char data[CHUNK_SIZE];
        memset(data, 0xBB, CHUNK_SIZE);
        raid5_write_chunk(&r, 0, 0, data);
        if (write_count == 2) {
            printf("PASS\\n"); passed++;
        } else {
            printf("FAIL (writes=%d, expected 2)\\n", write_count);
        }
    }

    printf("Test 3: Parity is correct (P = D0 XOR D1 XOR D2)... ");
    {
        init_disks();
        /* Write to all data chunks, verify parity */
        char d0[CHUNK_SIZE], d1[CHUNK_SIZE], d2[CHUNK_SIZE];
        memset(d0, 0x11, CHUNK_SIZE);
        memset(d1, 0x22, CHUNK_SIZE);
        memset(d2, 0x44, CHUNK_SIZE);
        /* Stripe 0: parity on disk 3 */
        raid5_write_chunk(&r, 0, 0, d0);
        raid5_write_chunk(&r, 0, 1, d1);
        raid5_write_chunk(&r, 0, 2, d2);
        /* Verify XOR: 0x11 ^ 0x22 ^ 0x44 = 0x77 */
        if (disk_data[3][0] == 0x77) {
            printf("PASS\\n"); passed++;
        } else {
            printf("FAIL (parity=0x%02X, expected 0x77)\\n",
                   (unsigned char)disk_data[3][0]);
        }
    }

    printf("Test 4: Returns 0 on success... ");
    {
        init_disks();
        char data[CHUNK_SIZE] = {0};
        int ret = raid5_write_chunk(&r, 0, 0, data);
        if (ret == 0) {
            printf("PASS\\n"); passed++;
        } else {
            printf("FAIL (ret=%d)\\n", ret);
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