#!/usr/bin/env python3
"""
Reference answer for: Performance Optimization Question 12: Free Space Tracking
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure


REFERENCE_IMPLEMENTATION = '''
void free_init(FreeTracker *ft, int num_segments) {
    ft->total_segments = num_segments;
    ft->free_top = num_segments - 1;

    for (int i = 0; i < num_segments; i++) {
        ft->free_list[i] = i;
        ft->is_free[i] = true;
    }
    for (int i = num_segments; i < MAX_SEGMENTS; i++) {
        ft->is_free[i] = false;
    }
}

int free_alloc(FreeTracker *ft) {
    if (ft->free_top < 0) {
        return -1;  /* No free segments */
    }
    int segment = ft->free_list[ft->free_top];
    ft->free_top--;
    ft->is_free[segment] = false;
    return segment;
}

void free_release(FreeTracker *ft, int segment) {
    if (segment < 0 || segment >= ft->total_segments) return;
    if (ft->is_free[segment]) return;  /* Already free */

    ft->free_top++;
    ft->free_list[ft->free_top] = segment;
    ft->is_free[segment] = true;
}

bool free_is_free(FreeTracker *ft, int segment) {
    if (segment < 0 || segment >= ft->total_segments) return false;
    return ft->is_free[segment];
}

int free_count(FreeTracker *ft) {
    return ft->free_top + 1;
}

bool free_has_free(FreeTracker *ft) {
    return ft->free_top >= 0;
}
'''

def get_reference_answer() -> str:
    return REFERENCE_IMPLEMENTATION


def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=get_reference_answer())

if __name__ == "__main__":
    print(get_reference_answer())
