#!/usr/bin/env python3
"""
Evaluation script for: SCAN Disk Scheduler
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

typedef struct request {
    uint64_t r_sector;
    struct request *r_next;
} request_t;

typedef struct {
    request_t *queue;
    uint64_t head_pos;
    int direction;
} scheduler_t;

void sched_add(scheduler_t *s, uint64_t sector) {
    request_t *r = malloc(sizeof(request_t));
    r->r_sector = sector;
    r->r_next = s->queue;
    s->queue = r;
}
'''

TEST_HARNESS = '''
int main() {
    int passed = 0, total = 4;

    printf("Test 1: Returns NULL on empty queue... ");
    {
        scheduler_t s = {.queue = NULL, .head_pos = 50, .direction = 1};
        request_t *r = sched_get_next_scan(&s);
        if (r == NULL) {
            printf("PASS\\n"); passed++;
        } else {
            printf("FAIL\\n");
        }
    }

    printf("Test 2: Selects request in current direction... ");
    {
        scheduler_t s = {.queue = NULL, .head_pos = 50, .direction = 1};
        sched_add(&s, 30);  /* Behind */
        sched_add(&s, 70);  /* Ahead */
        sched_add(&s, 90);  /* Ahead */
        request_t *r = sched_get_next_scan(&s);
        if (r && r->r_sector == 70) {
            printf("PASS\\n"); passed++;
        } else {
            printf("FAIL (got %lu)\\n", r ? r->r_sector : 0);
        }
    }

    printf("Test 3: Reverses when no requests ahead... ");
    {
        scheduler_t s = {.queue = NULL, .head_pos = 50, .direction = 1};
        sched_add(&s, 30);
        sched_add(&s, 20);
        request_t *r = sched_get_next_scan(&s);
        if (r && (r->r_sector == 30 || r->r_sector == 20) && s.direction == -1) {
            printf("PASS\\n"); passed++;
        } else {
            printf("FAIL\\n");
        }
    }

    printf("Test 4: Updates head position... ");
    {
        scheduler_t s = {.queue = NULL, .head_pos = 50, .direction = 1};
        sched_add(&s, 80);
        request_t *r = sched_get_next_scan(&s);
        if (r && s.head_pos == 80) {
            printf("PASS\\n"); passed++;
        } else {
            printf("FAIL (head=%lu)\\n", s.head_pos);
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