#!/usr/bin/env python3
"""
Reference answer for: Performance Optimization Question 8: Threaded Segment Cleaning
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure


REFERENCE_IMPLEMENTATION = '''
void segmgr_init(SegmentManager *sm) {
    for (int i = 0; i < MAX_SEGMENTS; i++) {
        sm->state[i] = SEG_FREE;
    }
    sm->active_segment = -1;
    sm->cleaning_segment = -1;
    sm->free_count = MAX_SEGMENTS;
    sm->sealed_count = 0;
}

int segmgr_get_free(SegmentManager *sm) {
    for (int i = 0; i < MAX_SEGMENTS; i++) {
        if (sm->state[i] == SEG_FREE) {
            sm->state[i] = SEG_ACTIVE;
            sm->active_segment = i;
            sm->free_count--;
            return i;
        }
    }
    return -1;
}

void segmgr_seal_active(SegmentManager *sm) {
    if (sm->active_segment >= 0) {
        sm->state[sm->active_segment] = SEG_SEALED;
        sm->sealed_count++;
        sm->active_segment = -1;
    }
}

int segmgr_start_clean(SegmentManager *sm, int seg_id) {
    if (seg_id < 0 || seg_id >= MAX_SEGMENTS) return -1;
    if (sm->state[seg_id] != SEG_SEALED) return -1;

    sm->state[seg_id] = SEG_CLEANING;
    sm->cleaning_segment = seg_id;
    sm->sealed_count--;
    return 0;
}

void segmgr_complete_clean(SegmentManager *sm, int seg_id) {
    if (seg_id >= 0 && seg_id < MAX_SEGMENTS &&
        sm->state[seg_id] == SEG_CLEANING) {
        sm->state[seg_id] = SEG_FREE;
        sm->free_count++;
        if (sm->cleaning_segment == seg_id) {
            sm->cleaning_segment = -1;
        }
    }
}

int segmgr_count_state(SegmentManager *sm, SegmentState state) {
    int count = 0;
    for (int i = 0; i < MAX_SEGMENTS; i++) {
        if (sm->state[i] == state) count++;
    }
    return count;
}

bool segmgr_is_cleaning(SegmentManager *sm) {
    return sm->cleaning_segment >= 0;
}
'''

def get_reference_answer() -> str:
    return REFERENCE_IMPLEMENTATION


def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=get_reference_answer())

if __name__ == "__main__":
    print(get_reference_answer())
