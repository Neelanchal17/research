#!/usr/bin/env python3
"""
Reference answer for: Directory Empty Check Bug (Linux VFS Compatible)
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

MCQ_ANSWER = "B"

REFERENCE_CODE = '''
int32_t count_real_entries(directory_t *dir) {
    int32_t count = 0;
    for (int32_t i = 0; i < dir->count; i++) {
        /* Fixed: Check for both "." and ".." */
        if (strcmp(dir->names[i], ".") != 0 && strcmp(dir->names[i], "..") != 0) {
            count++;
        }
    }
    return count;
}

bool is_dir_empty(directory_t *dir) {
    /* Fixed: Use count_real_entries to exclude . and .. */
    return count_real_entries(dir) == 0;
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
