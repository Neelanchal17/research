#!/usr/bin/env python3
"""
Reference answer for: Flash SSD Performance Optimization - Question 01
"""

REFERENCE_IMPLEMENTATION = '''
void gc_init(OptimizedGC *gc, int num_blocks, int pages_per_block) {
    gc->num_blocks = num_blocks;
    gc->pages_per_block = pages_per_block;
    gc->valid_counts = (int *)calloc(num_blocks, sizeof(int));
    gc->last_access_time = (uint64_t *)calloc(num_blocks, sizeof(uint64_t));
    gc->host_writes = 0;
    gc->flash_writes = 0;
}

void gc_record_access(OptimizedGC *gc, int block, uint64_t timestamp) {
    gc->last_access_time[block] = timestamp;
}

void gc_update_valid_count(OptimizedGC *gc, int block, int delta) {
    gc->valid_counts[block] += delta;
}

int gc_select_victim_costbenefit(OptimizedGC *gc, uint64_t current_time) {
    int best_victim = 0;
    double best_score = -1.0;

    for (int i = 0; i < gc->num_blocks; i++) {
        int valid = gc->valid_counts[i];
        int invalid = gc->pages_per_block - valid;
        if (invalid == 0) continue;

        // Cost-benefit: (age * invalid_pages) / (1 + valid_pages)
        uint64_t age = current_time - gc->last_access_time[i];
        double score = (double)(age * invalid) / (1.0 + valid);

        if (score > best_score) {
            best_score = score;
            best_victim = i;
        }
    }
    return best_victim;
}

int gc_collect_block(OptimizedGC *gc, int block) {
    int valid_pages = gc->valid_counts[block];
    gc->flash_writes += valid_pages;  // Move valid pages
    gc->valid_counts[block] = 0;
    return valid_pages;
}

double gc_get_waf(OptimizedGC *gc) {
    if (gc->host_writes == 0) return 0.0;
    return (double)gc->flash_writes / gc->host_writes;
}

void gc_destroy(OptimizedGC *gc) {
    if (gc->valid_counts) free(gc->valid_counts);
    if (gc->last_access_time) free(gc->last_access_time);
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
