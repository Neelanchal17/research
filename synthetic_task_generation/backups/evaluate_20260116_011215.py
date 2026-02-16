#!/usr/bin/env python3
"""
Evaluation script for: Dual-Copy Superblock Manager
Compiles and runs the student's C code with the test harness.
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
#include <stdbool.h>
#include <stdint.h>

#define SUPERBLOCK_SIZE 512

typedef struct {
    uint32_t magic;
    uint32_t version;
    uint64_t block_count;
    uint64_t free_blocks;
    uint64_t root_inode;
    uint32_t checksum;
    uint32_t sequence;
} Superblock;

typedef struct {
    Superblock copy_a;
    Superblock copy_b;
    int active_copy;
    bool copy_a_valid;
    bool copy_b_valid;
    uint32_t updates;
} DualSuperblock;

void dsb_init(DualSuperblock *dsb, uint64_t block_count);
bool dsb_read(DualSuperblock *dsb, Superblock *out);
bool dsb_update(DualSuperblock *dsb, const Superblock *new_sb);
bool dsb_recover(DualSuperblock *dsb);
uint32_t dsb_compute_checksum(const Superblock *sb);
bool dsb_validate(const Superblock *sb);
void dsb_get_status(DualSuperblock *dsb, int *active, bool *a_valid, bool *b_valid);
'''

TEST_HARNESS = '''
int main() {
    int passed = 0, total = 5;

    printf("Test 1: Initialize dual superblock... ");
    {
        DualSuperblock dsb;
        dsb_init(&dsb, 1000);
        if (dsb.copy_a.block_count == 1000 && dsb.copy_b.block_count == 1000) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 2: Read superblock... ");
    {
        DualSuperblock dsb;
        dsb_init(&dsb, 2000);
        Superblock sb;
        bool ok = dsb_read(&dsb, &sb);
        if (ok && sb.block_count == 2000) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 3: Update superblock... ");
    {
        DualSuperblock dsb;
        dsb_init(&dsb, 1000);
        Superblock new_sb;
        dsb_read(&dsb, &new_sb);
        new_sb.free_blocks = 500;
        dsb_update(&dsb, &new_sb);
        Superblock check;
        dsb_read(&dsb, &check);
        if (check.free_blocks == 500) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 4: Checksum validation... ");
    {
        DualSuperblock dsb;
        dsb_init(&dsb, 1000);
        Superblock sb;
        dsb_read(&dsb, &sb);
        uint32_t checksum = dsb_compute_checksum(&sb);
        sb.checksum = checksum;
        if (dsb_validate(&sb)) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 5: Recovery from corruption... ");
    {
        DualSuperblock dsb;
        dsb_init(&dsb, 1000);
        dsb.copy_a.magic = 0xDEADBEEF;
        dsb.copy_a_valid = false;
        bool ok = dsb_recover(&dsb);
        Superblock sb;
        dsb_read(&dsb, &sb);
        if (ok && sb.block_count == 1000) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("\\nScore: %d/%d\\n", passed, total);
    return 0;
}
'''

def extract_c_code(response: str) -> str:
    """Extract C code from markdown code blocks or raw text."""
    pattern = r'```c\s*(.*?)```'
    matches = re.findall(pattern, response, re.DOTALL)
    if matches:
        return '\n'.join(matches)

    pattern = r'```\s*(.*?)```'
    matches = re.findall(pattern, response, re.DOTALL)
    if matches:
        return '\n'.join(matches)

    return response

def evaluate_llm_response(response: Response_structure) -> tuple:
    """Evaluate the student's C code implementation."""
    response_str = response.code
    student_code = extract_c_code(response_str)

    full_code = HEADER_CODE + '\n' + student_code + '\n' + TEST_HARNESS

    with tempfile.TemporaryDirectory() as tmpdir:
        src_file = os.path.join(tmpdir, 'solution.c')
        exe_file = os.path.join(tmpdir, 'solution')

        with open(src_file, 'w') as f:
            f.write(full_code)

        compile_result = subprocess.run(
            ['gcc', '-o', exe_file, src_file, '-lm'],
            capture_output=True,
            text=True,
            timeout=30
        )

        if compile_result.returncode != 0:
            _score = 0.0
            _passed = _score >= 0.5
            return (_passed, {"score": 0.0,
                "compiled": False,
                "error": compile_result.stderr}, _score, None)

        try:
            run_result = subprocess.run(
                [exe_file],
                capture_output=True,
                text=True,
                timeout=30
            )
            output = run_result.stdout

            score_match = re.search(r'Score:\s*(\d+)/(\d+)', output)
            if score_match:
                passed = int(score_match.group(1))
                total = int(score_match.group(2))
                _score = passed / total
                _passed = _score >= 0.5
                return (_passed, {"score": passed / total,
                    "passed": passed,
                    "total": total,
                    "compiled": True,
                    "output": output}, _score, None)
            else:
                _score = 0.0
                _passed = _score >= 0.5
                return (_passed, {"score": 0.0,
                    "compiled": True,
                    "error": "Could not parse score from output",
                    "output": output}, _score, None)
        except subprocess.TimeoutExpired:
            _score = 0.0
            _passed = _score >= 0.5
            return (_passed, {"score": 0.0,
                "compiled": True,
                "error": "Execution timed out"}, _score, None)
        except Exception as e:
            _score = 0.0
            _passed = _score >= 0.5
            return (_passed, {"score": 0.0,
                "compiled": True,
                "error": str(e)}, _score, None)


if __name__ == "__main__":
    test_code = '''
#define SB_MAGIC 0x53425F4D

uint32_t dsb_compute_checksum(const Superblock *sb) {
    uint32_t sum = 0;
    const uint8_t *p = (const uint8_t*)sb;
    for (size_t i = 0; i < sizeof(Superblock) - sizeof(uint32_t); i++)
        sum += p[i];
    return sum;
}

bool dsb_validate(const Superblock *sb) {
    return sb->checksum == dsb_compute_checksum(sb);
}

void dsb_init(DualSuperblock *dsb, uint64_t block_count) {
    memset(dsb, 0, sizeof(DualSuperblock));
    dsb->copy_a.magic = SB_MAGIC;
    dsb->copy_a.version = 1;
    dsb->copy_a.block_count = block_count;
    dsb->copy_a.free_blocks = block_count;
    dsb->copy_a.sequence = 1;
    dsb->copy_a.checksum = dsb_compute_checksum(&dsb->copy_a);
    memcpy(&dsb->copy_b, &dsb->copy_a, sizeof(Superblock));
    dsb->copy_a_valid = true;
    dsb->copy_b_valid = true;
    dsb->active_copy = 0;
}

bool dsb_read(DualSuperblock *dsb, Superblock *out) {
    if (dsb->active_copy == 0 && dsb->copy_a_valid) {
        memcpy(out, &dsb->copy_a, sizeof(Superblock));
        return true;
    } else if (dsb->copy_b_valid) {
        memcpy(out, &dsb->copy_b, sizeof(Superblock));
        return true;
    }
    return false;
}

bool dsb_update(DualSuperblock *dsb, const Superblock *new_sb) {
    Superblock updated = *new_sb;
    updated.sequence++;
    updated.checksum = dsb_compute_checksum(&updated);
    if (dsb->active_copy == 0) {
        memcpy(&dsb->copy_b, &updated, sizeof(Superblock));
        dsb->copy_b_valid = true;
        dsb->active_copy = 1;
    } else {
        memcpy(&dsb->copy_a, &updated, sizeof(Superblock));
        dsb->copy_a_valid = true;
        dsb->active_copy = 0;
    }
    dsb->updates++;
    return true;
}

bool dsb_recover(DualSuperblock *dsb) {
    if (dsb->copy_a_valid && dsb->copy_b_valid) {
        dsb->active_copy = (dsb->copy_a.sequence >= dsb->copy_b.sequence) ? 0 : 1;
    } else if (dsb->copy_a_valid) {
        dsb->active_copy = 0;
    } else if (dsb->copy_b_valid) {
        dsb->active_copy = 1;
    } else {
        return false;
    }
    return true;
}

void dsb_get_status(DualSuperblock *dsb, int *active, bool *a_valid, bool *b_valid) {
    *active = dsb->active_copy;
    *a_valid = dsb->copy_a_valid;
    *b_valid = dsb->copy_b_valid;
}
'''
    result = evaluate_llm_response(Response_structure(code=test_code))
    print(f"Test result: {result}")
