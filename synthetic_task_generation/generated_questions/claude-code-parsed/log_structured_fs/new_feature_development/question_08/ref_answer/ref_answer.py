#!/usr/bin/env python3
"""
Reference answer for: New Feature Development Question 8: Segment Reservation
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_IMPLEMENTATION = '''
void reserve_init(SegmentReserve *sr, int num_segments, int min_reserved) {
    sr->num_segments = num_segments;
    sr->min_reserved = min_reserved;
    sr->reserved_count = min_reserved;
    sr->free_count = num_segments - min_reserved;

    /* First min_reserved segments are reserved, rest are free */
    for (int i = 0; i < MAX_SEGMENTS; i++) {
        if (i < num_segments) {
            if (i < min_reserved) {
                sr->is_free[i] = false;
                sr->is_reserved[i] = true;
            } else {
                sr->is_free[i] = true;
                sr->is_reserved[i] = false;
            }
        } else {
            sr->is_free[i] = false;
            sr->is_reserved[i] = false;
        }
    }
}

int reserve_alloc(SegmentReserve *sr) {
    /* Allocate from non-reserved free segments */
    for (int i = 0; i < sr->num_segments; i++) {
        if (sr->is_free[i] && !sr->is_reserved[i]) {
            sr->is_free[i] = false;
            sr->free_count--;
            return i;
        }
    }
    return -1;
}

int reserve_alloc_reserved(SegmentReserve *sr) {
    /* Allocate from reserved segments */
    for (int i = 0; i < sr->num_segments; i++) {
        if (sr->is_reserved[i]) {
            sr->is_reserved[i] = false;
            sr->reserved_count--;
            return i;
        }
    }
    return -1;
}

void reserve_free(SegmentReserve *sr, int segment) {
    if (segment < 0 || segment >= sr->num_segments) {
        return;
    }

    if (!sr->is_free[segment] && !sr->is_reserved[segment]) {
        sr->is_free[segment] = true;
        sr->free_count++;
    }
}

bool reserve_to_reserved(SegmentReserve *sr, int segment) {
    if (segment < 0 || segment >= sr->num_segments) {
        return false;
    }

    if (sr->is_free[segment]) {
        sr->is_free[segment] = false;
        sr->is_reserved[segment] = true;
        sr->free_count--;
        sr->reserved_count++;
        return true;
    }

    return false;
}

int reserve_get_free(SegmentReserve *sr) {
    return sr->free_count;
}

bool reserve_needs_cleaning(SegmentReserve *sr) {
    return sr->free_count == 0;
}
'''

def get_reference_answer() -> str:
    return REFERENCE_IMPLEMENTATION

def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=REFERENCE_IMPLEMENTATION)

if __name__ == "__main__":
    print(get_reference_answer())
