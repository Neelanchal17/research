#!/usr/bin/env python3
"""
Reference answer for: f2fs Directory Entry Not Null-Terminated
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

MCQ_ANSWER = "B"

REFERENCE_CODE = '''
bool dir_add_entry(struct dir_entry *entry, const char *name, int32_t inode) {
    size_t len = strlen(name);
    if (len > MAX_NAME) return false;

    strncpy(entry->name, name, MAX_NAME);
    entry->name[MAX_NAME] = '\\0';  /* FIX: Ensure null termination */
    entry->inode = inode;
    entry->valid = true;
    return true;
}

const char* dir_get_name(struct dir_entry *entry) {
    if (!entry->valid) return NULL;
    return entry->name;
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
