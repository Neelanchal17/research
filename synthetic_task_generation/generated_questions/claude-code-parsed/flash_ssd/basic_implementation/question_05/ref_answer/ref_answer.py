#!/usr/bin/env python3
"""
Reference answer for: Flash SSD Basic Implementation - Question 05
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_IMPLEMENTATION = '''
void wl_tracker_init(WearLevelingTracker *tracker, int num_blocks) {
    tracker->num_blocks = num_blocks;
    tracker->total_erases = 0;
    tracker->erase_counts = (uint32_t *)malloc(num_blocks * sizeof(uint32_t));
    for (int i = 0; i < num_blocks; i++) {
        tracker->erase_counts[i] = 0;
    }
}

void wl_tracker_record_erase(WearLevelingTracker *tracker, int block) {
    if (block >= 0 && block < tracker->num_blocks) {
        tracker->erase_counts[block]++;
        tracker->total_erases++;
    }
}

uint32_t wl_tracker_get_erase_count(WearLevelingTracker *tracker, int block) {
    if (block >= 0 && block < tracker->num_blocks) {
        return tracker->erase_counts[block];
    }
    return 0;
}

int wl_tracker_get_min_erased_block(WearLevelingTracker *tracker) {
    int min_block = 0;
    uint32_t min_count = tracker->erase_counts[0];
    for (int i = 1; i < tracker->num_blocks; i++) {
        if (tracker->erase_counts[i] < min_count) {
            min_count = tracker->erase_counts[i];
            min_block = i;
        }
    }
    return min_block;
}

int wl_tracker_get_max_erased_block(WearLevelingTracker *tracker) {
    int max_block = 0;
    uint32_t max_count = tracker->erase_counts[0];
    for (int i = 1; i < tracker->num_blocks; i++) {
        if (tracker->erase_counts[i] > max_count) {
            max_count = tracker->erase_counts[i];
            max_block = i;
        }
    }
    return max_block;
}

bool wl_tracker_needs_wear_leveling(WearLevelingTracker *tracker, int threshold) {
    int min_block = wl_tracker_get_min_erased_block(tracker);
    int max_block = wl_tracker_get_max_erased_block(tracker);
    uint32_t diff = tracker->erase_counts[max_block] - tracker->erase_counts[min_block];
    return diff > (uint32_t)threshold;
}

uint64_t wl_tracker_get_total_erases(WearLevelingTracker *tracker) {
    return tracker->total_erases;
}

void wl_tracker_destroy(WearLevelingTracker *tracker) {
    if (tracker->erase_counts) {
        free(tracker->erase_counts);
    }
}
'''

def get_reference_answer() -> str:
    """Return the reference implementation."""
    return REFERENCE_IMPLEMENTATION


def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=REFERENCE_IMPLEMENTATION)

if __name__ == "__main__":
    print(get_reference_answer())
