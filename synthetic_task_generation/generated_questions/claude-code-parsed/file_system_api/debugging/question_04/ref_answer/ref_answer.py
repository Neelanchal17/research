#!/usr/bin/env python3
"""
Reference answer for: TOCTOU Race Condition (Linux VFS Compatible)
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

MCQ_ANSWER = "B"

REFERENCE_CODE = '''
#include <stdio.h>
#include <stdlib.h>
#include <unistd.h>
#include <fcntl.h>
#include <sys/stat.h>

#define ALLOWED_UID 1000

/* Write to file if user owns it - FIXED VERSION */
int write_if_owner(const char *path, const char *data, size_t len) {
    struct stat st;

    /* Open file first */
    int fd = open(path, O_WRONLY);
    if (fd < 0) {
        return -3;
    }

    /* Check ownership on the opened file descriptor */
    if (fstat(fd, &st) != 0) {
        close(fd);
        return -1;
    }

    if (st.st_uid != ALLOWED_UID) {
        close(fd);
        return -2;  /* Not owner */
    }

    /* Now safe to write - we verified the actual opened file */
    write(fd, data, len);
    close(fd);
    return 0;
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
