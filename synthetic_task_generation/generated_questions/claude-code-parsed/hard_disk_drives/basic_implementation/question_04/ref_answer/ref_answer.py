#!/usr/bin/env python3
"""
Reference answer for: C-SCAN Disk Scheduler Implementation
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_IMPLEMENTATION = '''
int compare_int(const void* a, const void* b) {
    return (*(int*)a - *(int*)b);
}

void cscan_init(CSCANScheduler* sched, int initial_head, int max_track) {
    sched->head_position = initial_head;
    sched->max_track = max_track;
    sched->request_count = 0;
}

void cscan_add_request(CSCANScheduler* sched, int track) {
    if (sched->request_count < MAX_REQUESTS) {
        sched->requests[sched->request_count] = track;
        sched->request_count++;
    }
}

int cscan_process_all(CSCANScheduler* sched, int* order_list, int* order_count) {
    int total_seek = 0;
    int current_head = sched->head_position;
    *order_count = 0;

    if (sched->request_count == 0) {
        return 0;
    }

    // Sort requests
    int sorted[MAX_REQUESTS];
    for (int i = 0; i < sched->request_count; i++) {
        sorted[i] = sched->requests[i];
    }
    qsort(sorted, sched->request_count, sizeof(int), compare_int);

    // Find split point (first request >= current head)
    int split = sched->request_count;
    for (int i = 0; i < sched->request_count; i++) {
        if (sorted[i] >= current_head) {
            split = i;
            break;
        }
    }

    // C-SCAN: serve requests from head to max_track
    for (int i = split; i < sched->request_count; i++) {
        order_list[*order_count] = sorted[i];
        total_seek += abs(sorted[i] - current_head);
        current_head = sorted[i];
        (*order_count)++;
    }

    // If there are requests below the starting head
    if (split > 0) {
        // Go to max_track
        total_seek += abs(sched->max_track - current_head);
        current_head = sched->max_track;

        // Jump to 0 (counting this as seek distance in C-SCAN)
        total_seek += sched->max_track;
        current_head = 0;

        // Serve requests from 0 going up
        for (int i = 0; i < split; i++) {
            order_list[*order_count] = sorted[i];
            total_seek += abs(sorted[i] - current_head);
            current_head = sorted[i];
            (*order_count)++;
        }
    }

    sched->head_position = current_head;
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
