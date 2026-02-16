#!/usr/bin/env python3
"""Evaluation script for: Group Commit Optimization"""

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

#define MAX_BATCH 64

typedef struct {
    int t_id;
    int t_data;
} transaction_t;

typedef struct {
    transaction_t batch[MAX_BATCH];
    int batch_count;
    int total_commits;
    int total_batched_ops;
} journal_t;

int fsync_count = 0;
void do_fsync(journal_t *jnl) {
    fsync_count++;
    jnl->total_commits++;
}

journal_t *jnl_init(void) {
    journal_t *jnl = calloc(1, sizeof(journal_t));
    return jnl;
}
'''

TEST_HARNESS = '''
int main() {
    int passed = 0, total = 4;

    printf("Test 1: Batching reduces fsync calls... ");
    {
        fsync_count = 0;
        journal_t *jnl = jnl_init();
        for (int i = 0; i < 100; i++) {
            transaction_t txn = {i, i * 10};
            batch_commit(jnl, &txn, 0, 10);
        }
        batch_commit(jnl, NULL, 1, 10);  /* Final sync */
        if (fsync_count <= 15) {  /* Should batch ~10 per commit */
            printf("PASS\\n"); passed++;
        } else {
            printf("FAIL (fsyncs=%d, expected <=15)\\n", fsync_count);
        }
    }

    printf("Test 2: Sync forces immediate commit... ");
    {
        fsync_count = 0;
        journal_t *jnl = jnl_init();
        transaction_t txn1 = {1, 10};
        batch_commit(jnl, &txn1, 1, 10);  /* Sync requested */
        if (fsync_count == 1 && jnl->batch_count == 0) {
            printf("PASS\\n"); passed++;
        } else {
            printf("FAIL\\n");
        }
    }

    printf("Test 3: Batch commits when full... ");
    {
        fsync_count = 0;
        journal_t *jnl = jnl_init();
        for (int i = 0; i < 10; i++) {
            transaction_t txn = {i, i};
            batch_commit(jnl, &txn, 0, 10);
        }
        if (fsync_count == 1) {
            printf("PASS\\n"); passed++;
        } else {
            printf("FAIL (fsyncs=%d)\\n", fsync_count);
        }
    }

    printf("Test 4: Returns correct batch size... ");
    {
        journal_t *jnl = jnl_init();
        for (int i = 0; i < 5; i++) {
            transaction_t txn = {i, i};
            batch_commit(jnl, &txn, 0, 10);
        }
        transaction_t txn = {99, 99};
        int result = batch_commit(jnl, &txn, 1, 10);  /* Force commit of 6 */
        if (result == 6) {
            printf("PASS\\n"); passed++;
        } else {
            printf("FAIL (returned %d)\\n", result);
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