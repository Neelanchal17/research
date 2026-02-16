#!/usr/bin/env python3
"""
Reference answer for: Off-by-One Error in Buffer Read (Linux VFS Compatible)
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

MCQ_ANSWER = "B"

REFERENCE_CODE = '''
#include <stdint.h>
#include <stdbool.h>
#include <string.h>

#define BUFFER_SIZE 256

typedef struct {
    uint8_t data[1024];
    size_t size;
    size_t pos;
} file_t;

/* Read up to count bytes into buffer, null-terminate */
ssize_t file_read_string(file_t *f, char *buffer, size_t count) {
    if (count == 0) return 0;

    if (f->pos >= f->size) {
        buffer[0] = '\\0';
        return 0;
    }

    size_t available = f->size - f->pos;
    size_t max_read = count - 1;  /* Reserve space for null terminator */
    size_t to_read = (available < max_read) ? available : max_read;

    memcpy(buffer, f->data + f->pos, to_read);
    buffer[to_read] = '\\0';
    f->pos += to_read;

    return to_read;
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
