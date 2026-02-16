#!/usr/bin/env python3
"""Evaluation for io_uring-style ring buffer."""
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

#define RING_SIZE 16
#define OP_READ  0
#define OP_WRITE 1

typedef struct {
    uint8_t  opcode;
    uint8_t  flags;
    int      fd;
    uint64_t offset;
    void    *buf;
    size_t   len;
    uint64_t user_data;
} sqe_t;

typedef struct {
    uint64_t user_data;
    int32_t  res;
    uint32_t flags;
} cqe_t;

typedef struct {
    sqe_t   *sq;
    cqe_t   *cq;
    uint32_t sq_head;    /* Consumer (kernel) */
    uint32_t sq_tail;    /* Producer (user) */
    uint32_t cq_head;    /* Consumer (user) */
    uint32_t cq_tail;    /* Producer (kernel) */
    uint32_t size;
    int      pending;    /* SQEs pending submission */
} io_ring_t;

/* Simulates kernel processing SQEs */
static void simulate_kernel(io_ring_t *ring) {
    while (ring->sq_head != ring->sq_tail) {
        sqe_t *sqe = &ring->sq[ring->sq_head % ring->size];
        cqe_t *cqe = &ring->cq[ring->cq_tail % ring->size];
        cqe->user_data = sqe->user_data;
        cqe->res = sqe->len;  /* Simulate success */
        cqe->flags = 0;
        ring->sq_head++;
        ring->cq_tail++;
    }
}

io_ring_t *ring_init(void) {
    io_ring_t *ring = calloc(1, sizeof(*ring));
    ring->sq = calloc(RING_SIZE, sizeof(sqe_t));
    ring->cq = calloc(RING_SIZE, sizeof(cqe_t));
    ring->size = RING_SIZE;
    return ring;
}
'''

TEST_HARNESS = '''
int main(void) {
    int passed = 0, total = 4;

    printf("Test 1: Get SQE... ");
    {
        io_ring_t *ring = ring_init();
        sqe_t *sqe = ring_get_sqe(ring);
        if (sqe != NULL && ring->pending == 1) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 2: Submit and process... ");
    {
        io_ring_t *ring = ring_init();
        sqe_t *sqe = ring_get_sqe(ring);
        sqe->opcode = OP_READ;
        sqe->user_data = 42;
        sqe->len = 100;
        int submitted = ring_submit(ring);
        simulate_kernel(ring);
        cqe_t *cqe = ring_peek_cqe(ring);
        if (submitted == 1 && cqe && cqe->user_data == 42) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 3: CQE seen advances head... ");
    {
        io_ring_t *ring = ring_init();
        sqe_t *sqe = ring_get_sqe(ring);
        sqe->user_data = 1;
        ring_submit(ring);
        simulate_kernel(ring);
        uint32_t old_head = ring->cq_head;
        ring_peek_cqe(ring);
        ring_cqe_seen(ring);
        if (ring->cq_head == old_head + 1) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 4: Full queue returns NULL... ");
    {
        io_ring_t *ring = ring_init();
        for (int i = 0; i < RING_SIZE; i++) ring_get_sqe(ring);
        sqe_t *sqe = ring_get_sqe(ring);
        if (sqe == NULL) { printf("PASS\\n"); passed++; }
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
