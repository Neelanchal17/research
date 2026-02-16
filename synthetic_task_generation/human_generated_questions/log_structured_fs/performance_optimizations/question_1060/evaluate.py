#!/usr/bin/env python3
"""
Evaluation script for: LFS Hot/Cold Data Separation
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

#define HOT 1
#define COLD 0
#define UPDATE_THRESHOLD 3

typedef struct segment {
    int id;
    int temperature;
    struct segment *next;
} segment_t;

typedef struct {
    int update_counts[1024];
    segment_t *hot_segments;
    segment_t *cold_segments;
} lfs_t;

segment_t hot_seg1 = {.id = 1, .temperature = HOT, .next = NULL};
segment_t hot_seg2 = {.id = 2, .temperature = HOT, .next = &hot_seg1};
segment_t cold_seg1 = {.id = 3, .temperature = COLD, .next = NULL};
segment_t cold_seg2 = {.id = 4, .temperature = COLD, .next = &cold_seg1};

void init_lfs(lfs_t *lfs) {
    memset(lfs->update_counts, 0, sizeof(lfs->update_counts));
    lfs->hot_segments = &hot_seg2;
    lfs->cold_segments = &cold_seg2;
}
'''

TEST_HARNESS = '''
int main() {
    int passed = 0, total = 4;
    lfs_t lfs;

    printf("Test 1: Cold block classification... ");
    {
        init_lfs(&lfs);
        lfs.update_counts[10] = 1;
        int temp = classify_block(&lfs, 10);
        if (temp == COLD) { printf("PASS\\n"); passed++; }
        else printf("FAIL (expected COLD for count=1)\\n");
    }

    printf("Test 2: Hot block classification... ");
    {
        init_lfs(&lfs);
        lfs.update_counts[20] = 5;
        int temp = classify_block(&lfs, 20);
        if (temp == HOT) { printf("PASS\\n"); passed++; }
        else printf("FAIL (expected HOT for count=5)\\n");
    }

    printf("Test 3: Select hot segment... ");
    {
        init_lfs(&lfs);
        segment_t *seg = select_segment(&lfs, HOT);
        if (seg != NULL && seg->temperature == HOT) { printf("PASS\\n"); passed++; }
        else printf("FAIL (should return hot segment)\\n");
    }

    printf("Test 4: Select cold segment... ");
    {
        init_lfs(&lfs);
        segment_t *seg = select_segment(&lfs, COLD);
        if (seg != NULL && seg->temperature == COLD) { printf("PASS\\n"); passed++; }
        else printf("FAIL (should return cold segment)\\n");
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
    response_str = response.code
    student_code = extract_c_code(response_str)
    if not student_code.strip():
        return (False, {"compiled": False, "error": "No code found", "score": 0.0}, 0.0, None)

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
                passed_tests = int(score_match.group(1))
                total_tests = int(score_match.group(2))
                score = passed_tests / total_tests
                return (score >= 0.5, {"compiled": True, "passed": passed_tests, "total": total_tests, "output": output, "score": score}, score, None)
            return (False, {"compiled": True, "error": "Could not parse score", "output": output, "score": 0.0}, 0.0, None)
        except subprocess.TimeoutExpired:
            return (False, {"compiled": True, "error": "Execution timed out", "score": 0.0}, 0.0, None)