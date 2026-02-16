#!/usr/bin/env python3
"""Evaluation script for: Disk Scheduler Starvation Bug"""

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

#define INT_MAX 2147483647

typedef struct {
    int sector;
    int completed;
} request_t;

typedef struct {
    int sector;
    int direction;
    request_t *queue;
    int queue_len;
} disk_scheduler_t;

disk_scheduler_t *sched_create(int start_sector, int direction) {
    disk_scheduler_t *s = calloc(1, sizeof(disk_scheduler_t));
    s->sector = start_sector;
    s->direction = direction;
    s->queue = calloc(100, sizeof(request_t));
    s->queue_len = 0;
    return s;
}

void sched_add_request(disk_scheduler_t *s, int sector) {
    s->queue[s->queue_len].sector = sector;
    s->queue[s->queue_len].completed = 0;
    s->queue_len++;
}
'''

TEST_HARNESS = '''
int main() {
    int passed = 0, total = 4;

    printf("Test 1: Returns NULL on empty queue... ");
    {
        disk_scheduler_t *s = sched_create(50, 1);
        request_t *r = scan_select_next(s);
        if (r == NULL) {
            printf("PASS\\n"); passed++;
        } else {
            printf("FAIL (expected NULL)\\n");
        }
    }

    printf("Test 2: Finds request in current direction... ");
    {
        disk_scheduler_t *s = sched_create(50, 1);
        sched_add_request(s, 60);
        sched_add_request(s, 70);
        sched_add_request(s, 40);
        request_t *r = scan_select_next(s);
        if (r != NULL && r->sector == 60) {
            printf("PASS\\n"); passed++;
        } else {
            printf("FAIL (got sector %d, expected 60)\\n", r ? r->sector : -1);
        }
    }

    printf("Test 3: Reverses and finds request after direction change... ");
    {
        disk_scheduler_t *s = sched_create(50, 1);
        sched_add_request(s, 30);  /* Only requests behind */
        sched_add_request(s, 20);
        request_t *r = scan_select_next(s);
        /* Should reverse direction and return sector 30 */
        if (r != NULL && r->sector == 30) {
            printf("PASS\\n"); passed++;
        } else {
            printf("FAIL (got %d, expected 30)\\n", r ? r->sector : -1);
        }
    }

    printf("Test 4: Handles request at current sector... ");
    {
        disk_scheduler_t *s = sched_create(50, 1);
        sched_add_request(s, 50);  /* At current position */
        request_t *r = scan_select_next(s);
        if (r != NULL && r->sector == 50) {
            printf("PASS\\n"); passed++;
        } else {
            printf("FAIL (got %d, expected 50)\\n", r ? r->sector : -1);
        }
    }

    printf("\\nScore: %d/%d\\n", passed, total);
    return 0;
}
'''

MCQ_ANSWER = "C"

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

def check_mcq_answer(response: str) -> bool:
    response_upper = response.upper()
    if re.search(r'\b' + MCQ_ANSWER + r'\b', response_upper):
        return True
    return False

def evaluate_llm_response(response: Response_structure):
    response_str = f"{response.answer}\n{response.code}"
    results = {"mcq_correct": False, "code_score": 0.0}

    results["mcq_correct"] = check_mcq_answer(response_str)

    student_code = extract_c_code(response_str)
    if not student_code.strip():
        _score = 0.5 if results["mcq_correct"] else 0.0
        _passed = _score >= 0.5
        return (_passed, {"score": _score, "mcq_correct": results["mcq_correct"], "compiled": False, "error": "No code found"}, _score, None)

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
            _score = 0.5 if results["mcq_correct"] else 0.0
            _passed = _score >= 0.5
            return (_passed, {"score": _score, "mcq_correct": results["mcq_correct"], "compiled": False, "error": compile_result.stderr}, _score, None)

        try:
            run_result = subprocess.run([exe_file], capture_output=True, text=True, timeout=30)
            output = run_result.stdout
            score_match = re.search(r'Score:\s*(\d+)/(\d+)', output)
            if score_match:
                code_passed = int(score_match.group(1))
                code_total = int(score_match.group(2))
                code_score = code_passed / code_total
                final_score = (0.5 if results["mcq_correct"] else 0.0) + (0.5 * code_score)
                _passed = final_score >= 0.5
                return (_passed, {"score": final_score, "mcq_correct": results["mcq_correct"], "code_passed": code_passed, "code_total": code_total, "compiled": True, "output": output}, final_score, None)
            _score = 0.5 if results["mcq_correct"] else 0.0
            _passed = _score >= 0.5
            return (_passed, {"score": _score, "mcq_correct": results["mcq_correct"], "compiled": True, "error": "Could not parse score", "output": output}, _score, None)
        except subprocess.TimeoutExpired:
            _score = 0.5 if results["mcq_correct"] else 0.0
            _passed = _score >= 0.5
            return (_passed, {"score": _score, "mcq_correct": results["mcq_correct"], "compiled": True, "error": "Execution timed out"}, _score, None)
        except Exception as e:
            _score = 0.5 if results["mcq_correct"] else 0.0
            _passed = _score >= 0.5
            return (_passed, {"score": _score, "mcq_correct": results["mcq_correct"], "compiled": True, "error": str(e)}, _score, None)
