#!/usr/bin/env python3
"""
Reference answer for: Performance Optimization Question 10: Segment Usage Tracking
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure


REFERENCE_IMPLEMENTATION = '''
void usage_init(UsageTracker *ut, int num_segments, int blocks_per_seg) {
    ut->num_segments = num_segments;
    ut->blocks_per_segment = blocks_per_seg;
    ut->total_live = 0;
    ut->total_capacity = num_segments * blocks_per_seg;
    for (int i = 0; i < MAX_SEGMENTS; i++) {
        ut->live_blocks[i] = 0;
        ut->total_blocks[i] = 0;
    }
}

void usage_write_block(UsageTracker *ut, int segment) {
    if (segment >= 0 && segment < ut->num_segments) {
        ut->live_blocks[segment]++;
        ut->total_blocks[segment]++;
        ut->total_live++;
    }
}

void usage_invalidate_block(UsageTracker *ut, int segment) {
    if (segment >= 0 && segment < ut->num_segments && ut->live_blocks[segment] > 0) {
        ut->live_blocks[segment]--;
        ut->total_live--;
    }
}

double usage_get_utilization(UsageTracker *ut, int segment) {
    if (segment < 0 || segment >= ut->num_segments) return 0.0;
    return (double)ut->live_blocks[segment] / ut->blocks_per_segment;
}

double usage_get_total_utilization(UsageTracker *ut) {
    if (ut->total_capacity == 0) return 0.0;
    return (double)ut->total_live / ut->total_capacity;
}

int usage_get_live_blocks(UsageTracker *ut, int segment) {
    if (segment < 0 || segment >= ut->num_segments) return 0;
    return ut->live_blocks[segment];
}
'''

def get_reference_answer() -> str:
    return REFERENCE_IMPLEMENTATION


def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=get_reference_answer())

if __name__ == "__main__":
    print(get_reference_answer())
