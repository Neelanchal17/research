#!/usr/bin/env python3
"""
Reference answer for: Free Block Hint Not Updated (ext2)
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

MCQ_ANSWER = "B"

REFERENCE_CODE = '''
/* Insert an extent into the tree */
int extent_tree_insert(struct extent_tree *tree, uint64_t start_block, uint32_t length) {
    if (tree->count >= tree->capacity) return -1;

    /* Add new extent */
    tree->extents[tree->count].start_block = start_block;
    tree->extents[tree->count].length = length;
    tree->extents[tree->count].flags = 0;
    tree->count++;
    return 0;
}

/* Lookup extent containing block */
struct extent *extent_tree_lookup(struct extent_tree *tree, uint64_t block) {
    for (int i = 0; i < tree->count; i++) {
        struct extent *ext = &tree->extents[i];
        if (block >= ext->start_block && block < ext->start_block + ext->length) {
            return ext;
        }
    }
    return NULL;
}

/* Remove extent starting at block */
int extent_tree_remove(struct extent_tree *tree, uint64_t start_block) {
    for (int i = 0; i < tree->count; i++) {
        if (tree->extents[i].start_block == start_block) {
            /* Shift remaining extents */
            for (int j = i; j < tree->count - 1; j++) {
                tree->extents[j] = tree->extents[j + 1];
            }
            tree->count--;
            return 0;
        }
    }
    return -1;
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
