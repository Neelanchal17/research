#!/usr/bin/env python3
"""
Reference answer for: New Feature Development Question 4: Extent-Based Block Tracking
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_IMPLEMENTATION = '''
void extent_init(ExtentMap *em) {
    em->num_extents = 0;
    em->total_blocks = 0;
    for (int i = 0; i < MAX_EXTENTS; i++) {
        em->extents[i].start_block = -1;
        em->extents[i].length = 0;
    }
}

bool extent_is_contiguous(ExtentMap *em, int32_t start) {
    if (em->num_extents == 0) {
        return false;
    }

    Extent *last = &em->extents[em->num_extents - 1];
    return (last->start_block + last->length == start);
}

bool extent_add_blocks(ExtentMap *em, int32_t start, int32_t count) {
    if (count <= 0) {
        return false;
    }

    /* Check if contiguous with last extent */
    if (em->num_extents > 0 && extent_is_contiguous(em, start)) {
        em->extents[em->num_extents - 1].length += count;
        em->total_blocks += count;
        return true;
    }

    /* Need new extent */
    if (em->num_extents >= MAX_EXTENTS) {
        return false;
    }

    em->extents[em->num_extents].start_block = start;
    em->extents[em->num_extents].length = count;
    em->num_extents++;
    em->total_blocks += count;

    return true;
}

int32_t extent_get_block(ExtentMap *em, int32_t logical_block) {
    if (logical_block < 0 || (uint32_t)logical_block >= em->total_blocks) {
        return -1;
    }

    int32_t offset = logical_block;
    for (int i = 0; i < em->num_extents; i++) {
        if (offset < em->extents[i].length) {
            return em->extents[i].start_block + offset;
        }
        offset -= em->extents[i].length;
    }

    return -1;
}

uint32_t extent_get_total(ExtentMap *em) {
    return em->total_blocks;
}

int extent_get_count(ExtentMap *em) {
    return em->num_extents;
}
'''

def get_reference_answer() -> str:
    return REFERENCE_IMPLEMENTATION

def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=REFERENCE_IMPLEMENTATION)

if __name__ == "__main__":
    print(get_reference_answer())
