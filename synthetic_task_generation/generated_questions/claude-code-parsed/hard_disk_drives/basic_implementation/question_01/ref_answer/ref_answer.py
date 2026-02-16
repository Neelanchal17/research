#!/usr/bin/env python3
"""
Reference answer for: FCFS Disk Scheduler Implementation
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_IMPLEMENTATION = '''
void fcfs_init(FCFSScheduler* sched, int initial_head_position) {
    sched->head_position = initial_head_position;
    sched->queue_size = 0;
    sched->queue_front = 0;
}

void fcfs_add_request(FCFSScheduler* sched, int track) {
    if (sched->queue_size < MAX_REQUESTS) {
        sched->queue[sched->queue_size] = track;
        sched->queue_size++;
    }
}

int fcfs_get_next_request(FCFSScheduler* sched) {
    if (sched->queue_front >= sched->queue_size) {
        return -1;
    }
    int next = sched->queue[sched->queue_front];
    sched->queue_front++;
    return next;
}

int fcfs_process_all(FCFSScheduler* sched, int* order_list, int* order_count) {
    int total_seek = 0;
    int current_head = sched->head_position;
    *order_count = 0;

    int track;
    while ((track = fcfs_get_next_request(sched)) != -1) {
        order_list[*order_count] = track;
        (*order_count)++;
        total_seek += abs(track - current_head);
        current_head = track;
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
