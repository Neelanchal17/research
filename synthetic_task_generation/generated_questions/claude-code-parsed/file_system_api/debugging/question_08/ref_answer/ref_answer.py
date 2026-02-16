#!/usr/bin/env python3
"""
Reference answer for: Size Truncation Bug (Linux VFS Compatible)
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

MCQ_ANSWER = "B"

REFERENCE_CODE = '''
#include <stdint.h>
#include <stdbool.h>
#include <sys/types.h>

typedef struct {
    int64_t size;           /* Fixed: 64-bit for large files */
    int64_t block_count;    /* Fixed: 64-bit */
} file_info_t;

#define BLOCK_SIZE 4096

int64_t get_file_blocks(file_info_t *info) {
    /* Fixed: Use 64-bit arithmetic */
    int64_t blocks = (info->size + BLOCK_SIZE - 1) / BLOCK_SIZE;
    return blocks;
}

void update_file_size(file_info_t *info, size_t new_size) {
    info->size = (int64_t)new_size;  /* Fixed: Proper 64-bit assignment */
    info->block_count = get_file_blocks(info);
}
'''

def get_reference_answer() -> dict:
    """Return the reference answer."""
    return {
        "answer": MCQ_ANSWER,
        "code": REFERENCE_CODE
    }

def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(answer=MCQ_ANSWER, code=REFERENCE_CODE)

if __name__ == "__main__":
    ans = get_reference_answer()
    print(f"MCQ Answer: {ans['answer']}")
    print(f"Reference Code:\n{ans['code']}")
