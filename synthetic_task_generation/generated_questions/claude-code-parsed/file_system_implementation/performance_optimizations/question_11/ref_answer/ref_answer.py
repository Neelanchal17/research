#!/usr/bin/env python3
"""
Reference answer for: Performance Optimization Question 11: Block Coalescing

This file contains the reference implementation that passes all tests.
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure



def get_reference_answer() -> str:
    """Return the reference answer as C code."""
    return """
void coal_init(struct coalescing_allocator *ca, uint32_t total_blocks) {
    ca->region_count = 1;
    ca->total_free = total_blocks;

    /* Start with one big free region */
    ca->regions[0].start = 0;
    ca->regions[0].length = total_blocks;
    ca->regions[0].valid = true;

    for (int i = 1; i < MAX_FREE_REGIONS; i++) {
        ca->regions[i].valid = false;
    }
}

uint32_t coal_alloc(struct coalescing_allocator *ca, uint32_t count) {
    if (ca->total_free < count) return (uint32_t)-1;

    /* Best-fit: find smallest region that fits */
    int best = -1;
    uint32_t best_size = (uint32_t)-1;

    for (int i = 0; i < MAX_FREE_REGIONS; i++) {
        if (ca->regions[i].valid && ca->regions[i].length >= count) {
            if (ca->regions[i].length < best_size) {
                best = i;
                best_size = ca->regions[i].length;
            }
        }
    }

    if (best < 0) return (uint32_t)-1;

    uint32_t block = ca->regions[best].start;

    if (ca->regions[best].length == count) {
        /* Exact fit - remove region */
        ca->regions[best].valid = false;
        ca->region_count--;
    } else {
        /* Partial allocation - shrink region */
        ca->regions[best].start += count;
        ca->regions[best].length -= count;
    }

    ca->total_free -= count;
    return block;
}

void coal_free(struct coalescing_allocator *ca, uint32_t start, uint32_t count) {
    /* Try to coalesce with adjacent regions */
    int merge_prev = -1;
    int merge_next = -1;

    for (int i = 0; i < MAX_FREE_REGIONS; i++) {
        if (ca->regions[i].valid) {
            /* Check if this region ends where we start */
            if (ca->regions[i].start + ca->regions[i].length == start) {
                merge_prev = i;
            }
            /* Check if we end where this region starts */
            if (start + count == ca->regions[i].start) {
                merge_next = i;
            }
        }
    }

    if (merge_prev >= 0 && merge_next >= 0) {
        /* Merge with both neighbors */
        ca->regions[merge_prev].length += count + ca->regions[merge_next].length;
        ca->regions[merge_next].valid = false;
        ca->region_count--;
    } else if (merge_prev >= 0) {
        /* Merge with previous */
        ca->regions[merge_prev].length += count;
    } else if (merge_next >= 0) {
        /* Merge with next */
        ca->regions[merge_next].start = start;
        ca->regions[merge_next].length += count;
    } else {
        /* Create new region */
        for (int i = 0; i < MAX_FREE_REGIONS; i++) {
            if (!ca->regions[i].valid) {
                ca->regions[i].start = start;
                ca->regions[i].length = count;
                ca->regions[i].valid = true;
                ca->region_count++;
                break;
            }
        }
    }

    ca->total_free += count;
}

int coal_largest_free(struct coalescing_allocator *ca) {
    int largest = 0;
    for (int i = 0; i < MAX_FREE_REGIONS; i++) {
        if (ca->regions[i].valid && (int)ca->regions[i].length > largest) {
            largest = ca->regions[i].length;
        }
    }
    return largest;
}
"""



def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=get_reference_answer())

if __name__ == "__main__":
    print(get_reference_answer())
