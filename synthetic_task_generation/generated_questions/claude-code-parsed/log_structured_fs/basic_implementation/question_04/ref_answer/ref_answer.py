#!/usr/bin/env python3
"""
Reference answer for: Basic Implementation Question 4: Checkpoint Region Management
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_IMPLEMENTATION = '''
void cr_init(CheckpointRegion *cr) {
    cr->timestamp = 0;
    cr->log_end = 0;
    cr->num_pieces = 0;
    cr->is_valid = false;
    for (int i = 0; i < MAX_IMAP_PIECES; i++) {
        cr->imap_addrs[i] = -1;
    }
}

bool cr_parse(CheckpointRegion *cr, uint32_t timestamp, int32_t *imap_addrs,
              int num_pieces, uint32_t log_end) {
    if (num_pieces < 0 || num_pieces > MAX_IMAP_PIECES) {
        return false;
    }

    cr->timestamp = timestamp;
    cr->log_end = log_end;
    cr->num_pieces = num_pieces;

    for (int i = 0; i < num_pieces; i++) {
        cr->imap_addrs[i] = imap_addrs[i];
    }

    cr->is_valid = true;
    return true;
}

uint32_t cr_get_timestamp(CheckpointRegion *cr) {
    return cr->timestamp;
}

uint32_t cr_get_log_end(CheckpointRegion *cr) {
    return cr->log_end;
}

int32_t cr_get_imap_addr(CheckpointRegion *cr, int piece_idx) {
    if (piece_idx < 0 || piece_idx >= cr->num_pieces) {
        return -1;
    }
    return cr->imap_addrs[piece_idx];
}

int cr_get_num_pieces(CheckpointRegion *cr) {
    return cr->num_pieces;
}

bool cr_validate(CheckpointRegion *cr) {
    if (!cr->is_valid || cr->num_pieces <= 0) {
        return false;
    }

    for (int i = 0; i < cr->num_pieces; i++) {
        if (cr->imap_addrs[i] < 0) {
            return false;
        }
    }

    return true;
}
'''

def get_reference_answer() -> str:
    return REFERENCE_IMPLEMENTATION

def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=REFERENCE_IMPLEMENTATION)

if __name__ == "__main__":
    print(get_reference_answer())
