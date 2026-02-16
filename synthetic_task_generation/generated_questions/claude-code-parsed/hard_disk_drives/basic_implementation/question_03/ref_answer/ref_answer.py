#!/usr/bin/env python3
"""
Reference answer for: SCAN (Elevator) Disk Scheduler Implementation
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_IMPLEMENTATION = '''
int compare_int(const void* a, const void* b) {
    return (*(int*)a - *(int*)b);
}

void scan_init(SCANScheduler* sched, int initial_head, int max_track, int direction) {
    sched->head_position = initial_head;
    sched->max_track = max_track;
    sched->direction = direction;
    sched->request_count = 0;
}

void scan_add_request(SCANScheduler* sched, int track) {
    if (sched->request_count < MAX_REQUESTS) {
        sched->requests[sched->request_count] = track;
        sched->request_count++;
    }
}

int scan_process_all(SCANScheduler* sched, int* order_list, int* order_count) {
    int total_seek = 0;
    int current_head = sched->head_position;
    *order_count = 0;

    // Sort requests
    int sorted[MAX_REQUESTS];
    for (int i = 0; i < sched->request_count; i++) {
        sorted[i] = sched->requests[i];
    }
    qsort(sorted, sched->request_count, sizeof(int), compare_int);

    // Find split point (first request >= current head)
    int split = 0;
    for (int i = 0; i < sched->request_count; i++) {
        if (sorted[i] >= current_head) {
            split = i;
            break;
        }
        if (i == sched->request_count - 1) {
            split = sched->request_count;
        }
    }

    if (sched->direction == DIRECTION_UP) {
        // First serve all requests from head to max_track
        for (int i = split; i < sched->request_count; i++) {
            order_list[*order_count] = sorted[i];
            total_seek += abs(sorted[i] - current_head);
            current_head = sorted[i];
            (*order_count)++;
        }
        // Go to max_track if there were requests in this direction
        if (split < sched->request_count) {
            total_seek += abs(sched->max_track - current_head);
            current_head = sched->max_track;
        }
        // Then serve requests from max_track going down
        for (int i = split - 1; i >= 0; i--) {
            order_list[*order_count] = sorted[i];
            total_seek += abs(sorted[i] - current_head);
            current_head = sorted[i];
            (*order_count)++;
        }
    } else {
        // First serve all requests from head to 0
        for (int i = split - 1; i >= 0; i--) {
            order_list[*order_count] = sorted[i];
            total_seek += abs(sorted[i] - current_head);
            current_head = sorted[i];
            (*order_count)++;
        }
        // Go to 0 if there were requests in this direction
        if (split > 0) {
            total_seek += abs(current_head - 0);
            current_head = 0;
        }
        // Then serve requests from 0 going up
        for (int i = split; i < sched->request_count; i++) {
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
