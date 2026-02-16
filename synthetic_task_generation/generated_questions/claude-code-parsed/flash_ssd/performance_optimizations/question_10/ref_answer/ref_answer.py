#!/usr/bin/env python3
"""
Reference answer for: Flash SSD Performance Optimization - Question 10
"""

REFERENCE_IMPLEMENTATION = '''
void cmap_init(CompressedMap *cm, int num_pages, int pages_per_block) {
    cm->num_logical_pages = num_pages;
    cm->pages_per_block = pages_per_block;
    int num_blocks = (num_pages + pages_per_block - 1) / pages_per_block;

    cm->block_map = (int64_t *)malloc(num_blocks * sizeof(int64_t));
    for (int i = 0; i < num_blocks; i++) {
        cm->block_map[i] = -1;
    }

    cm->max_exceptions = num_pages / 10;
    cm->exception_map = (int64_t *)malloc(cm->max_exceptions * sizeof(int64_t));
    cm->exception_lba = (int *)malloc(cm->max_exceptions * sizeof(int));
    cm->exception_count = 0;
}

void cmap_insert(CompressedMap *cm, int logical_page, int physical_page) {
    int block = logical_page / cm->pages_per_block;
    int offset = logical_page % cm->pages_per_block;

    // Check for exception first
    for (int i = 0; i < cm->exception_count; i++) {
        if (cm->exception_lba[i] == logical_page) {
            cm->exception_map[i] = physical_page;
            return;
        }
    }

    // Try block-level mapping for sequential data
    if (offset == physical_page % cm->pages_per_block) {
        int64_t block_base = physical_page - offset;
        if (cm->block_map[block] == -1) {
            cm->block_map[block] = block_base;
            return;
        }
        if (cm->block_map[block] == block_base) {
            return;
        }
    }

    // Add as exception
    if (cm->exception_count < cm->max_exceptions) {
        cm->exception_lba[cm->exception_count] = logical_page;
        cm->exception_map[cm->exception_count] = physical_page;
        cm->exception_count++;
    }
}

int cmap_lookup(CompressedMap *cm, int logical_page) {
    for (int i = 0; i < cm->exception_count; i++) {
        if (cm->exception_lba[i] == logical_page) {
            return (int)cm->exception_map[i];
        }
    }

    int block = logical_page / cm->pages_per_block;
    int offset = logical_page % cm->pages_per_block;

    if (cm->block_map[block] != -1) {
        return (int)(cm->block_map[block] + offset);
    }
    return -1;
}

void cmap_delete(CompressedMap *cm, int logical_page) {
    for (int i = 0; i < cm->exception_count; i++) {
        if (cm->exception_lba[i] == logical_page) {
            for (int j = i; j < cm->exception_count - 1; j++) {
                cm->exception_lba[j] = cm->exception_lba[j + 1];
                cm->exception_map[j] = cm->exception_map[j + 1];
            }
            cm->exception_count--;
            return;
        }
    }
}

int cmap_get_memory_bytes(CompressedMap *cm) {
    int num_blocks = (cm->num_logical_pages + cm->pages_per_block - 1) / cm->pages_per_block;
    return num_blocks * sizeof(int64_t) + cm->exception_count * (sizeof(int64_t) + sizeof(int));
}

double cmap_get_compression_ratio(CompressedMap *cm) {
    int full = cm->num_logical_pages * sizeof(int64_t);
    int compressed = cmap_get_memory_bytes(cm);
    if (compressed == 0) return 1.0;
    return (double)full / compressed;
}

void cmap_destroy(CompressedMap *cm) {
    if (cm->block_map) free(cm->block_map);
    if (cm->exception_map) free(cm->exception_map);
    if (cm->exception_lba) free(cm->exception_lba);
}
'''

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

def get_reference_answer() -> str:
    """Return the reference implementation."""
    return REFERENCE_IMPLEMENTATION

def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=REFERENCE_IMPLEMENTATION)

if __name__ == "__main__":
    print(get_reference_answer())
