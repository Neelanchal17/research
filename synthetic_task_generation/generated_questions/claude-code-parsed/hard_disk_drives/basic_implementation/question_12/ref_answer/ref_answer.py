#!/usr/bin/env python3
"""
Reference answer for: Disk Head Position Tracker
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_IMPLEMENTATION = '''
void tracker_init(DiskHeadTracker* tracker, int initial_position, int max_track) {
    tracker->current_position = initial_position;
    tracker->max_track = max_track;
    tracker->seek_count = 0;
    tracker->total_seek_distance = 0;
}

int tracker_seek_to(DiskHeadTracker* tracker, int track) {
    int distance = abs(track - tracker->current_position);
    if (tracker->seek_count < MAX_SEEKS) {
        tracker->seek_distances[tracker->seek_count] = distance;
    }
    tracker->seek_count++;
    tracker->total_seek_distance += distance;
    tracker->current_position = track;
    return distance;
}

int tracker_get_current_position(DiskHeadTracker* tracker) {
    return tracker->current_position;
}

int tracker_get_total_seek_distance(DiskHeadTracker* tracker) {
    return tracker->total_seek_distance;
}

int tracker_get_seek_count(DiskHeadTracker* tracker) {
    return tracker->seek_count;
}

double tracker_get_average_seek_distance(DiskHeadTracker* tracker) {
    if (tracker->seek_count == 0) {
        return 0.0;
    }
    return (double)tracker->total_seek_distance / tracker->seek_count;
}

void tracker_get_seek_histogram(DiskHeadTracker* tracker, int* buckets, int num_buckets) {
    // Initialize buckets to zero
    for (int i = 0; i < num_buckets; i++) {
        buckets[i] = 0;
    }

    if (tracker->seek_count == 0 || tracker->max_track == 0) {
        return;
    }

    // Bucket size
    int bucket_size = (tracker->max_track + 1 + num_buckets - 1) / num_buckets;

    // Fill buckets
    int count = tracker->seek_count < MAX_SEEKS ? tracker->seek_count : MAX_SEEKS;
    for (int i = 0; i < count; i++) {
        int bucket_idx = tracker->seek_distances[i] / bucket_size;
        if (bucket_idx >= num_buckets) {
            bucket_idx = num_buckets - 1;
        }
        buckets[bucket_idx]++;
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
