#!/usr/bin/env python3
"""Evaluation script for: FTL Write Buffer Optimization"""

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

#define PAGE_SIZE 4096

typedef struct {
    uint8_t wb_data[PAGE_SIZE];
    int wb_used;
    int wb_page_writes;
} write_buffer_t;

int flash_write_count = 0;
void flash_write_page(uint8_t *data) {
    (void)data;
    flash_write_count++;
}

write_buffer_t *buffer_create(void) {
    return calloc(1, sizeof(write_buffer_t));
}
'''

TEST_HARNESS = '''
int main() {
    int passed = 0, total = 4;

    printf("Test 1: Small writes coalesce... ");
    {
        flash_write_count = 0;
        write_buffer_t *wb = buffer_create();
        uint8_t data[512];
        memset(data, 'A', 512);
        buffer_write(wb, data, 512);
        buffer_write(wb, data, 512);
        /* Should not flush yet - only 1024 bytes */
        if (flash_write_count == 0 && wb->wb_used == 1024) {
            printf("PASS\\n"); passed++;
        } else {
            printf("FAIL (writes=%d, used=%d)\\n", flash_write_count, wb->wb_used);
        }
    }

    printf("Test 2: Flushes when buffer full... ");
    {
        flash_write_count = 0;
        write_buffer_t *wb = buffer_create();
        uint8_t data[1024];
        memset(data, 'B', 1024);
        for (int i = 0; i < 4; i++) {
            buffer_write(wb, data, 1024);
        }
        /* 4KB written, should trigger one flush */
        if (flash_write_count >= 1) {
            printf("PASS\\n"); passed++;
        } else {
            printf("FAIL (writes=%d)\\n", flash_write_count);
        }
    }

    printf("Test 3: Explicit flush works... ");
    {
        flash_write_count = 0;
        write_buffer_t *wb = buffer_create();
        uint8_t data[100];
        buffer_write(wb, data, 100);
        buffer_flush(wb);
        if (flash_write_count == 1 && wb->wb_used == 0) {
            printf("PASS\\n"); passed++;
        } else {
            printf("FAIL\\n");
        }
    }

    printf("Test 4: Coalescing reduces writes... ");
    {
        flash_write_count = 0;
        write_buffer_t *wb = buffer_create();
        uint8_t data[512];
        /* Write 8KB in 512-byte chunks */
        for (int i = 0; i < 16; i++) {
            buffer_write(wb, data, 512);
        }
        buffer_flush(wb);
        /* Should need at most 2 page writes for 8KB */
        if (flash_write_count <= 2) {
            printf("PASS\\n"); passed++;
        } else {
            printf("FAIL (got %d writes)\\n", flash_write_count);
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