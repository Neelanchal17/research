#!/usr/bin/env python3
"""Evaluation for extent-based allocation."""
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

#define MAX_EXTENTS 8

typedef struct {
    uint64_t e_blk;    /* First logical block */
    uint64_t e_start;  /* First physical block */
    uint32_t e_len;    /* Number of blocks */
} extent_t;

typedef struct {
    uint32_t eh_entries;   /* Number of valid extents */
    uint32_t eh_max;       /* Maximum entries */
    extent_t eh_extent[MAX_EXTENTS];
} extent_header_t;

void extent_init(extent_header_t *eh) {
    memset(eh, 0, sizeof(*eh));
    eh->eh_max = MAX_EXTENTS;
}
'''

TEST_HARNESS = '''
int main(void) {
    int passed = 0, total = 4;

    printf("Test 1: Add single extent... ");
    {
        extent_header_t eh;
        extent_init(&eh);
        int ret = extent_add(&eh, 0, 100, 10);
        if (ret == 0 && eh.eh_entries == 1 && eh.eh_extent[0].e_start == 100) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 2: Lookup within extent... ");
    {
        extent_header_t eh;
        extent_init(&eh);
        extent_add(&eh, 0, 100, 10);
        uint64_t phys = extent_lookup(&eh, 5);
        if (phys == 105) { printf("PASS\\n"); passed++; }
        else printf("FAIL (expected 105, got %lu)\\n", phys);
    }

    printf("Test 3: Lookup unmapped returns -1... ");
    {
        extent_header_t eh;
        extent_init(&eh);
        extent_add(&eh, 0, 100, 10);
        uint64_t phys = extent_lookup(&eh, 20);
        if (phys == (uint64_t)-1) { printf("PASS\\n"); passed++; }
        else printf("FAIL\\n");
    }

    printf("Test 4: Merge adjacent extents... ");
    {
        extent_header_t eh;
        extent_init(&eh);
        extent_add(&eh, 0, 100, 5);   /* blocks 0-4 -> 100-104 */
        extent_add(&eh, 5, 105, 5);   /* blocks 5-9 -> 105-109, should merge */
        extent_merge(&eh);
        if (eh.eh_entries == 1 && eh.eh_extent[0].e_len == 10) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL (entries=%d, len=%d)\\n", eh.eh_entries, eh.eh_extent[0].e_len);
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
