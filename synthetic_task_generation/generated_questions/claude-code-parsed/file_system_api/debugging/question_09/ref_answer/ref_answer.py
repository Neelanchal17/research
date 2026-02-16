#!/usr/bin/env python3
"""
Reference answer for: Missing Null Terminator (Linux VFS Compatible)
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

MCQ_ANSWER = "B"

REFERENCE_CODE = '''
#include <stdio.h>
#include <string.h>
#include <unistd.h>

#define MAX_NAME 255

int read_filename(int fd, char *name, size_t max_len) {
    if (max_len == 0) return -1;

    ssize_t n = read(fd, name, max_len - 1);  /* Reserve space for null */

    if (n < 0) {
        return -1;
    }

    if (n == 0) {
        name[0] = '\\0';
        return 0;
    }

    /* Remove trailing newline if present */
    if (name[n-1] == '\\n') {
        name[n-1] = '\\0';
    } else {
        name[n] = '\\0';  /* Always null-terminate */
    }

    return n;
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
