#!/usr/bin/env python3
"""Evaluation script for: Directory Indexing Optimization"""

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

#define INDEX_THRESHOLD 16

typedef struct {
    int d_indexed;
    int d_entry_count;
    void *d_entries;
} directory_t;

/* Track which function was used */
int used_linear_lookup = 0;
int used_hash_lookup = 0;
int used_linear_add = 0;
int used_hash_add = 0;
int converted = 0;

int64_t linear_lookup(directory_t *dir, const char *name) {
    (void)name;
    used_linear_lookup++;
    return dir->d_entry_count > 0 ? 100 : -1;
}

int64_t hash_lookup(directory_t *dir, const char *name) {
    (void)name;
    used_hash_lookup++;
    return dir->d_entry_count > 0 ? 100 : -1;
}

int linear_add(directory_t *dir, const char *name, uint64_t ino) {
    (void)name; (void)ino;
    used_linear_add++;
    dir->d_entry_count++;
    return 0;
}

int hash_add(directory_t *dir, const char *name, uint64_t ino) {
    (void)name; (void)ino;
    used_hash_add++;
    dir->d_entry_count++;
    return 0;
}

void convert_to_indexed(directory_t *dir) {
    dir->d_indexed = 1;
    converted++;
}

directory_t *dir_create(void) {
    directory_t *dir = calloc(1, sizeof(directory_t));
    return dir;
}
'''

TEST_HARNESS = '''
int main() {
    int passed = 0, total = 4;

    printf("Test 1: Uses linear lookup when not indexed... ");
    {
        used_linear_lookup = used_hash_lookup = 0;
        directory_t *dir = dir_create();
        dir->d_entry_count = 5;
        dir_lookup(dir, "test");
        if (used_linear_lookup > 0 && used_hash_lookup == 0) {
            printf("PASS\\n"); passed++;
        } else {
            printf("FAIL\\n");
        }
    }

    printf("Test 2: Uses hash lookup when indexed... ");
    {
        used_linear_lookup = used_hash_lookup = 0;
        directory_t *dir = dir_create();
        dir->d_indexed = 1;
        dir->d_entry_count = 20;
        dir_lookup(dir, "test");
        if (used_hash_lookup > 0 && used_linear_lookup == 0) {
            printf("PASS\\n"); passed++;
        } else {
            printf("FAIL\\n");
        }
    }

    printf("Test 3: Converts when threshold exceeded... ");
    {
        converted = 0;
        directory_t *dir = dir_create();
        for (int i = 0; i < 20; i++) {
            dir_add(dir, "file", i);
        }
        if (converted > 0 && dir->d_indexed) {
            printf("PASS\\n"); passed++;
        } else {
            printf("FAIL (converted=%d, indexed=%d)\\n", converted, dir->d_indexed);
        }
    }

    printf("Test 4: Uses hash_add after conversion... ");
    {
        used_hash_add = used_linear_add = 0;
        directory_t *dir = dir_create();
        dir->d_indexed = 1;
        dir_add(dir, "newfile", 999);
        if (used_hash_add > 0) {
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