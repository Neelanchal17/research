#!/usr/bin/env python3
"""
Reference answer for: Performance Optimization Question 5: Large File Clustering

This file contains the reference implementation that passes all tests.
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure



def get_reference_answer() -> str:
    """Return the reference answer as C code."""
    return """
void lfa_init(struct large_file_alloc *lfa) {
    memset(lfa->runs, 0, sizeof(lfa->runs));
    lfa->run_count = 0;
    lfa->total_blocks = 0;
}

int lfa_alloc_blocks(struct large_file_alloc *lfa, int count, int *free_bitmap) {
    if (count <= 0 || lfa->run_count >= MAX_RUNS) return -1;

    int allocated = 0;
    int run_start = -1;
    int run_length = 0;

    /* Find contiguous runs of free blocks */
    for (int i = 0; i < BLOCKS_PER_CG && allocated < count; i++) {
        if (free_bitmap[i]) {  /* Block is free */
            if (run_start < 0) {
                run_start = i;
                run_length = 0;
            }
            run_length++;
            free_bitmap[i] = 0;  /* Mark as allocated */
            allocated++;

            /* Check if we have enough or hit max run */
            if (allocated >= count || i == BLOCKS_PER_CG - 1 || !free_bitmap[i + 1]) {
                if (run_length > 0 && lfa->run_count < MAX_RUNS) {
                    lfa->runs[lfa->run_count].start = run_start;
                    lfa->runs[lfa->run_count].length = run_length;
                    lfa->run_count++;
                    lfa->total_blocks += run_length;
                }
                run_start = -1;
                run_length = 0;
            }
        } else {
            /* End current run if any */
            if (run_length > 0 && lfa->run_count < MAX_RUNS) {
                lfa->runs[lfa->run_count].start = run_start;
                lfa->runs[lfa->run_count].length = run_length;
                lfa->run_count++;
                lfa->total_blocks += run_length;
            }
            run_start = -1;
            run_length = 0;
        }
    }

    return allocated;
}

double lfa_avg_run_length(struct large_file_alloc *lfa) {
    if (lfa->run_count == 0) return 0.0;
    return (double)lfa->total_blocks / lfa->run_count;
}

int lfa_total_runs(struct large_file_alloc *lfa) {
    return lfa->run_count;
}
"""



def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=get_reference_answer())

if __name__ == "__main__":
    print(get_reference_answer())
