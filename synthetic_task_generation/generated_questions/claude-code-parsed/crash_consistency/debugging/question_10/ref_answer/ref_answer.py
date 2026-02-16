#!/usr/bin/env python3
"""
Reference answer for: e2fsck Directory Entry Corruption
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

MCQ_ANSWER = "B"

REFERENCE_CODE = '''
void dir_checker_init(struct directory_checker *dc, int inode_id, int parent_inode) {
    dc->inode_id = inode_id;
    dc->parent_inode = parent_inode;
    dc->entry_count = 0;
    for (int i = 0; i < 1024; i++) {
        dc->inode_allocated[i] = false;
    }
}

void dir_checker_set_inode_state(struct directory_checker *dc, int inode, bool allocated) {
    if (inode >= 0 && inode < 1024) {
        dc->inode_allocated[inode] = allocated;
    }
}

void dir_checker_add_entry(struct directory_checker *dc, const char *name, int inode) {
    if (dc->entry_count < MAX_ENTRIES) {
        strncpy(dc->entries[dc->entry_count].name, name, NAME_LEN - 1);
        dc->entries[dc->entry_count].name[NAME_LEN - 1] = '\\0';
        dc->entries[dc->entry_count].inode = inode;
        dc->entries[dc->entry_count].valid = true;
        dc->entry_count++;
    }
}

int dir_checker_check(struct directory_checker *dc) {
    int errors = 0;
    bool found_dot = false;
    bool found_dotdot = false;

    for (int i = 0; i < dc->entry_count; i++) {
        if (!dc->entries[i].valid) continue;

        /* Check "." entry */
        if (strcmp(dc->entries[i].name, ".") == 0) {
            found_dot = true;
            if (dc->entries[i].inode != dc->inode_id) {
                errors++;
            }
        }
        /* Check ".." entry */
        else if (strcmp(dc->entries[i].name, "..") == 0) {
            found_dotdot = true;
            if (dc->entries[i].inode != dc->parent_inode) {
                errors++;
            }
        }
        /* Check if referenced inode is allocated */
        else {
            int inode = dc->entries[i].inode;
            if (inode >= 0 && inode < 1024 && !dc->inode_allocated[inode]) {
                errors++;
            }
        }
    }

    if (!found_dot) errors++;
    if (!found_dotdot) errors++;

    return errors;
}

void dir_checker_fix(struct directory_checker *dc) {
    bool found_dot = false;
    bool found_dotdot = false;

    for (int i = 0; i < dc->entry_count; i++) {
        if (!dc->entries[i].valid) continue;

        /* Fix "." entry */
        if (strcmp(dc->entries[i].name, ".") == 0) {
            found_dot = true;
            dc->entries[i].inode = dc->inode_id;
        }
        /* Fix ".." entry */
        else if (strcmp(dc->entries[i].name, "..") == 0) {
            found_dotdot = true;
            dc->entries[i].inode = dc->parent_inode;
        }
        /* Remove entries pointing to unallocated inodes */
        else {
            int inode = dc->entries[i].inode;
            if (inode >= 0 && inode < 1024 && !dc->inode_allocated[inode]) {
                dc->entries[i].valid = false;
            }
        }
    }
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
