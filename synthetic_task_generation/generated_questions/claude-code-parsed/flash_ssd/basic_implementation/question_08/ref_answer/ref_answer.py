#!/usr/bin/env python3
"""
Reference answer for: Flash SSD Basic Implementation - Question 08
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_IMPLEMENTATION = '''
void allocator_init(FreePageAllocator *alloc, int num_blocks, int pages_per_block) {
    alloc->num_blocks = num_blocks;
    alloc->pages_per_block = pages_per_block;
    alloc->current_block = 0;
    alloc->current_page = 0;
    int total_pages = num_blocks * pages_per_block;
    alloc->free_count = total_pages;
    alloc->page_free = (bool *)malloc(total_pages * sizeof(bool));
    for (int i = 0; i < total_pages; i++) {
        alloc->page_free[i] = true;
    }
}

bool allocator_allocate(FreePageAllocator *alloc, int *block_num, int *page_num) {
    if (alloc->free_count == 0) {
        return false;
    }

    // Sequential allocation
    *block_num = alloc->current_block;
    *page_num = alloc->current_page;

    int idx = alloc->current_block * alloc->pages_per_block + alloc->current_page;
    alloc->page_free[idx] = false;
    alloc->free_count--;

    // Move to next page
    alloc->current_page++;
    if (alloc->current_page >= alloc->pages_per_block) {
        alloc->current_page = 0;
        alloc->current_block++;
    }

    return true;
}

void allocator_free_block(FreePageAllocator *alloc, int block) {
    if (block < 0 || block >= alloc->num_blocks) {
        return;
    }
    int start_idx = block * alloc->pages_per_block;
    for (int i = 0; i < alloc->pages_per_block; i++) {
        if (!alloc->page_free[start_idx + i]) {
            alloc->page_free[start_idx + i] = true;
            alloc->free_count++;
        }
    }
}

int allocator_get_free_count(FreePageAllocator *alloc) {
    return alloc->free_count;
}

int allocator_get_current_block(FreePageAllocator *alloc) {
    return alloc->current_block;
}

bool allocator_is_block_full(FreePageAllocator *alloc, int block) {
    if (block < 0 || block >= alloc->num_blocks) {
        return false;
    }
    int start_idx = block * alloc->pages_per_block;
    for (int i = 0; i < alloc->pages_per_block; i++) {
        if (alloc->page_free[start_idx + i]) {
            return false;
        }
    }
    return true;
}

void allocator_destroy(FreePageAllocator *alloc) {
    if (alloc->page_free) {
        free(alloc->page_free);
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
