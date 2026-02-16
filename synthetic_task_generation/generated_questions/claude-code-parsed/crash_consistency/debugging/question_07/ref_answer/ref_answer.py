#!/usr/bin/env python3
"""
Reference answer for: e2fsck Bitmap Inconsistency
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

MCQ_ANSWER = "B"

REFERENCE_CODE = '''
void fixer_init(struct bitmap_fixer *f) {
    for (int i = 0; i < MAX_BLOCKS; i++) {
        f->bitmap[i] = false;
        f->referenced[i] = false;
        f->ref_inode[i] = -1;
    }
}

void fixer_set_bitmap(struct bitmap_fixer *f, int block, bool allocated) {
    if (block >= 0 && block < MAX_BLOCKS) {
        f->bitmap[block] = allocated;
    }
}

void fixer_add_reference(struct bitmap_fixer *f, int block, int inode) {
    if (block >= 0 && block < MAX_BLOCKS) {
        f->referenced[block] = true;
        f->ref_inode[block] = inode;
    }
}

int fixer_find_leaks(struct bitmap_fixer *f, int *leaks, int max_leaks) {
    int count = 0;
    for (int i = 0; i < MAX_BLOCKS && count < max_leaks; i++) {
        /* Space leak: referenced by inode but marked free in bitmap */
        if (f->referenced[i] && !f->bitmap[i]) {
            leaks[count++] = i;
        }
    }
    return count;
}

int fixer_find_orphans(struct bitmap_fixer *f, int *orphans, int max_orphans) {
    int count = 0;
    for (int i = 0; i < MAX_BLOCKS && count < max_orphans; i++) {
        /* Orphan: marked allocated but not referenced by any inode */
        if (f->bitmap[i] && !f->referenced[i]) {
            orphans[count++] = i;
        }
    }
    return count;
}

void fixer_fix_all(struct bitmap_fixer *f) {
    for (int i = 0; i < MAX_BLOCKS; i++) {
        if (f->referenced[i] && !f->bitmap[i]) {
            /* Fix space leak: mark as allocated */
            f->bitmap[i] = true;
        } else if (f->bitmap[i] && !f->referenced[i]) {
            /* Fix orphan: mark as free */
            f->bitmap[i] = false;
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
