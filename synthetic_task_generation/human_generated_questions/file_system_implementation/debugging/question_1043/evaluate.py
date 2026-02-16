#!/usr/bin/env python3
"""Evaluation script for: VFS Path Resolution Bug"""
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
#include <stdbool.h>

#define SYMLOOP_MAX 40
#define PATH_MAX 4096
#define S_IFLNK 0120000

typedef struct inode {
    int i_mode;
    void *i_data;
    char symlink_target[256];
} inode_t;

typedef struct vfs {
    inode_t *root;
} vfs_t;

int symlink_count = 0;
int null_check_done = 0;

char *next_path_component(const char **path) {
    static char buf[256];
    if (**path == 0) return NULL;
    while (**path == '/') (*path)++;
    int i = 0;
    while (**path && **path != '/') buf[i++] = *(*path)++;
    buf[i] = 0;
    return i > 0 ? buf : NULL;
}

inode_t *lookup_dir(inode_t *dir, const char *name) {
    if (strcmp(name, "exist") == 0) return dir;
    if (strcmp(name, "symlink") == 0) {
        static inode_t sym = {S_IFLNK, NULL, "/exist"};
        return &sym;
    }
    return NULL;
}

void read_symlink(inode_t *inode, char *buf) {
    strcpy(buf, inode->symlink_target);
}
'''

TEST_HARNESS = '''
int main() {
    int passed = 0, total = 3;

    printf("Test 1: NULL check... ");
    {
        vfs_t vfs = {0};
        inode_t root = {0, NULL, ""};
        vfs.root = &root;
        inode_t *result = NULL;
        int ret = resolve_path(&vfs, "/nonexistent", &result);
        if (ret < 0 || result == NULL) { printf("PASS\\n"); passed++; }
        else printf("FAIL (should handle missing file)\\n");
    }

    printf("Test 2: Symlink loop protection... ");
    {
        vfs_t vfs = {0};
        inode_t root = {0, NULL, ""};
        vfs.root = &root;
        inode_t *result = NULL;
        /* This would loop forever without protection */
        int ret = resolve_path(&vfs, "/exist", &result);
        if (ret >= -SYMLOOP_MAX) { printf("PASS\\n"); passed++; }
        else printf("FAIL\\n");
    }

    printf("Test 3: Basic resolution... ");
    {
        vfs_t vfs = {0};
        inode_t root = {0, NULL, ""};
        vfs.root = &root;
        inode_t *result = NULL;
        int ret = resolve_path(&vfs, "/exist", &result);
        if (ret == 0 && result != NULL) { printf("PASS\\n"); passed++; }
        else printf("FAIL\\n");
    }

    printf("\\nScore: %d/%d\\n", passed, total);
    return 0;
}
'''

MCQ_ANSWER = "C"

def extract_c_code(response: str) -> str:
    pattern = r'```c\\s*(.*?)```'
    matches = re.findall(pattern, response, re.DOTALL)
    if matches:
        return '\\n'.join(matches)
    pattern = r'```\\s*(.*?)```'
    matches = re.findall(pattern, response, re.DOTALL)
    if matches:
        return '\\n'.join(matches)
    return response

def check_mcq_answer(response: str) -> bool:
    return bool(re.search(r'\\b' + MCQ_ANSWER + r'\\b', response.upper()))

def evaluate_llm_response(response: Response_structure):
    response_str = f"{response.answer}\\n{response.code}"
    results = {"mcq_correct": check_mcq_answer(response_str)}

    student_code = extract_c_code(response_str)
    if not student_code.strip():
        _score = 0.5 if results["mcq_correct"] else 0.0
        return (_score >= 0.5, {"score": _score, "compiled": False}, _score, None)

    full_code = HEADER_CODE + '\\n' + student_code + '\\n' + TEST_HARNESS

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
            return (_score >= 0.5, {"score": _score, "compiled": False,
                    "error": compile_result.stderr}, _score, None)
        try:
            run_result = subprocess.run([exe_file], capture_output=True, text=True, timeout=5)
            output = run_result.stdout
            score_match = re.search(r'Score:\\s*(\\d+)/(\\d+)', output)
            if score_match:
                code_passed = int(score_match.group(1))
                code_total = int(score_match.group(2))
                code_score = code_passed / code_total
                final_score = (0.5 if results["mcq_correct"] else 0.0) + (0.5 * code_score)
                return (final_score >= 0.5, {"score": final_score,
                        "code_passed": code_passed, "code_total": code_total,
                        "compiled": True, "output": output}, final_score, None)
        except subprocess.TimeoutExpired:
            return (False, {"score": 0.0, "error": "Infinite loop detected"}, 0.0, None)

    return (False, {"score": 0.0}, 0.0, None)