#!/usr/bin/env python3
"""
Reference answer for: Flash SSD Basic Implementation - Question 02
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_IMPLEMENTATION = '''
void tracker_init(BlockStateTracker *tracker, int num_blocks, int pages_per_block) {
    tracker->num_blocks = num_blocks;
    tracker->pages_per_block = pages_per_block;
    int total_pages = num_blocks * pages_per_block;
    tracker->page_states = (PageState *)malloc(total_pages * sizeof(PageState));
    for (int i = 0; i < total_pages; i++) {
        tracker->page_states[i] = PAGE_ERASED;
    }
}

bool tracker_program_page(BlockStateTracker *tracker, int block, int page) {
    if (block < 0 || block >= tracker->num_blocks ||
        page < 0 || page >= tracker->pages_per_block) {
        return false;
    }
    int idx = block * tracker->pages_per_block + page;
    if (tracker->page_states[idx] != PAGE_ERASED) {
        return false;  // Can only program erased pages
    }
    tracker->page_states[idx] = PAGE_VALID;
    return true;
}

bool tracker_invalidate_page(BlockStateTracker *tracker, int block, int page) {
    if (block < 0 || block >= tracker->num_blocks ||
        page < 0 || page >= tracker->pages_per_block) {
        return false;
    }
    int idx = block * tracker->pages_per_block + page;
    if (tracker->page_states[idx] != PAGE_VALID) {
        return false;  // Can only invalidate valid pages
    }
    tracker->page_states[idx] = PAGE_INVALID;
    return true;
}

int tracker_erase_block(BlockStateTracker *tracker, int block) {
    if (block < 0 || block >= tracker->num_blocks) {
        return -1;
    }
    int valid_count = 0;
    int start_idx = block * tracker->pages_per_block;
    for (int i = 0; i < tracker->pages_per_block; i++) {
        if (tracker->page_states[start_idx + i] == PAGE_VALID) {
            valid_count++;
        }
        tracker->page_states[start_idx + i] = PAGE_ERASED;
    }
    return valid_count;
}

PageState tracker_get_page_state(BlockStateTracker *tracker, int block, int page) {
    if (block < 0 || block >= tracker->num_blocks ||
        page < 0 || page >= tracker->pages_per_block) {
        return PAGE_ERASED;  // Default
    }
    int idx = block * tracker->pages_per_block + page;
    return tracker->page_states[idx];
}

void tracker_get_block_stats(BlockStateTracker *tracker, int block, int *erased, int *valid, int *invalid) {
    *erased = 0;
    *valid = 0;
    *invalid = 0;
    if (block < 0 || block >= tracker->num_blocks) {
        return;
    }
    int start_idx = block * tracker->pages_per_block;
    for (int i = 0; i < tracker->pages_per_block; i++) {
        switch (tracker->page_states[start_idx + i]) {
            case PAGE_ERASED: (*erased)++; break;
            case PAGE_VALID: (*valid)++; break;
            case PAGE_INVALID: (*invalid)++; break;
        }
    }
}

void tracker_destroy(BlockStateTracker *tracker) {
    if (tracker->page_states) {
        free(tracker->page_states);
    }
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
