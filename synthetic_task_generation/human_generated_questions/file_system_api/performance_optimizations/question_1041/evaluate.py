#!/usr/bin/env python3
"""Evaluation script for: Optimized File Copy"""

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
#include <unistd.h>
#include <fcntl.h>
#include <sys/types.h>

/* Simulated read that may return partial data */
int mock_read_count = 0;
ssize_t mock_read(int fd, void *buf, size_t count) {
    (void)fd;
    mock_read_count++;
    /* Simulate reading pattern bytes */
    size_t to_read = count > 1024 ? 1024 : count;
    memset(buf, 'A', to_read);
    return to_read;
}

int mock_write_count = 0;
ssize_t mock_write(int fd, const void *buf, size_t count) {
    (void)fd;
    (void)buf;
    mock_write_count++;
    return count;
}

#define read mock_read
#define write mock_write
'''

TEST_HARNESS = '''
int main() {
    int passed = 0, total = 4;

    printf("Test 1: Copies correct total... ");
    {
        mock_read_count = 0;
        mock_write_count = 0;
        ssize_t result = copy_optimized(0, 1, 4096, 1024);
        if (result == 4096) {
            printf("PASS\\n"); passed++;
        } else {
            printf("FAIL (got %ld)\\n", (long)result);
        }
    }

    printf("Test 2: Uses buffer correctly... ");
    {
        mock_read_count = 0;
        mock_write_count = 0;
        ssize_t result = copy_optimized(0, 1, 8192, 2048);
        /* With 2048 buffer and 1024 read chunks, needs 8 reads */
        if (result == 8192 && mock_read_count >= 4) {
            printf("PASS\\n"); passed++;
        } else {
            printf("FAIL (result=%ld, reads=%d)\\n", (long)result, mock_read_count);
        }
    }

    printf("Test 3: Handles zero size... ");
    {
        mock_read_count = 0;
        ssize_t result = copy_optimized(0, 1, 0, 1024);
        if (result == 0) {
            printf("PASS\\n"); passed++;
        } else {
            printf("FAIL\\n");
        }
    }

    printf("Test 4: Larger buffer reduces syscalls... ");
    {
        mock_read_count = 0;
        copy_optimized(0, 1, 10240, 512);
        int small_buf_reads = mock_read_count;

        mock_read_count = 0;
        copy_optimized(0, 1, 10240, 4096);
        int large_buf_reads = mock_read_count;

        if (large_buf_reads <= small_buf_reads) {
            printf("PASS\\n"); passed++;
        } else {
            printf("FAIL\\n");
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
