#!/usr/bin/env python3
"""
Evaluation script for: Inode Bitmap Allocation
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

typedef struct {
    uint64_t ia_total;
    uint64_t ia_free;
    uint64_t ia_first_free;
    uint8_t *ia_bitmap;
} inode_allocator_t;

void set_bit(uint8_t *bitmap, uint64_t bit) {
    bitmap[bit / 8] |= (1 << (bit % 8));
}

void clear_bit(uint8_t *bitmap, uint64_t bit) {
    bitmap[bit / 8] &= ~(1 << (bit % 8));
}

int test_bit(uint8_t *bitmap, uint64_t bit) {
    return (bitmap[bit / 8] >> (bit % 8)) & 1;
}

inode_allocator_t *ia_init(uint64_t total) {
    inode_allocator_t *ia = calloc(1, sizeof(inode_allocator_t));
    ia->ia_total = total;
    ia->ia_free = total;
    ia->ia_first_free = 0;
    ia->ia_bitmap = calloc((total + 7) / 8, 1);
    return ia;
}
'''

TEST_HARNESS = '''
int main() {
    int passed = 0, total = 4;

    printf("Test 1: First allocation returns 0... ");
    {
        inode_allocator_t *ia = ia_init(100);
        int64_t ino = inode_alloc(ia);
        if (ino == 0 && ia->ia_free == 99 && test_bit(ia->ia_bitmap, 0)) {
            printf("PASS\\n"); passed++;
        } else {
            printf("FAIL (ino=%ld, free=%lu)\\n", (long)ino, ia->ia_free);
        }
    }

    printf("Test 2: Sequential allocations... ");
    {
        inode_allocator_t *ia = ia_init(100);
        int64_t i0 = inode_alloc(ia);
        int64_t i1 = inode_alloc(ia);
        int64_t i2 = inode_alloc(ia);
        if (i0 == 0 && i1 == 1 && i2 == 2 && ia->ia_free == 97) {
            printf("PASS\\n"); passed++;
        } else {
            printf("FAIL\\n");
        }
    }

    printf("Test 3: Free then realloc... ");
    {
        inode_allocator_t *ia = ia_init(100);
        int64_t i0 = inode_alloc(ia);
        int64_t i1 = inode_alloc(ia);
        inode_free(ia, i0);
        int64_t i2 = inode_alloc(ia);
        if (i2 == 0 && ia->ia_free == 98) {
            printf("PASS\\n"); passed++;
        } else {
            printf("FAIL (i2=%ld)\\n", (long)i2);
        }
    }


    printf("Test 4: Returns -1 when full... ");
    {
        inode_allocator_t *ia = ia_init(3);
        inode_alloc(ia);
        inode_alloc(ia);
        inode_alloc(ia);
        int64_t ino = inode_alloc(ia);
        if (ino == -1) {
            printf("PASS\\n"); passed++;
        } else {
            printf("FAIL (ino=%ld)\\n", (long)ino);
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