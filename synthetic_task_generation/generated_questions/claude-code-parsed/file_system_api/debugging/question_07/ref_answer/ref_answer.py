#!/usr/bin/env python3
"""
Reference answer for: Double Close File Descriptor (Linux VFS Compatible)
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

MCQ_ANSWER = "B"

REFERENCE_CODE = '''
int process_file(const char *path) {
    int fd = open(path, 0);
    if (fd < 0) return -1;

    int result = 0;
    char buf[256];
    ssize_t n = read(fd, buf, sizeof(buf));

    if (n < 0) {
        result = -1;
        goto cleanup;
    }

    if (n == 0) {
        result = 0;
        goto cleanup;
    }

    /* Process data... */
    if (buf[0] == 'X') {
        result = -2;  /* Special exit */
        goto cleanup;
    }

    /* More processing... */
    result = 0;

cleanup:
    close(fd);
    return result;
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
