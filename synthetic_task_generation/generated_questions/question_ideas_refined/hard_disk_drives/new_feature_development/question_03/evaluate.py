#!/usr/bin/env python3
"""Evaluation script for: Write-Behind Caching with Dirty Block Tracking"""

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

#define CACHE_SIZE 16
#define BLOCK_SIZE 512

typedef struct {
    int block_id;
    uint8_t data[BLOCK_SIZE];
    int valid;
    int dirty;
    uint64_t write_time;
} cache_entry_t;

typedef struct {
    cache_entry_t entries[CACHE_SIZE];
    int num_entries;
    uint64_t current_time;
} write_cache_t;

/* Track disk writes for testing */
static int disk_writes = 0;
static int last_written_block = -1;

void write_to_disk(int block_id, const uint8_t *data) {
    (void)data;
    disk_writes++;
    last_written_block = block_id;
}

write_cache_t *cache_create(void) {
    write_cache_t *c = calloc(1, sizeof(write_cache_t));
    c->current_time = 1;
    return c;
}
'''

TEST_HARNESS = '''
int main() {
    int passed = 0, total = 5;
    uint8_t buf[BLOCK_SIZE];

    printf("Test 1: Write to cache marks block dirty... ");
    {
        write_cache_t *c = cache_create();
        uint8_t data[BLOCK_SIZE] = {1, 2, 3};
        int ret = cache_write(c, 100, data);
        /* Find the entry and check it's dirty */
        int found_dirty = 0;
        for (int i = 0; i < CACHE_SIZE; i++) {
            if (c->entries[i].valid && c->entries[i].block_id == 100 && c->entries[i].dirty) {
                found_dirty = 1;
                break;
            }
        }
        if (ret == 0 && found_dirty) {
            printf("PASS\\n"); passed++;
        } else {
            printf("FAIL\\n");
        }
    }

    printf("Test 2: Read returns cached data... ");
    {
        write_cache_t *c = cache_create();
        uint8_t data[BLOCK_SIZE] = {42, 43, 44};
        cache_write(c, 200, data);
        memset(buf, 0, BLOCK_SIZE);
        int ret = cache_read(c, 200, buf);
        if (ret == 0 && buf[0] == 42 && buf[1] == 43) {
            printf("PASS\\n"); passed++;
        } else {
            printf("FAIL (ret=%d, buf[0]=%d)\\n", ret, buf[0]);
        }
    }

    printf("Test 3: Read miss returns -1... ");
    {
        write_cache_t *c = cache_create();
        int ret = cache_read(c, 999, buf);
        if (ret == -1) {
            printf("PASS\\n"); passed++;
        } else {
            printf("FAIL\\n");
        }
    }

    printf("Test 4: Flush oldest writes to disk... ");
    {
        write_cache_t *c = cache_create();
        uint8_t d1[BLOCK_SIZE] = {1};
        uint8_t d2[BLOCK_SIZE] = {2};
        cache_write(c, 10, d1);
        c->current_time++;
        cache_write(c, 20, d2);
        disk_writes = 0;
        last_written_block = -1;
        cache_flush_oldest(c);
        if (disk_writes == 1 && last_written_block == 10) {
            printf("PASS\\n"); passed++;
        } else {
            printf("FAIL (writes=%d, block=%d)\\n", disk_writes, last_written_block);
        }
    }

    printf("Test 5: Sync flushes all dirty blocks... ");
    {
        write_cache_t *c = cache_create();
        uint8_t d[BLOCK_SIZE] = {0};
        cache_write(c, 1, d);
        cache_write(c, 2, d);
        cache_write(c, 3, d);
        disk_writes = 0;
        cache_sync(c);
        /* Check no more dirty blocks */
        int dirty_count = 0;
        for (int i = 0; i < CACHE_SIZE; i++) {
            if (c->entries[i].valid && c->entries[i].dirty) dirty_count++;
        }
        if (disk_writes >= 3 && dirty_count == 0) {
            printf("PASS\\n"); passed++;
        } else {
            printf("FAIL (writes=%d, dirty=%d)\\n", disk_writes, dirty_count);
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
