#!/usr/bin/env python3
"""Evaluation script for debugging question."""

import sys
import os
import subprocess
import tempfile
import re

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from output_structure import Response_structure

MCQ_ANSWER = "B"

TEST_HARNESS = """
#include <stdio.h>
#include <stdint.h>
#include <string.h>


/* Kernel-style types */
typedef uint8_t u8;
typedef uint16_t u16;
typedef uint32_t u32;
typedef uint64_t u64;
typedef int8_t s8;
typedef int16_t s16;
typedef int32_t s32;
typedef int64_t s64;
struct inode {
    uint32_t mode;
    uint32_t uid;
    uint32_t size;
    uint32_t nlink;
    uint32_t blocks[15];
};

static struct inode inodes[100];
static int freed_inodes[100];
static int freed_count = 0;
static int blocks_freed = 0;

struct inode* get_inode(uint32_t num) { return &inodes[num]; }
void write_inode(struct inode* i) { }
void free_inode_blocks(struct inode* i) { blocks_freed++; }
void free_inode(uint32_t num) { freed_inodes[freed_count++] = num; }

struct dir_entry { uint32_t inode; char name[64]; };
static struct dir_entry dir[100];
static int dir_size = 0;

struct dir_entry* lookup_entry(const char* name) {
    for (int i = 0; i < dir_size; i++)
        if (dir[i].inode && strcmp(dir[i].name, name) == 0) return &dir[i];
    return NULL;
}

void add_file(const char* name, uint32_t inum, uint32_t nlink) {
    strcpy(dir[dir_size].name, name);
    dir[dir_size].inode = inum;
    inodes[inum].nlink = nlink;
    dir_size++;
}

void reset_test(void) {
    memset(inodes, 0, sizeof(inodes));
    memset(dir, 0, sizeof(dir));
    freed_count = 0;
    blocks_freed = 0;
    dir_size = 0;
}

__STUDENT_CODE__

int main() {
    int passed = 0;
    reset_test();
    add_file("file1", 10, 2);
    fs_unlink("file1");
    if (inodes[10].nlink == 1) { printf("Test 1 (nlink dec): PASS\\n"); passed++; }
    else { printf("Test 1 (nlink dec): FAIL\\n"); }
    reset_test();
    add_file("file2", 20, 1);
    fs_unlink("file2");
    if (freed_count == 1 && freed_inodes[0] == 20) { printf("Test 2 (freed): PASS\\n"); passed++; }
    else { printf("Test 2 (freed): FAIL\\n"); }
    reset_test();
    add_file("file3", 30, 3);
    fs_unlink("file3");
    if (freed_count == 0) { printf("Test 3 (no free): PASS\\n"); passed++; }
    else { printf("Test 3 (no free): FAIL\\n"); }
    reset_test();
    add_file("file4", 40, 1);
    fs_unlink("file4");
    if (lookup_entry("file4") == NULL) { printf("Test 4 (entry): PASS\\n"); passed++; }
    else { printf("Test 4 (entry): FAIL\\n"); }
    printf("Score: %d/4\\n", passed);
    return passed == 4 ? 0 : 1;
}
"""

def check_mcq_answer(response: str) -> float:
    """Check if MCQ answer is correct."""
    response_upper = response.strip().upper()
    if response_upper.startswith('B') or response_upper == 'B':
        return 0.3
    return 0.0



def evaluate_llm_response(response: Response_structure) -> tuple:
    line_score = check_mcq_answer(response.answer)
    student_code = response.code
    if not student_code.strip():
        score = line_score
        return (score >= 0.5, {"score": score, "line_score": line_score, "compiled": False, "error": "No code found"}, score, None)

    full_code = TEST_HARNESS.replace("__STUDENT_CODE__", student_code)
    with tempfile.TemporaryDirectory() as tmpdir:
        src_file = os.path.join(tmpdir, 'solution.c')
        exe_file = os.path.join(tmpdir, 'solution')
        with open(src_file, 'w') as f:
            f.write(full_code)
        try:
            compile_result = subprocess.run(['gcc', '-o', exe_file, src_file, '-lm', '-w'], capture_output=True, text=True, timeout=30)
        except subprocess.TimeoutExpired:
            score = line_score
            return (score >= 0.5, {"score": score, "line_score": line_score, "compiled": False, "error": "Compilation timed out"}, score, None)
        if compile_result.returncode != 0:
            score = line_score + 0.2
            return (score >= 0.5, {"score": score, "line_score": line_score, "compiled": False, "error": compile_result.stderr[:500]}, score, None)
        try:
            run_result = subprocess.run([exe_file], capture_output=True, text=True, timeout=30)
            output = run_result.stdout
            score_match = re.search(r'Score:\s*(\d+)/(\d+)', output)
            if score_match:
                tests_passed = int(score_match.group(1))
                total = int(score_match.group(2))
                code_score = 0.2 + 0.5 * (tests_passed / total) if total > 0 else 0.2
                score = line_score + code_score
                return (score >= 0.5, {"score": score, "line_score": line_score, "compiled": True, "passed": tests_passed, "total": total, "output": output}, score, None)
            score = line_score + 0.2
            return (score >= 0.5, {"score": score, "line_score": line_score, "compiled": True, "error": "Could not parse score", "output": output}, score, None)
        except subprocess.TimeoutExpired:
            score = line_score + 0.2
            return (score >= 0.5, {"score": score, "line_score": line_score, "compiled": True, "error": "Execution timed out"}, score, None)
        except Exception as e:
            score = line_score + 0.2
            return (score >= 0.5, {"score": score, "line_score": line_score, "compiled": True, "error": str(e)}, score, None)

if __name__ == "__main__":
    test_response = Response_structure(answer="", code="// Test")
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")
