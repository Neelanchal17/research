#!/usr/bin/env python3
"""Evaluation script for: Anticipatory I/O Scheduling"""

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

#define ANTICIPATION_MS 6
#define MAX_PROCESSES 64
#define SEQUENTIAL_THRESHOLD 8

typedef struct {
    int sector;
    int is_read;
    int pid;
    int completed;
} as_request_t;

typedef struct {
    int pid;
    int last_sector;
    int sequential_count;
    int total_count;
    uint64_t last_completion_time;
} process_stats_t;

typedef struct {
    as_request_t *queue;
    int queue_len;
    process_stats_t stats[MAX_PROCESSES];
    int current_sector;
    int last_pid;
    int last_was_read;
    uint64_t current_time_ms;
} as_scheduler_t;

process_stats_t *find_process_stats(as_scheduler_t *sched, int pid) {
    for (int i = 0; i < MAX_PROCESSES; i++) {
        if (sched->stats[i].pid == pid) return &sched->stats[i];
        if (sched->stats[i].pid == 0) {
            sched->stats[i].pid = pid;
            return &sched->stats[i];
        }
    }
    return NULL;
}

as_scheduler_t *as_create(void) {
    as_scheduler_t *s = calloc(1, sizeof(as_scheduler_t));
    s->queue = calloc(100, sizeof(as_request_t));
    s->current_time_ms = 100;
    return s;
}

void as_add_request(as_scheduler_t *s, int sector, int is_read, int pid) {
    s->queue[s->queue_len].sector = sector;
    s->queue[s->queue_len].is_read = is_read;
    s->queue[s->queue_len].pid = pid;
    s->queue[s->queue_len].completed = 0;
    s->queue_len++;
}
'''

TEST_HARNESS = '''
int main() {
    int passed = 0, total = 5;

    printf("Test 1: Should anticipate after sequential reads... ");
    {
        as_scheduler_t *s = as_create();
        process_stats_t *ps = find_process_stats(s, 100);
        ps->sequential_count = 8;
        ps->total_count = 10;  /* 80% sequential */
        ps->last_completion_time = s->current_time_ms;
        s->last_pid = 100;
        s->last_was_read = 1;
        int result = as_should_anticipate(s, 100);
        if (result == 1) {
            printf("PASS\\n"); passed++;
        } else {
            printf("FAIL (got %d)\\n", result);
        }
    }

    printf("Test 2: Should not anticipate after write... ");
    {
        as_scheduler_t *s = as_create();
        s->last_pid = 100;
        s->last_was_read = 0;  /* Last was write */
        int result = as_should_anticipate(s, 100);
        if (result == 0) {
            printf("PASS\\n"); passed++;
        } else {
            printf("FAIL\\n");
        }
    }

    printf("Test 3: Should not anticipate if timeout expired... ");
    {
        as_scheduler_t *s = as_create();
        process_stats_t *ps = find_process_stats(s, 100);
        ps->sequential_count = 8;
        ps->total_count = 10;
        ps->last_completion_time = s->current_time_ms - ANTICIPATION_MS - 1;
        s->last_pid = 100;
        s->last_was_read = 1;
        int result = as_should_anticipate(s, 100);
        if (result == 0) {
            printf("PASS\\n"); passed++;
        } else {
            printf("FAIL\\n");
        }
    }

    printf("Test 4: Update stats tracks sequential access... ");
    {
        as_scheduler_t *s = as_create();
        s->current_sector = 100;
        as_request_t req = {.sector = 104, .is_read = 1, .pid = 50};
        process_stats_t *ps = find_process_stats(s, 50);
        ps->last_sector = 100;
        as_update_stats(s, &req);
        if (ps->sequential_count > 0 && ps->total_count > 0) {
            printf("PASS\\n"); passed++;
        } else {
            printf("FAIL (seq=%d, total=%d)\\n", ps->sequential_count, ps->total_count);
        }
    }

    printf("Test 5: Select next returns closest request... ");
    {
        as_scheduler_t *s = as_create();
        s->current_sector = 50;
        as_add_request(s, 100, 1, 1);
        as_add_request(s, 55, 1, 2);
        as_add_request(s, 200, 1, 3);
        as_request_t *next = as_select_next(s);
        if (next != NULL && next->sector == 55) {
            printf("PASS\\n"); passed++;
        } else {
            printf("FAIL (got sector %d)\\n", next ? next->sector : -1);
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
