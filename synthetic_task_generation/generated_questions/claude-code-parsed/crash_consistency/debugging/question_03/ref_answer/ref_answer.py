#!/usr/bin/env python3
"""
Reference answer for: e2fsck struct inode Link Count Mismatch
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

MCQ_ANSWER = "B"

REFERENCE_CODE = '''
void link_checker_init(struct link_count_checker *lc) {
    lc->inode_count = 0;
    lc->fixes_made = 0;
    for (int i = 0; i < MAX_INODES; i++) {
        lc->inodes[i].inode_id = -1;
        lc->inodes[i].stored_link_count = 0;
        lc->inodes[i].actual_refs = 0;
        lc->inodes[i].valid = false;
    }
}

void link_checker_set_stored_count(struct link_count_checker *lc, int inode_id, int count) {
    for (int i = 0; i < lc->inode_count; i++) {
        if (lc->inodes[i].inode_id == inode_id) {
            lc->inodes[i].stored_link_count = count;
            lc->inodes[i].valid = true;
            return;
        }
    }
    if (lc->inode_count < MAX_INODES) {
        lc->inodes[lc->inode_count].inode_id = inode_id;
        lc->inodes[lc->inode_count].stored_link_count = count;
        lc->inodes[lc->inode_count].actual_refs = 0;
        lc->inodes[lc->inode_count].valid = true;
        lc->inode_count++;
    }
}

void link_checker_add_reference(struct link_count_checker *lc, int inode_id) {
    for (int i = 0; i < lc->inode_count; i++) {
        if (lc->inodes[i].inode_id == inode_id) {
            lc->inodes[i].actual_refs++;
            return;
        }
    }
    if (lc->inode_count < MAX_INODES) {
        lc->inodes[lc->inode_count].inode_id = inode_id;
        lc->inodes[lc->inode_count].stored_link_count = 0;
        lc->inodes[lc->inode_count].actual_refs = 1;
        lc->inodes[lc->inode_count].valid = true;
        lc->inode_count++;
    }
}

int link_checker_check(struct link_count_checker *lc, int inode_id) {
    for (int i = 0; i < lc->inode_count; i++) {
        if (lc->inodes[i].inode_id == inode_id && lc->inodes[i].valid) {
            if (lc->inodes[i].stored_link_count != lc->inodes[i].actual_refs) {
                return 0;  /* mismatch detected */
            }
            return 1;  /* counts match */
        }
    }
    return 0;  /* inode not found */
}

int link_checker_fix(struct link_count_checker *lc, int inode_id) {
    for (int i = 0; i < lc->inode_count; i++) {
        if (lc->inodes[i].inode_id == inode_id && lc->inodes[i].valid) {
            if (lc->inodes[i].stored_link_count != lc->inodes[i].actual_refs) {
                lc->inodes[i].stored_link_count = lc->inodes[i].actual_refs;
                lc->fixes_made++;
                return 1;
            }
            return 0;
        }
    }
    return -1;
}

int link_checker_fix_all(struct link_count_checker *lc) {
    int fixed = 0;
    for (int i = 0; i < lc->inode_count; i++) {
        if (lc->inodes[i].valid &&
            lc->inodes[i].stored_link_count != lc->inodes[i].actual_refs) {
            lc->inodes[i].stored_link_count = lc->inodes[i].actual_refs;
            lc->fixes_made++;
            fixed++;
        }
    }
    return fixed;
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
