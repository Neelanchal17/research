#!/usr/bin/env python3
"""
Reference answer for: New Feature Development Question 6: Segment Age Tracking
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_IMPLEMENTATION = '''
void age_init(AgeTracker *at, int num_segments) {
    at->num_segments = num_segments;
    at->current_time = 0;

    for (int i = 0; i < MAX_SEGMENTS; i++) {
        at->age[i] = 0;
        at->last_write[i] = 0;
    }
}

void age_record_write(AgeTracker *at, int segment) {
    if (segment < 0 || segment >= at->num_segments) {
        return;
    }

    at->last_write[segment] = at->current_time;
}

void age_tick(AgeTracker *at, uint32_t ticks) {
    at->current_time += ticks;
}

uint32_t age_get_age(AgeTracker *at, int segment) {
    if (segment < 0 || segment >= at->num_segments) {
        return 0;
    }

    return at->current_time - at->last_write[segment];
}

int age_get_oldest(AgeTracker *at) {
    int oldest = 0;
    uint32_t max_age = 0;

    for (int i = 0; i < at->num_segments; i++) {
        uint32_t seg_age = age_get_age(at, i);
        if (seg_age > max_age) {
            max_age = seg_age;
            oldest = i;
        }
    }

    return oldest;
}

int age_count_older_than(AgeTracker *at, uint32_t threshold) {
    int count = 0;

    for (int i = 0; i < at->num_segments; i++) {
        if (age_get_age(at, i) > threshold) {
            count++;
        }
    }

    return count;
}
'''

def get_reference_answer() -> str:
    return REFERENCE_IMPLEMENTATION

def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=REFERENCE_IMPLEMENTATION)

if __name__ == "__main__":
    print(get_reference_answer())
