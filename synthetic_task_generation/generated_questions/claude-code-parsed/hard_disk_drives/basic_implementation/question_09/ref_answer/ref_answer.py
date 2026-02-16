#!/usr/bin/env python3
"""
Reference answer for: LOOK Disk Scheduler Implementation
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_IMPLEMENTATION = '''
int compare_int(const void* a, const void* b) {
    return (*(int*)a - *(int*)b);
}

void look_init(LOOKScheduler* sched, int initial_head, int direction) {
    sched->head_position = initial_head;
    sched->direction = direction;
    sched->request_count = 0;
}

void look_add_request(LOOKScheduler* sched, int track) {
    if (sched->request_count < MAX_REQUESTS) {
        sched->requests[sched->request_count] = track;
        sched->request_count++;
    }
}

int look_process_all(LOOKScheduler* sched, int* order_list, int* order_count) {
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

    if (sched->direction == DIRECTION_UP) {
        // First serve all requests from head upward (no going to max_track)
        for (int i = split; i < sched->request_count; i++) {
            order_list[*order_count] = sorted[i];
            total_seek += abs(sorted[i] - current_head);
            current_head = sorted[i];
            (*order_count)++;
        }
        // Then serve requests going down (no going to 0)
        for (int i = split - 1; i >= 0; i--) {
            order_list[*order_count] = sorted[i];
            total_seek += abs(sorted[i] - current_head);
            current_head = sorted[i];
            (*order_count)++;
        }
    } else {
        // First serve all requests from head downward
        for (int i = split - 1; i >= 0; i--) {
            order_list[*order_count] = sorted[i];
            total_seek += abs(sorted[i] - current_head);
            current_head = sorted[i];
            (*order_count)++;
        }
        // Then serve requests going up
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
