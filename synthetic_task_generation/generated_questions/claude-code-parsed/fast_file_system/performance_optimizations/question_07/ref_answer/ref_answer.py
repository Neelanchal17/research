#!/usr/bin/env python3
"""
Reference answer for: Performance Optimization Question 7: Summary Information Batching

This file contains the reference implementation that passes all tests.
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure



def get_reference_answer() -> str:
    """Return the reference answer as C code."""
    return """
void sm_init(struct summary_manager *sm) {
    for (int i = 0; i < NUM_CG; i++) {
        sm->summaries[i].free_blocks = 0;
        sm->summaries[i].free_inodes = 0;
        sm->summaries[i].dirty = 0;
    }
    sm->write_count = 0;
    sm->update_count = 0;
}

void sm_update(struct summary_manager *sm, int cg, int block_delta, int inode_delta) {
    if (cg < 0 || cg >= NUM_CG) return;

    sm->summaries[cg].free_blocks += block_delta;
    sm->summaries[cg].free_inodes += inode_delta;
    sm->summaries[cg].dirty = 1;
    sm->update_count++;
}

int sm_flush(struct summary_manager *sm) {
    int flushed = 0;

    for (int i = 0; i < NUM_CG; i++) {
        if (sm->summaries[i].dirty) {
            /* Write summary to disk (simulated) */
            sm->write_count++;
            sm->summaries[i].dirty = 0;
            flushed++;
        }
    }

    return flushed;
}

double sm_writes_per_update(struct summary_manager *sm) {
    if (sm->update_count == 0) return 0.0;
    return (double)sm->write_count / sm->update_count;
}
"""



def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=get_reference_answer())

if __name__ == "__main__":
    print(get_reference_answer())
