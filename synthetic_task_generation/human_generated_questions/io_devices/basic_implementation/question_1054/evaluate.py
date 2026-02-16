#!/usr/bin/env python3
"""Evaluation for hybrid polling/interrupt mode."""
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

#define MODE_INTERRUPT 0
#define MODE_POLLING   1
#define HIGH_THRESHOLD 32
#define LOW_THRESHOLD  8

typedef struct {
    int mode;                /* Current mode */
    int outstanding_ios;     /* Number of in-flight I/Os */
    int completions_ready;   /* Completions waiting */
    int poll_count;          /* Stats */
    int irq_count;           /* Stats */
} hybrid_queue_t;

void process_one_completion(hybrid_queue_t *q) {
    if (q->completions_ready > 0) {
        q->completions_ready--;
        q->outstanding_ios--;
    }
}

hybrid_queue_t *queue_create(void) {
    return calloc(1, sizeof(hybrid_queue_t));
}
'''

TEST_HARNESS = '''
int main(void) {
    int passed = 0, total = 4;

    printf("Test 1: Polling processes all completions... ");
    {
        hybrid_queue_t *q = queue_create();
        q->mode = MODE_POLLING;
        q->completions_ready = 5;
        q->outstanding_ios = 10;
        int processed = hybrid_poll(q);
        if (processed == 5 && q->completions_ready == 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 2: Switches to polling at high load... ");
    {
        hybrid_queue_t *q = queue_create();
        q->mode = MODE_INTERRUPT;
        q->outstanding_ios = HIGH_THRESHOLD + 10;
        hybrid_check_mode(q);
        if (q->mode == MODE_POLLING) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 3: Switches to interrupt at low load... ");
    {
        hybrid_queue_t *q = queue_create();
        q->mode = MODE_POLLING;
        q->outstanding_ios = LOW_THRESHOLD - 2;
        hybrid_check_mode(q);
        if (q->mode == MODE_INTERRUPT) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 4: hybrid_process uses current mode... ");
    {
        hybrid_queue_t *q = queue_create();
        q->mode = MODE_POLLING;
        q->completions_ready = 3;
        q->outstanding_ios = 5;
        int processed = hybrid_process(q);
        if (processed == 3) { printf("PASS\\n"); passed++; }
        else printf("FAIL (processed %d, expected 3)\\n", processed);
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