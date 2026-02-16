#!/usr/bin/env python3
"""
Reference answer for: Flash SSD Performance Optimization - Question 06
"""

REFERENCE_IMPLEMENTATION = '''
void bgc_init(BackgroundGC *gc, int num_blocks, int pages_per_block, double threshold) {
    gc->num_blocks = num_blocks;
    gc->pages_per_block = pages_per_block;
    gc->free_threshold = threshold;
    gc->io_load = 0.0;
    gc->gc_intensity = 0.5;
    gc->gc_pages_moved = 0;
    gc->foreground_ios = 0;
    gc->latency_sum = 0.0;
    gc->latency_samples = 0;
}

void bgc_set_io_load(BackgroundGC *gc, double load) {
    gc->io_load = load;
}

bool bgc_should_run(BackgroundGC *gc, double current_free_ratio) {
    // Run GC if free space is below threshold
    return current_free_ratio < gc->free_threshold;
}

double bgc_get_intensity(BackgroundGC *gc) {
    // Inverse relationship: less load = more aggressive GC
    gc->gc_intensity = 1.0 - gc->io_load;
    if (gc->gc_intensity < 0.1) gc->gc_intensity = 0.1;
    return gc->gc_intensity;
}

int bgc_run_step(BackgroundGC *gc) {
    int pages_to_move = (int)(gc->pages_per_block * gc->gc_intensity);
    gc->gc_pages_moved += pages_to_move;
    return pages_to_move;
}

double bgc_get_latency_impact(BackgroundGC *gc) {
    if (gc->latency_samples == 0) return 1.0;
    return gc->latency_sum / gc->latency_samples;
}

void bgc_destroy(BackgroundGC *gc) {
    // No dynamic memory to free in this implementation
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
