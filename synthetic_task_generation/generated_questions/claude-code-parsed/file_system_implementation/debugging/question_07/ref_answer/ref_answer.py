#!/usr/bin/env python3
"""
Reference answer for: Directory Size Not Updated Bug
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

MCQ_ANSWER = "B"

REFERENCE_CODE = '''
int dir_add_entry(struct directory *dir, const char *name, uint32_t inode) {
    if (dir->entry_count >= MAX_ENTRIES) return -1;

    int i;
    for (i = 0; i < MAX_ENTRIES; i++) {
        if (!dir->entries[i].valid) {
            strncpy(dir->entries[i].name, name, NAME_LEN-1);
            dir->entries[i].name[NAME_LEN-1] = '\\0';
            dir->entries[i].inode = inode;
            dir->entries[i].valid = true;

            dir->entry_count++;
            dir->reported_size = dir->entry_count;  /* Fix: update reported_size */
            return 0;
        }
    }
    return -1;
}

int dir_remove_entry(struct directory *dir, const char *name) {
    int i;
    for (i = 0; i < MAX_ENTRIES; i++) {
        if (dir->entries[i].valid &&
            strcmp(dir->entries[i].name, name) == 0) {
            dir->entries[i].valid = false;

            dir->entry_count--;
            dir->reported_size = dir->entry_count;  /* Fix: update reported_size */
            return 0;
        }
    }
    return -1;
}

int dir_get_size(struct directory *dir) {
    return dir->reported_size;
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
