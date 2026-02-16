#!/usr/bin/env python3
"""Evaluation for multi-stream FTL."""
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

#define MAX_STREAMS 4
#define PAGES_PER_BLOCK 8
#define PAGE_SIZE 4096

typedef struct {
    uint32_t s_current_block;
    uint32_t s_next_page;
    uint64_t s_bytes_written;
    int s_initialized;
} stream_t;

typedef struct {
    stream_t streams[MAX_STREAMS];
    uint32_t next_free_block;
} multistream_ftl_t;

uint32_t alloc_block(multistream_ftl_t *ftl) {
    return ftl->next_free_block++;
}

void flash_program_page(uint32_t block, uint32_t page, const void *data) {
    /* Mock - just pretend to write */
}

multistream_ftl_t *ftl_create(void) {
    multistream_ftl_t *ftl = calloc(1, sizeof(*ftl));
    ftl->next_free_block = 1;
    return ftl;
}
'''

TEST_HARNESS = '''
int main(void) {
    int passed = 0, total = 4;
    char data[PAGE_SIZE] = {0};

    printf("Test 1: Stream init... ");
    {
        multistream_ftl_t *ftl = ftl_create();
        int ret = stream_init(ftl, 0);
        if (ret == 0 && ftl->streams[0].s_initialized) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 2: Write to stream... ");
    {
        multistream_ftl_t *ftl = ftl_create();
        stream_init(ftl, 0);
        int ret = stream_write(ftl, 0, 100, data);
        if (ret == 0 && ftl->streams[0].s_next_page == 1) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 3: Stats tracking... ");
    {
        multistream_ftl_t *ftl = ftl_create();
        stream_init(ftl, 0);
        stream_write(ftl, 0, 100, data);
        stream_write(ftl, 0, 101, data);
        uint64_t stats = stream_get_stats(ftl, 0);
        if (stats == 2 * PAGE_SIZE) { printf("PASS\\n"); passed++; }
        else printf("FAIL (expected %d, got %lu)\\n", 2 * PAGE_SIZE, stats);
    }

    printf("Test 4: Invalid stream returns error... ");
    {
        multistream_ftl_t *ftl = ftl_create();
        int ret = stream_write(ftl, MAX_STREAMS + 1, 100, data);
        if (ret == -1) { printf("PASS\\n"); passed++; }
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