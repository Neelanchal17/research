#!/usr/bin/env python3
"""Evaluation for COW snapshot implementation."""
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

#define MAX_BLOCKS 256
#define MAX_SNAPSHOTS 8

typedef struct {
    int refcount;          /* Number of references to this block */
    char data[64];         /* Simplified block data */
} block_t;

typedef struct {
    uint64_t root_block;   /* Root block at snapshot time */
    int active;
} snapshot_t;

typedef struct {
    block_t blocks[MAX_BLOCKS];
    int block_used[MAX_BLOCKS];
    snapshot_t snapshots[MAX_SNAPSHOTS];
    uint64_t current_root;
    int next_snap_id;
} cow_fs_t;

uint64_t alloc_block(cow_fs_t *fs) {
    for (int i = 1; i < MAX_BLOCKS; i++) {
        if (!fs->block_used[i]) {
            fs->block_used[i] = 1;
            fs->blocks[i].refcount = 1;
            return i;
        }
    }
    return (uint64_t)-1;
}

void free_block(cow_fs_t *fs, uint64_t blk) {
    if (blk < MAX_BLOCKS) {
        fs->block_used[blk] = 0;
        fs->blocks[blk].refcount = 0;
    }
}

void copy_block(cow_fs_t *fs, uint64_t dst, uint64_t src) {
    memcpy(&fs->blocks[dst].data, &fs->blocks[src].data, 64);
}

cow_fs_t *cow_fs_init(void) {
    cow_fs_t *fs = calloc(1, sizeof(*fs));
    fs->current_root = alloc_block(fs);
    strcpy(fs->blocks[fs->current_root].data, "root");
    return fs;
}
'''

TEST_HARNESS = '''
int main(void) {
    int passed = 0, total = 4;

    printf("Test 1: Create snapshot... ");
    {
        cow_fs_t *fs = cow_fs_init();
        int snap_id = snapshot_create(fs);
        if (snap_id >= 0 && fs->snapshots[snap_id].active &&
            fs->blocks[fs->current_root].refcount == 2) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 2: COW creates new block when shared... ");
    {
        cow_fs_t *fs = cow_fs_init();
        uint64_t orig_root = fs->current_root;
        snapshot_create(fs);
        uint64_t new_blk = cow_block(fs, orig_root);
        if (new_blk != orig_root && fs->block_used[new_blk]) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 3: No COW when not shared... ");
    {
        cow_fs_t *fs = cow_fs_init();
        uint64_t blk = alloc_block(fs);
        uint64_t result = cow_block(fs, blk);
        if (result == blk) { printf("PASS\\n"); passed++; }
        else printf("FAIL\\n");
    }

    printf("Test 4: Delete snapshot decrements refcount... ");
    {
        cow_fs_t *fs = cow_fs_init();
        uint64_t root = fs->current_root;
        int snap_id = snapshot_create(fs);
        int old_ref = fs->blocks[root].refcount;
        snapshot_delete(fs, snap_id);
        if (fs->blocks[root].refcount == old_ref - 1 && !fs->snapshots[snap_id].active) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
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