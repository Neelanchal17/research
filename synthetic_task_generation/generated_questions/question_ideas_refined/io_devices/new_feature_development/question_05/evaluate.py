#!/usr/bin/env python3
"""Evaluation script for: io_uring Submission Queue Batching"""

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

#define IORING_OP_READ 0
#define IORING_OP_WRITE 1

typedef struct {
    uint8_t opcode;
    int fd;
    uint64_t off;
    void *buf;
    uint32_t len;
    uint64_t user_data;
} io_uring_sqe;

typedef struct {
    io_uring_sqe *sqes;
    uint32_t *sq_array;
    uint32_t sq_entries;
    uint32_t sq_head;
    uint32_t sq_tail;
    uint32_t sq_mask;
    uint32_t pending;
} io_uring_t;

static int kernel_submissions = 0;
static int last_submit_count = 0;

int submit_to_kernel(io_uring_t *ring, int count) {
    kernel_submissions++;
    last_submit_count = count;
    /* Simulate kernel consuming the entries */
    ring->sq_head += count;
    return count;
}

io_uring_t *uring_create(int entries) {
    io_uring_t *ring = calloc(1, sizeof(io_uring_t));
    ring->sq_entries = entries;
    ring->sq_mask = entries - 1;
    ring->sqes = calloc(entries, sizeof(io_uring_sqe));
    ring->sq_array = calloc(entries, sizeof(uint32_t));
    for (int i = 0; i < entries; i++) ring->sq_array[i] = i;
    return ring;
}
'''

TEST_HARNESS = '''
int main() {
    int passed = 0, total = 5;
    char buf[4096];

    printf("Test 1: Get SQE returns valid pointer... ");
    {
        io_uring_t *ring = uring_create(8);
        io_uring_sqe *sqe = uring_get_sqe(ring);
        if (sqe != NULL) {
            printf("PASS\\n"); passed++;
        } else {
            printf("FAIL\\n");
        }
    }

    printf("Test 2: Get SQE returns NULL when full... ");
    {
        io_uring_t *ring = uring_create(4);
        for (int i = 0; i < 4; i++) uring_get_sqe(ring);
        io_uring_sqe *sqe = uring_get_sqe(ring);
        if (sqe == NULL) {
            printf("PASS\\n"); passed++;
        } else {
            printf("FAIL\\n");
        }
    }

    printf("Test 3: Prep read sets correct fields... ");
    {
        io_uring_t *ring = uring_create(8);
        io_uring_sqe *sqe = uring_get_sqe(ring);
        uring_prep_read(sqe, 5, buf, 1024, 4096);
        if (sqe->opcode == IORING_OP_READ && sqe->fd == 5 &&
            sqe->buf == buf && sqe->len == 1024 && sqe->off == 4096) {
            printf("PASS\\n"); passed++;
        } else {
            printf("FAIL (opcode=%d, fd=%d, len=%d)\\n", sqe->opcode, sqe->fd, sqe->len);
        }
    }

    printf("Test 4: Prep write sets correct opcode... ");
    {
        io_uring_t *ring = uring_create(8);
        io_uring_sqe *sqe = uring_get_sqe(ring);
        uring_prep_write(sqe, 3, buf, 512, 0);
        if (sqe->opcode == IORING_OP_WRITE && sqe->fd == 3 && sqe->len == 512) {
            printf("PASS\\n"); passed++;
        } else {
            printf("FAIL\\n");
        }
    }

    printf("Test 5: Submit batches multiple SQEs... ");
    {
        io_uring_t *ring = uring_create(8);
        uring_get_sqe(ring);
        uring_get_sqe(ring);
        uring_get_sqe(ring);
        kernel_submissions = 0;
        last_submit_count = 0;
        int ret = uring_submit(ring);
        if (ret == 3 && kernel_submissions == 1 && last_submit_count == 3) {
            printf("PASS\\n"); passed++;
        } else {
            printf("FAIL (ret=%d, submissions=%d, count=%d)\\n", ret, kernel_submissions, last_submit_count);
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
