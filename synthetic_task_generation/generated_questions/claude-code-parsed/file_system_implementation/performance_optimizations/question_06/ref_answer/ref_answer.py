#!/usr/bin/env python3
"""
Reference answer for: Performance Optimization Question 6: Extent-Based Allocation

This file contains the reference implementation that passes all tests.
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure



def get_reference_answer() -> str:
    """Return the reference answer as C code."""
    return """
void extent_init(struct extent_file *ef) {
    ef->extent_count = 0;
    ef->total_blocks = 0;
    for (int i = 0; i < MAX_EXTENTS; i++) {
        ef->extents[i].valid = false;
    }
}

int extent_add(struct extent_file *ef, uint32_t logical, uint32_t physical, uint32_t length) {
    /* Try to merge with existing extent */
    for (int i = 0; i < MAX_EXTENTS; i++) {
        if (ef->extents[i].valid) {
            uint32_t ext_end_log = ef->extents[i].logical_start + ef->extents[i].length;
            uint32_t ext_end_phys = ef->extents[i].physical_start + ef->extents[i].length;

            /* Check if contiguous */
            if (logical == ext_end_log && physical == ext_end_phys) {
                ef->extents[i].length += length;
                ef->total_blocks += length;
                return 0;
            }
        }
    }

    /* Create new extent */
    for (int i = 0; i < MAX_EXTENTS; i++) {
        if (!ef->extents[i].valid) {
            ef->extents[i].logical_start = logical;
            ef->extents[i].physical_start = physical;
            ef->extents[i].length = length;
            ef->extents[i].valid = true;
            ef->extent_count++;
            ef->total_blocks += length;
            return 0;
        }
    }

    return -1;  /* No space for new extent */
}

int extent_lookup(struct extent_file *ef, uint32_t logical_block) {
    for (int i = 0; i < MAX_EXTENTS; i++) {
        if (ef->extents[i].valid) {
            uint32_t start = ef->extents[i].logical_start;
            uint32_t end = start + ef->extents[i].length;
            if (logical_block >= start && logical_block < end) {
                uint32_t offset = logical_block - start;
                return ef->extents[i].physical_start + offset;
            }
        }
    }
    return -1;  /* Not found */
}

int extent_remove(struct extent_file *ef, uint32_t logical_start, uint32_t length) {
    for (int i = 0; i < MAX_EXTENTS; i++) {
        if (ef->extents[i].valid &&
            ef->extents[i].logical_start == logical_start) {
            ef->total_blocks -= ef->extents[i].length;
            ef->extents[i].valid = false;
            ef->extent_count--;
            return 0;
        }
    }
    return -1;
}
"""



def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=get_reference_answer())

if __name__ == "__main__":
    print(get_reference_answer())
