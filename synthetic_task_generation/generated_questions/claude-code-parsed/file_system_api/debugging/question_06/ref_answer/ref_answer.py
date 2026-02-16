#!/usr/bin/env python3
"""
Reference answer for: Incorrect Seek Implementation (Linux VFS Compatible)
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

#define SEEK_SET 0
#define SEEK_CUR 1
#define SEEK_END 2

typedef struct {
    size_t offset;
    size_t size;
} file_t;

off_t file_seek(file_t *f, off_t offset, int whence) {
    off_t new_offset;

    switch (whence) {
        case SEEK_SET:
            new_offset = offset;
            break;
        case SEEK_CUR:
            new_offset = (off_t)f->offset + offset;  /* Fixed: add current offset */
            break;
        case SEEK_END:
            new_offset = (off_t)f->size + offset;  /* Fixed: add file size */
            break;
        default:
            return -1;
    }

    /* Fixed: Validate non-negative result */
    if (new_offset < 0) {
        return -1;
    }

    f->offset = new_offset;
    return new_offset;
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
