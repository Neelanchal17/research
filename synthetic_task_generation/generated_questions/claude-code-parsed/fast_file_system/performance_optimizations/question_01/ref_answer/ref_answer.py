#!/usr/bin/env python3
"""
Reference answer for: Performance Optimization Question 1: Cylinder Group Block Allocation

This file contains the reference implementation that passes all tests.
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure



def get_reference_answer() -> str:
    """Return the reference answer as C code."""
    return """
void cga_init(struct cg_allocator *cga) {
    for (int i = 0; i < NUM_CG; i++) {
        cga->free_blocks[i] = BLOCKS_PER_CG;
    }
    cga->last_alloc_cg = 0;
    cga->total_seeks = 0;
    cga->total_allocs = 0;
}

int cga_alloc_block(struct cg_allocator *cga, int preferred_cg) {
    if (preferred_cg < 0 || preferred_cg >= NUM_CG) {
        preferred_cg = 0;
    }

    int cg = preferred_cg;

    /* Try preferred CG first */
    if (cga->free_blocks[cg] > 0) {
        cga->free_blocks[cg]--;
        int seek = abs(cg - cga->last_alloc_cg);
        cga->total_seeks += seek;
        cga->last_alloc_cg = cg;
        cga->total_allocs++;
        return cg * BLOCKS_PER_CG + (BLOCKS_PER_CG - cga->free_blocks[cg] - 1);
    }

    /* Search nearby CGs */
    for (int dist = 1; dist < NUM_CG; dist++) {
        int try_cg = (preferred_cg + dist) % NUM_CG;
        if (cga->free_blocks[try_cg] > 0) {
            cga->free_blocks[try_cg]--;
            int seek = abs(try_cg - cga->last_alloc_cg);
            cga->total_seeks += seek;
            cga->last_alloc_cg = try_cg;
            cga->total_allocs++;
            return try_cg * BLOCKS_PER_CG + (BLOCKS_PER_CG - cga->free_blocks[try_cg] - 1);
        }
        try_cg = (preferred_cg - dist + NUM_CG) % NUM_CG;
        if (cga->free_blocks[try_cg] > 0) {
            cga->free_blocks[try_cg]--;
            int seek = abs(try_cg - cga->last_alloc_cg);
            cga->total_seeks += seek;
            cga->last_alloc_cg = try_cg;
            cga->total_allocs++;
            return try_cg * BLOCKS_PER_CG + (BLOCKS_PER_CG - cga->free_blocks[try_cg] - 1);
        }
    }

    return -1;  /* No free blocks */
}

double cga_avg_seek_distance(struct cg_allocator *cga) {
    if (cga->total_allocs == 0) return 0.0;
    return (double)cga->total_seeks / cga->total_allocs;
}
"""



def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=get_reference_answer())

if __name__ == "__main__":
    print(get_reference_answer())
