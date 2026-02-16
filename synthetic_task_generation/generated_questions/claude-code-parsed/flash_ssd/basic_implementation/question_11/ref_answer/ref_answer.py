#!/usr/bin/env python3
"""
Reference answer for: Flash SSD Basic Implementation - Question 11
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_IMPLEMENTATION = '''
void gc_init(SimpleGC *gc, int num_blocks, int pages_per_block) {
    gc->num_blocks = num_blocks;
    gc->pages_per_block = pages_per_block;
    int total_pages = num_blocks * pages_per_block;
    gc->page_valid = (bool *)malloc(total_pages * sizeof(bool));
    gc->page_lba = (int *)malloc(total_pages * sizeof(int));
    for (int i = 0; i < total_pages; i++) {
        gc->page_valid[i] = false;
        gc->page_lba[i] = -1;
    }
}

void gc_set_page_valid(SimpleGC *gc, int block, int page, int logical_addr) {
    if (block >= 0 && block < gc->num_blocks && page >= 0 && page < gc->pages_per_block) {
        int idx = block * gc->pages_per_block + page;
        gc->page_valid[idx] = true;
        gc->page_lba[idx] = logical_addr;
    }
}

void gc_set_page_invalid(SimpleGC *gc, int block, int page) {
    if (block >= 0 && block < gc->num_blocks && page >= 0 && page < gc->pages_per_block) {
        int idx = block * gc->pages_per_block + page;
        gc->page_valid[idx] = false;
    }
}

int gc_get_valid_count(SimpleGC *gc, int block) {
    if (block < 0 || block >= gc->num_blocks) {
        return 0;
    }
    int count = 0;
    int start_idx = block * gc->pages_per_block;
    for (int i = 0; i < gc->pages_per_block; i++) {
        if (gc->page_valid[start_idx + i]) {
            count++;
        }
    }
    return count;
}

int gc_collect_block(SimpleGC *gc, int block, ValidPage *valid_pages) {
    if (block < 0 || block >= gc->num_blocks) {
        return 0;
    }
    int count = 0;
    int start_idx = block * gc->pages_per_block;
    for (int p = 0; p < gc->pages_per_block; p++) {
        if (gc->page_valid[start_idx + p]) {
            valid_pages[count].lba = gc->page_lba[start_idx + p];
            valid_pages[count].block = block;
            valid_pages[count].page = p;
            count++;
        }
        // Erase the block (mark all pages as invalid)
        gc->page_valid[start_idx + p] = false;
        gc->page_lba[start_idx + p] = -1;
    }
    return count;
}

int gc_select_victim(SimpleGC *gc) {
    int victim = -1;
    int min_valid = gc->pages_per_block + 1;
    bool has_invalid = false;

    for (int b = 0; b < gc->num_blocks; b++) {
        int valid_count = gc_get_valid_count(gc, b);
        int start_idx = b * gc->pages_per_block;

        // Check if block has any invalid pages (candidates for GC)
        bool block_has_invalid = false;
        for (int p = 0; p < gc->pages_per_block; p++) {
            if (!gc->page_valid[start_idx + p] && gc->page_lba[start_idx + p] == -1) {
                // Page was never written or was invalidated
            }
        }

        // A block is a victim candidate if it has at least one valid and one invalid page
        int start = b * gc->pages_per_block;
        int valid = 0, used = 0;
        for (int p = 0; p < gc->pages_per_block; p++) {
            if (gc->page_valid[start + p]) valid++;
        }

        // Only consider blocks that have some valid pages but not all
        if (valid > 0 && valid < gc->pages_per_block) {
            if (valid < min_valid) {
                min_valid = valid;
                victim = b;
            }
        }
    }
    return victim;
}

void gc_destroy(SimpleGC *gc) {
    if (gc->page_valid) free(gc->page_valid);
    if (gc->page_lba) free(gc->page_lba);
}
'''

def get_reference_answer() -> str:
    """Return the reference implementation."""
    return REFERENCE_IMPLEMENTATION


def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=REFERENCE_IMPLEMENTATION)

if __name__ == "__main__":
    print(get_reference_answer())
