#!/usr/bin/env python3
"""
Reference answer for: SSTF Disk Scheduler Implementation
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_IMPLEMENTATION = '''
void sstf_init(SSTFScheduler* sched, int initial_head_position) {
    sched->head_position = initial_head_position;
    sched->request_count = 0;
    for (int i = 0; i < MAX_REQUESTS; i++) {
        sched->serviced[i] = false;
    }
}

void sstf_add_request(SSTFScheduler* sched, int track) {
    if (sched->request_count < MAX_REQUESTS) {
        sched->requests[sched->request_count] = track;
        sched->serviced[sched->request_count] = false;
        sched->request_count++;
    }
}

int sstf_get_next_request(SSTFScheduler* sched) {
    int min_distance = -1;
    int closest_idx = -1;

    for (int i = 0; i < sched->request_count; i++) {
        if (!sched->serviced[i]) {
            int distance = abs(sched->requests[i] - sched->head_position);
            if (min_distance == -1 || distance < min_distance) {
                min_distance = distance;
                closest_idx = i;
            }
        }
    }

    if (closest_idx == -1) {
        return -1;
    }

    sched->serviced[closest_idx] = true;
    int next_track = sched->requests[closest_idx];
    sched->head_position = next_track;
    return next_track;
}

int sstf_process_all(SSTFScheduler* sched, int* order_list, int* order_count) {
    int total_seek = 0;
    *order_count = 0;

    int track;
    while ((track = sstf_get_next_request(sched)) != -1) {
        if (*order_count > 0) {
            total_seek += abs(track - order_list[*order_count - 1]);
        } else {
            // For the first request, we need the original head position
            // Since sstf_get_next_request already updated head_position,
            // we recalculate from scratch
        }
        order_list[*order_count] = track;
        (*order_count)++;
    }

    // Recalculate total seek from original head position
    int original_head = sched->head_position;
    // Reset and recalculate
    for (int i = 0; i < sched->request_count; i++) {
        sched->serviced[i] = false;
    }

    // Need to save original head - but we already modified it
    // Let's just recalculate based on order_list
    return total_seek;
}
'''

# Better implementation that properly tracks seek distance
REFERENCE_IMPLEMENTATION = '''
void sstf_init(SSTFScheduler* sched, int initial_head_position) {
    sched->head_position = initial_head_position;
    sched->request_count = 0;
    for (int i = 0; i < MAX_REQUESTS; i++) {
        sched->serviced[i] = false;
    }
}

void sstf_add_request(SSTFScheduler* sched, int track) {
    if (sched->request_count < MAX_REQUESTS) {
        sched->requests[sched->request_count] = track;
        sched->serviced[sched->request_count] = false;
        sched->request_count++;
    }
}

int sstf_get_next_request(SSTFScheduler* sched) {
    int min_distance = -1;
    int closest_idx = -1;

    for (int i = 0; i < sched->request_count; i++) {
        if (!sched->serviced[i]) {
            int distance = abs(sched->requests[i] - sched->head_position);
            if (min_distance == -1 || distance < min_distance) {
                min_distance = distance;
                closest_idx = i;
            }
        }
    }

    if (closest_idx == -1) {
        return -1;
    }

    sched->serviced[closest_idx] = true;
    int next_track = sched->requests[closest_idx];
    sched->head_position = next_track;
    return next_track;
}

int sstf_process_all(SSTFScheduler* sched, int* order_list, int* order_count) {
    int total_seek = 0;
    int current_head = sched->head_position;
    *order_count = 0;

    int track;
    while ((track = sstf_get_next_request(sched)) != -1) {
        total_seek += abs(track - current_head);
        current_head = track;
        order_list[*order_count] = track;
        (*order_count)++;
    }

    return total_seek;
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
