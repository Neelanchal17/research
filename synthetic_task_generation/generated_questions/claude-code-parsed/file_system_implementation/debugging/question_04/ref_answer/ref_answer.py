#!/usr/bin/env python3
"""
Reference answer for: Directory Entry Not Null-Terminated
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

MCQ_ANSWER = "B"

REFERENCE_CODE = '''
int add_dir_entry(const char *name, uint32_t target_inode) {
    struct dir_entry *de = find_free_entry();
    if (!de) return -1;

    int name_length = strlen(name);
    if (name_length > MAX_NAME_LEN) return -1;

    de->inode = target_inode;
    de->name_len = name_length;
    de->file_type = 1;  /* Regular file */
    memcpy(de->name, name, name_length);
    de->name[name_length] = '\\0';  /* Fix: add null terminator */
    return 0;
}

struct dir_entry* lookup_entry(const char *name) {
    int i;
    for (i = 0; i < entry_count; i++) {
        if (strcmp(entries[i].name, name) == 0) {
            return &entries[i];
        }
    }
    return NULL;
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
