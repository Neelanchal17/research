#!/usr/bin/env python3
"""
Reference answer for: Path Traversal Vulnerability (Linux VFS Compatible)
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

MCQ_ANSWER = "B"

REFERENCE_CODE = '''
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdbool.h>

#define MAX_PATH 256
#define BASE_DIR "/var/data"

/* Check if filename is safe (no path components) */
bool is_safe_path(const char *path) {
    if (path == NULL || path[0] == '\\0') {
        return false;  /* Empty or null */
    }
    if (path[0] == '.') {
        return false;  /* Hidden file or relative path */
    }
    if (path[0] == '/') {
        return false;  /* Absolute path */
    }
    if (strchr(path, '/') != NULL) {
        return false;  /* Contains path separator */
    }
    if (strstr(path, "..") != NULL) {
        return false;  /* Parent directory reference */
    }
    return true;
}

/* Open file within base directory - SECURE */
int open_user_file(const char *filename, char *full_path, size_t path_size) {
    /* Validate filename first */
    if (!is_safe_path(filename)) {
        return -1;  /* Reject unsafe filenames */
    }

    snprintf(full_path, path_size, "%s/%s", BASE_DIR, filename);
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
