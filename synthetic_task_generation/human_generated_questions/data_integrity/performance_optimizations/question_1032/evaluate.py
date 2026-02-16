#!/usr/bin/env python3
"""Evaluation script for: CRC32C Optimization"""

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

/* Simplified CRC32C table (first 16 entries shown, full table in real impl) */
uint32_t crc32c_table[256] = {
    0x00000000, 0xF26B8303, 0xE13B70F7, 0x1350F3F4,
    0xC79A971F, 0x35F1141C, 0x26A1E7E8, 0xD4CA64EB,
    0x8AD958CF, 0x78B2DBCC, 0x6BE22838, 0x9989AB3B,
    0x4D43CFD0, 0xBF284CD3, 0xAC78BF27, 0x5E133C24,
    /* ... remaining entries initialized to 0 for testing ... */
};

/* Reference slow implementation */
uint32_t crc32c_slow(uint32_t crc, const uint8_t *data, size_t len) {
    crc = ~crc;
    for (size_t i = 0; i < len; i++) {
        crc = crc32c_table[(crc ^ data[i]) & 0xFF] ^ (crc >> 8);
    }
    return ~crc;
}
'''

TEST_HARNESS = '''
int main() {
    int passed = 0, total = 4;

    printf("Test 1: Empty data returns initial CRC inverted... ");
    {
        uint32_t result = crc32c_optimized(0, NULL, 0);
        if (result == 0xFFFFFFFF) {  /* ~0 when no data */
            printf("PASS\\n"); passed++;
        } else {
            printf("FAIL (got 0x%08X)\\n", result);
        }
    }

    printf("Test 2: Single byte matches slow impl... ");
    {
        uint8_t data[] = {0x42};
        uint32_t slow = crc32c_slow(0, data, 1);
        uint32_t fast = crc32c_optimized(0, data, 1);
        if (slow == fast) {
            printf("PASS\\n"); passed++;
        } else {
            printf("FAIL (slow=0x%08X, fast=0x%08X)\\n", slow, fast);
        }
    }

    printf("Test 3: Multi-byte matches slow impl... ");
    {
        uint8_t data[] = {0x01, 0x02, 0x03, 0x04, 0x05, 0x06, 0x07, 0x08, 0x09, 0x0A};
        uint32_t slow = crc32c_slow(0, data, 10);
        uint32_t fast = crc32c_optimized(0, data, 10);
        if (slow == fast) {
            printf("PASS\\n"); passed++;
        } else {
            printf("FAIL (slow=0x%08X, fast=0x%08X)\\n", slow, fast);
        }
    }

    printf("Test 4: Large block matches slow impl... ");
    {
        uint8_t *data = malloc(4096);
        for (int i = 0; i < 4096; i++) data[i] = i & 0xFF;
        uint32_t slow = crc32c_slow(0, data, 4096);
        uint32_t fast = crc32c_optimized(0, data, 4096);
        free(data);
        if (slow == fast) {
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
                p = int(score_match.group(1))
                t = int(score_match.group(2))
                score = p / t
                return (score >= 0.5, {"score": score, "passed": p, "total": t, "compiled": True, "output": output}, score, None)
            return (False, {"score": 0.0, "compiled": True, "error": "Could not parse score", "output": output}, 0.0, None)
        except subprocess.TimeoutExpired:
            return (False, {"score": 0.0, "compiled": True, "error": "Execution timed out"}, 0.0, None)
        except Exception as e:
            return (False, {"score": 0.0, "compiled": True, "error": str(e)}, 0.0, None)