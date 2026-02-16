#!/usr/bin/env python3
"""
Reference answer for: Performance Optimization Question 3: Rotational Layout Optimization

This file contains the reference implementation that passes all tests.
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure



def get_reference_answer() -> str:
    """Return the reference answer as C code."""
    return """
void tl_init(struct track_layout *tl) {
    /* Default: sequential layout (no optimization) */
    for (int i = 0; i < BLOCKS_PER_TRACK; i++) {
        tl->block_positions[i] = i;
    }
    tl->rotational_delays = 0;
    tl->blocks_read = 0;
}

void tl_optimize_layout(struct track_layout *tl) {
    /* Interleave blocks to account for skip factor */
    /* Place logical block i at physical position (i * (SKIP_FACTOR + 1)) % BLOCKS_PER_TRACK */
    int spacing = SKIP_FACTOR + 1;
    int pos = 0;
    for (int i = 0; i < BLOCKS_PER_TRACK; i++) {
        tl->block_positions[i] = pos;
        pos = (pos + spacing) % BLOCKS_PER_TRACK;
    }
}

int tl_read_sequential(struct track_layout *tl, int start, int count) {
    if (start < 0 || start >= BLOCKS_PER_TRACK || count <= 0) return -1;

    int current_pos = tl->block_positions[start];
    tl->blocks_read++;

    for (int i = 1; i < count && (start + i) < BLOCKS_PER_TRACK; i++) {
        int next_pos = tl->block_positions[start + i];
        int expected_pos = (current_pos + SKIP_FACTOR + 1) % BLOCKS_PER_TRACK;

        if (next_pos != expected_pos) {
            /* Need to wait for rotation */
            int wait = (next_pos - current_pos - SKIP_FACTOR - 1 + BLOCKS_PER_TRACK) % BLOCKS_PER_TRACK;
            if (wait > 0) {
                tl->rotational_delays++;
            }
        }
        current_pos = next_pos;
        tl->blocks_read++;
    }

    return 0;
}

double tl_delays_per_block(struct track_layout *tl) {
    if (tl->blocks_read == 0) return 0.0;
    return (double)tl->rotational_delays / tl->blocks_read;
}
"""



def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=get_reference_answer())

if __name__ == "__main__":
    print(get_reference_answer())
