#!/usr/bin/env python3
"""
Fix file_system_implementation/debugging questions.
"""

import os

BASE_PARSED = "/home/daixuan2/Storage-System-Design-Benchmark/synthetic_task_generation/generated_questions/claude-code-parsed/file_system_implementation/debugging"
BASE_ORIGIN = "/home/daixuan2/Storage-System-Design-Benchmark/synthetic_task_generation/generated_questions/claude-code-origin/file_system_implementation/debugging"


def fix_question_01():
    """Fix question 01."""
    base = os.path.join(BASE_PARSED, "question_01")

    # Fix evaluation.py with proper escaping
    eval_content = r'''#!/usr/bin/env python3
"""
Evaluation script for line identification debugging question.
Checks line identification and compiles/runs code fix.
"""

import subprocess
import tempfile
import os
import re

EXPECTED_LINES = "Lines 24 and 29 (inode_to_block and inode_offset do not account for 1-based inode numbering)"

TEST_HARNESS = r"""
#include <stdio.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>

#define INODES_PER_BLOCK 16
#define INODE_START_BLOCK 3
#define BLOCK_SIZE 4096

struct inode {
    uint32_t mode;
    uint32_t uid;
    uint32_t size;
    uint32_t blocks[12];
};

static char disk_data[1024 * BLOCK_SIZE];

char* read_block(int block_num) {
    return &disk_data[block_num * BLOCK_SIZE];
}

void init_disk(void) {
    for (int i = 1; i <= 64; i++) {
        int expected_block = INODE_START_BLOCK + ((i - 1) / INODES_PER_BLOCK);
        int expected_offset = (i - 1) % INODES_PER_BLOCK;
        struct inode* inode_ptr = (struct inode*)(disk_data +
            expected_block * BLOCK_SIZE + expected_offset * sizeof(struct inode));
        inode_ptr->mode = i;
        inode_ptr->uid = i * 100;
        inode_ptr->size = i * 1000;
    }
}

__STUDENT_CODE__

int main() {
    init_disk();
    int passed = 0;

    struct inode* inode = read_inode(1);
    if (inode->mode == 1) { printf("Test 1 (inode 1): PASS\n"); passed++; }
    else { printf("Test 1 (inode 1): FAIL\n"); }

    inode = read_inode(16);
    if (inode->mode == 16) { printf("Test 2 (inode 16): PASS\n"); passed++; }
    else { printf("Test 2 (inode 16): FAIL\n"); }

    inode = read_inode(17);
    if (inode->mode == 17) { printf("Test 3 (inode 17): PASS\n"); passed++; }
    else { printf("Test 3 (inode 17): FAIL\n"); }

    inode = read_inode(32);
    if (inode->mode == 32) { printf("Test 4 (inode 32): PASS\n"); passed++; }
    else { printf("Test 4 (inode 32): FAIL\n"); }

    if (inode_to_block(1) == 3) { printf("Test 5 (block calc): PASS\n"); passed++; }
    else { printf("Test 5 (block calc): FAIL\n"); }

    if (inode_offset(1) == 0) { printf("Test 6 (offset calc): PASS\n"); passed++; }
    else { printf("Test 6 (offset calc): FAIL\n"); }

    printf("Score: %d/6\n", passed);
    return passed == 6 ? 0 : 1;
}
"""

def extract_c_code(response: str) -> str:
    """Extract C code from response."""
    pattern = r'```c\s*(.*?)```'
    matches = re.findall(pattern, response, re.DOTALL)
    if matches:
        return '\n'.join(matches)
    pattern = r'```\s*(.*?)```'
    matches = re.findall(pattern, response, re.DOTALL)
    if matches:
        return '\n'.join(matches)
    return ""


def check_line_identification(response: str) -> float:
    """Check if response identifies the correct lines."""
    score = 0.0
    # Check for line number mentions
    if "24" in response or "29" in response:
        score += 0.15
    if "24" in response and "29" in response:
        score += 0.15
    return score


def evaluate(response: str) -> dict:
    """Evaluate the debugging response."""
    # Check line identification (worth 30%)
    line_score = check_line_identification(response)

    # Check code fix with test harness (worth 70%)
    student_code = extract_c_code(response)
    if not student_code.strip():
        return {"score": line_score, "line_score": line_score, "compiled": False, "error": "No code found"}

    full_code = TEST_HARNESS.replace("__STUDENT_CODE__", student_code)

    with tempfile.TemporaryDirectory() as tmpdir:
        src_file = os.path.join(tmpdir, 'solution.c')
        exe_file = os.path.join(tmpdir, 'solution')

        with open(src_file, 'w') as f:
            f.write(full_code)

        try:
            compile_result = subprocess.run(
                ['gcc', '-o', exe_file, src_file, '-lm', '-w'],
                capture_output=True, text=True, timeout=30
            )
        except subprocess.TimeoutExpired:
            return {"score": line_score, "line_score": line_score, "compiled": False, "error": "Compilation timed out"}

        if compile_result.returncode != 0:
            return {"score": line_score + 0.2, "line_score": line_score, "compiled": False, "error": compile_result.stderr[:500]}

        try:
            run_result = subprocess.run([exe_file], capture_output=True, text=True, timeout=30)
            output = run_result.stdout

            score_match = re.search(r'Score:\s*(\d+)/(\d+)', output)
            if score_match:
                passed = int(score_match.group(1))
                total = int(score_match.group(2))
                code_score = 0.2 + 0.5 * (passed / total) if total > 0 else 0.2
                return {
                    "score": line_score + code_score,
                    "line_score": line_score,
                    "compiled": True,
                    "passed": passed,
                    "total": total,
                    "output": output
                }
            return {"score": line_score + 0.2, "line_score": line_score, "compiled": True, "error": "Could not parse score", "output": output}
        except subprocess.TimeoutExpired:
            return {"score": line_score + 0.2, "line_score": line_score, "compiled": True, "error": "Execution timed out"}
        except Exception as e:
            return {"score": line_score + 0.2, "line_score": line_score, "compiled": True, "error": str(e)}


if __name__ == "__main__":
    test_response = """
Lines 24 and 29 contain the bug because they don't account for 1-based indexing.

```c
int inode_to_block(int inode_num) {
    return INODE_START_BLOCK + ((inode_num - 1) / INODES_PER_BLOCK);
}

int inode_offset(int inode_num) {
    return (inode_num - 1) % INODES_PER_BLOCK;
}

struct inode* read_inode(int inode_num) {
    int block = inode_to_block(inode_num);
    int offset = inode_offset(inode_num);
    char* block_data = read_block(block);
    return (struct inode*)(block_data + offset * sizeof(struct inode));
}
```
"""
    result = evaluate(test_response)
    print(f"Test result: {result}")
'''

    with open(os.path.join(base, "evaluation/evaluation.py"), "w") as f:
        f.write(eval_content)
    print("Fixed question_01 evaluation.py")

    # Fix ref_answer.py
    ref_content = '''#!/usr/bin/env python3
"""
Reference answer for: Debugging Question 1: Off-by-One Inode Calculation Error
"""

REFERENCE_ANSWER = """
The bug is in lines 24 and 29 of the original code.

The inode_to_block() and inode_offset() functions do not account for 1-based
inode numbering. When inode numbers start at 1 (not 0), we need to subtract 1
before performing the division and modulo operations.

For example, inode 16 should be at block 3, offset 15 (the last inode in the first block).
But with the buggy code:
- inode_to_block(16) = 3 + (16/16) = 4 (wrong, should be 3)
- inode_offset(16) = 16 % 16 = 0 (wrong, should be 15)

Fixed code:
```c
int inode_to_block(int inode_num) {
    return INODE_START_BLOCK + ((inode_num - 1) / INODES_PER_BLOCK);
}

int inode_offset(int inode_num) {
    return (inode_num - 1) % INODES_PER_BLOCK;
}

struct inode* read_inode(int inode_num) {
    int block = inode_to_block(inode_num);
    int offset = inode_offset(inode_num);
    char* block_data = read_block(block);
    return (struct inode*)(block_data + offset * sizeof(struct inode));
}
```
"""

def get_reference_answer() -> str:
    return REFERENCE_ANSWER

if __name__ == "__main__":
    print(get_reference_answer())
'''

    with open(os.path.join(base, "ref_answer/ref_answer.py"), "w") as f:
        f.write(ref_content)
    print("Fixed question_01 ref_answer.py")

    # Create output_structure.py
    output_struct = '''from pydantic import BaseModel

class Response_structure(BaseModel):
    """Expected response structure for debugging question."""
    bug_lines: str  # The line numbers containing the bug
    code: str  # The fixed code implementation
'''

    with open(os.path.join(base, "output_structure.py"), "w") as f:
        f.write(output_struct)
    print("Created question_01 output_structure.py")


def fix_question_02():
    """Fix question 02."""
    base = os.path.join(BASE_PARSED, "question_02")

    # Fix input.txt
    input_content = '''# Debugging Question 2: Wrong Bitmap Update - Missing Bit Set

## Context

The following block allocator function is supposed to allocate blocks from a bitmap,
but multiple files end up sharing the same blocks causing data corruption.

## Buggy Code

The following code contains a bug:

```c
#include <stdint.h>
#include <stdbool.h>

#define BLOCK_SIZE 4096
#define BITS_PER_BYTE 8

typedef struct {
    uint8_t* bitmap;
    int total_blocks;
    int free_blocks;
} BlockBitmap;

/* Allocate a new data block */
int allocate_block(BlockBitmap* bm) {
    for (int i = 0; i < bm->total_blocks; i++) {
        int byte_idx = i / BITS_PER_BYTE;
        int bit_idx = i % BITS_PER_BYTE;

        if (!(bm->bitmap[byte_idx] & (1 << bit_idx))) {
            /* Found free block */
            bm->free_blocks--;
            /* BUG: Missing bitmap update */
            return i;
        }
    }
    return -1;
}

/* Free a data block */
void free_block(BlockBitmap* bm, int block_num) {
    int byte_idx = block_num / BITS_PER_BYTE;
    int bit_idx = block_num % BITS_PER_BYTE;
    bm->bitmap[byte_idx] &= ~(1 << bit_idx);
    bm->free_blocks++;
}
```

## Task

1. Identify which line(s) contain the bug
2. Provide a fixed implementation of the buggy functions

## Submission Format

Your response should include:
1. The line number(s) that contain the bug and a brief explanation
2. A corrected version of the code in a C code block
'''

    with open(os.path.join(base, "input.txt"), "w") as f:
        f.write(input_content)
    print("Fixed question_02 input.txt")

    # Fix evaluation.py with proper escaping using raw string
    eval_content = r'''#!/usr/bin/env python3
"""
Evaluation script for line identification debugging question.
Checks line identification and compiles/runs code fix.
"""

import subprocess
import tempfile
import os
import re

EXPECTED_LINES = "Line 22 (allocate_block does not set the bit)"

TEST_HARNESS = r"""
#include <stdio.h>
#include <stdint.h>
#include <stdbool.h>
#include <string.h>

#define BLOCK_SIZE 4096
#define BITS_PER_BYTE 8

typedef struct {
    uint8_t* bitmap;
    int total_blocks;
    int free_blocks;
} BlockBitmap;

__STUDENT_CODE__

int main() {
    int passed = 0;
    uint8_t bitmap[8];
    memset(bitmap, 0, sizeof(bitmap));
    BlockBitmap bm = {bitmap, 64, 64};

    int b1 = allocate_block(&bm);
    if (b1 == 0) { printf("Test 1 (first alloc): PASS\n"); passed++; }
    else { printf("Test 1 (first alloc): FAIL\n"); }

    int b2 = allocate_block(&bm);
    if (b2 == 1) { printf("Test 2 (second alloc): PASS\n"); passed++; }
    else { printf("Test 2 (second alloc): FAIL\n"); }

    int b3 = allocate_block(&bm);
    if (b3 == 2) { printf("Test 3 (third alloc): PASS\n"); passed++; }
    else { printf("Test 3 (third alloc): FAIL\n"); }

    free_block(&bm, 1);
    int b4 = allocate_block(&bm);
    if (b4 == 1) { printf("Test 4 (realloc): PASS\n"); passed++; }
    else { printf("Test 4 (realloc): FAIL\n"); }

    if (bm.free_blocks == 61) { printf("Test 5 (count): PASS\n"); passed++; }
    else { printf("Test 5 (count): FAIL\n"); }

    printf("Score: %d/5\n", passed);
    return passed == 5 ? 0 : 1;
}
"""

def extract_c_code(response: str) -> str:
    """Extract C code from response."""
    pattern = r'```c\s*(.*?)```'
    matches = re.findall(pattern, response, re.DOTALL)
    if matches:
        return '\n'.join(matches)
    pattern = r'```\s*(.*?)```'
    matches = re.findall(pattern, response, re.DOTALL)
    if matches:
        return '\n'.join(matches)
    return ""


def check_line_identification(response: str) -> float:
    """Check if response identifies the correct lines."""
    score = 0.0
    # Check for line number mentions - the bug is at line 22 (missing bitmap set)
    if "22" in response:
        score += 0.3
    return score


def evaluate(response: str) -> dict:
    """Evaluate the debugging response."""
    # Check line identification (worth 30%)
    line_score = check_line_identification(response)

    # Check code fix with test harness (worth 70%)
    student_code = extract_c_code(response)
    if not student_code.strip():
        return {"score": line_score, "line_score": line_score, "compiled": False, "error": "No code found"}

    full_code = TEST_HARNESS.replace("__STUDENT_CODE__", student_code)

    with tempfile.TemporaryDirectory() as tmpdir:
        src_file = os.path.join(tmpdir, 'solution.c')
        exe_file = os.path.join(tmpdir, 'solution')

        with open(src_file, 'w') as f:
            f.write(full_code)

        try:
            compile_result = subprocess.run(
                ['gcc', '-o', exe_file, src_file, '-lm', '-w'],
                capture_output=True, text=True, timeout=30
            )
        except subprocess.TimeoutExpired:
            return {"score": line_score, "line_score": line_score, "compiled": False, "error": "Compilation timed out"}

        if compile_result.returncode != 0:
            return {"score": line_score + 0.2, "line_score": line_score, "compiled": False, "error": compile_result.stderr[:500]}

        try:
            run_result = subprocess.run([exe_file], capture_output=True, text=True, timeout=30)
            output = run_result.stdout

            score_match = re.search(r'Score:\s*(\d+)/(\d+)', output)
            if score_match:
                passed = int(score_match.group(1))
                total = int(score_match.group(2))
                code_score = 0.2 + 0.5 * (passed / total) if total > 0 else 0.2
                return {
                    "score": line_score + code_score,
                    "line_score": line_score,
                    "compiled": True,
                    "passed": passed,
                    "total": total,
                    "output": output
                }
            return {"score": line_score + 0.2, "line_score": line_score, "compiled": True, "error": "Could not parse score", "output": output}
        except subprocess.TimeoutExpired:
            return {"score": line_score + 0.2, "line_score": line_score, "compiled": True, "error": "Execution timed out"}
        except Exception as e:
            return {"score": line_score + 0.2, "line_score": line_score, "compiled": True, "error": str(e)}


if __name__ == "__main__":
    test_response = """
Line 22 contains the bug - the allocate_block function does not set the bit in the bitmap.

```c
int allocate_block(BlockBitmap* bm) {
    for (int i = 0; i < bm->total_blocks; i++) {
        int byte_idx = i / BITS_PER_BYTE;
        int bit_idx = i % BITS_PER_BYTE;

        if (!(bm->bitmap[byte_idx] & (1 << bit_idx))) {
            /* Found free block - mark it as used */
            bm->bitmap[byte_idx] |= (1 << bit_idx);
            bm->free_blocks--;
            return i;
        }
    }
    return -1;
}

void free_block(BlockBitmap* bm, int block_num) {
    int byte_idx = block_num / BITS_PER_BYTE;
    int bit_idx = block_num % BITS_PER_BYTE;
    bm->bitmap[byte_idx] &= ~(1 << bit_idx);
    bm->free_blocks++;
}
```
"""
    result = evaluate(test_response)
    print(f"Test result: {result}")
'''

    with open(os.path.join(base, "evaluation/evaluation.py"), "w") as f:
        f.write(eval_content)
    print("Fixed question_02 evaluation.py")

    # Fix ref_answer.py
    ref_content = '''#!/usr/bin/env python3
"""
Reference answer for: Debugging Question 2: Wrong Bitmap Update - Missing Bit Set
"""

REFERENCE_ANSWER = """
The bug is on line 22 of the original code.

The allocate_block() function finds a free block and decrements the free_blocks counter,
but it forgets to mark the block as allocated in the bitmap. This means the same block
will be returned on subsequent calls, causing data corruption.

The fix is to set the corresponding bit in the bitmap before returning the block number.

Fixed code:
```c
int allocate_block(BlockBitmap* bm) {
    for (int i = 0; i < bm->total_blocks; i++) {
        int byte_idx = i / BITS_PER_BYTE;
        int bit_idx = i % BITS_PER_BYTE;

        if (!(bm->bitmap[byte_idx] & (1 << bit_idx))) {
            /* Found free block - mark it as used */
            bm->bitmap[byte_idx] |= (1 << bit_idx);
            bm->free_blocks--;
            return i;
        }
    }
    return -1;
}

void free_block(BlockBitmap* bm, int block_num) {
    int byte_idx = block_num / BITS_PER_BYTE;
    int bit_idx = block_num % BITS_PER_BYTE;
    bm->bitmap[byte_idx] &= ~(1 << bit_idx);
    bm->free_blocks++;
}
```
"""

def get_reference_answer() -> str:
    return REFERENCE_ANSWER

if __name__ == "__main__":
    print(get_reference_answer())
'''

    with open(os.path.join(base, "ref_answer/ref_answer.py"), "w") as f:
        f.write(ref_content)
    print("Fixed question_02 ref_answer.py")

    # Create output_structure.py
    output_struct = '''from pydantic import BaseModel

class Response_structure(BaseModel):
    """Expected response structure for debugging question."""
    bug_lines: str  # The line numbers containing the bug
    code: str  # The fixed code implementation
'''

    with open(os.path.join(base, "output_structure.py"), "w") as f:
        f.write(output_struct)
    print("Created question_02 output_structure.py")


if __name__ == "__main__":
    fix_question_01()
    fix_question_02()
    print("Done!")
