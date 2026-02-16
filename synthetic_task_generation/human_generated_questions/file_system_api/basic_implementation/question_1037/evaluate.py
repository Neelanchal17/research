#!/usr/bin/env python3
"""
Evaluation script for: File Descriptor Table Implementation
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

#define MAX_FD 256
#define EBADF 9

typedef struct file {
    int f_refcount;
    int f_flags;
} file_t;

typedef struct fd_table {
    file_t *fdt_files[MAX_FD];
} fd_table_t;

int fd_alloc(fd_table_t *fdt, file_t *file) {
    for (int i = 0; i < MAX_FD; i++) {
        if (fdt->fdt_files[i] == NULL) {
            fdt->fdt_files[i] = file;
            file->f_refcount++;
            return i;
        }
    }
    return -1;
}

int fd_close(fd_table_t *fdt, int fd) {
    if (fd < 0 || fd >= MAX_FD || fdt->fdt_files[fd] == NULL)
        return -EBADF;
    file_t *f = fdt->fdt_files[fd];
    f->f_refcount--;
    if (f->f_refcount == 0) {
        free(f);
    }
    fdt->fdt_files[fd] = NULL;
    return 0;
}

file_t *file_create(int flags) {
    file_t *f = calloc(1, sizeof(file_t));
    f->f_flags = flags;
    return f;
}
'''

TEST_HARNESS = '''
int main() {
    int passed = 0, total = 4;

    printf("Test 1: fd_dup returns lowest available fd... ");
    {
        fd_table_t fdt = {0};
        file_t *f = file_create(0);
        int fd0 = fd_alloc(&fdt, f);
        int fd1 = fd_dup(&fdt, fd0);
        if (fd1 == 1 && fdt.fdt_files[1] == f && f->f_refcount == 2) {
            printf("PASS\\n"); passed++;
        } else {
            printf("FAIL (fd1=%d, refcount=%d)\\n", fd1, f->f_refcount);
        }
    }

    printf("Test 2: fd_dup returns EBADF for invalid fd... ");
    {
        fd_table_t fdt = {0};
        int result = fd_dup(&fdt, 999);
        if (result == -EBADF) {
            printf("PASS\\n"); passed++;
        } else {
            printf("FAIL (result=%d)\\n", result);
        }
    }

    printf("Test 3: fd_dup2 duplicates to exact fd... ");
    {
        fd_table_t fdt = {0};
        file_t *f = file_create(0);
        int fd0 = fd_alloc(&fdt, f);
        int result = fd_dup2(&fdt, fd0, 5);
        if (result == 5 && fdt.fdt_files[5] == f && f->f_refcount == 2) {
            printf("PASS\\n"); passed++;
        } else {
            printf("FAIL (result=%d, refcount=%d)\\n", result, f->f_refcount);
        }
    }

    printf("Test 4: fd_dup2 closes existing fd at newfd... ");
    {
        fd_table_t fdt = {0};
        file_t *f1 = file_create(1);
        file_t *f2 = file_create(2);
        int fd0 = fd_alloc(&fdt, f1);
        int fd1 = fd_alloc(&fdt, f2);
        int result = fd_dup2(&fdt, fd0, fd1);
        if (result == fd1 && fdt.fdt_files[fd1] == f1 && f1->f_refcount == 2) {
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