#!/usr/bin/env python3
"""
Reference answer for: Disk Request Queue with Priority
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_IMPLEMENTATION = '''
void prio_queue_init(PriorityDiskQueue* q) {
    q->count = 0;
    q->next_order = 0;
}

void prio_queue_add_request(PriorityDiskQueue* q, int track, int priority) {
    if (q->count < MAX_REQUESTS) {
        q->requests[q->count].track = track;
        q->requests[q->count].priority = priority;
        q->requests[q->count].order = q->next_order++;
        q->count++;
    }
}

static int find_highest_priority_idx(PriorityDiskQueue* q) {
    if (q->count == 0) return -1;

    int best_idx = 0;
    for (int i = 1; i < q->count; i++) {
        // Lower priority number = higher priority
        if (q->requests[i].priority < q->requests[best_idx].priority) {
            best_idx = i;
        } else if (q->requests[i].priority == q->requests[best_idx].priority) {
            // Same priority, use FCFS (lower order number first)
            if (q->requests[i].order < q->requests[best_idx].order) {
                best_idx = i;
            }
        }
    }
    return best_idx;
}

int prio_queue_get_next_request(PriorityDiskQueue* q, int* track, int* priority) {
    int idx = find_highest_priority_idx(q);
    if (idx == -1) return -1;

    *track = q->requests[idx].track;
    *priority = q->requests[idx].priority;

    // Remove the request by shifting
    for (int i = idx; i < q->count - 1; i++) {
        q->requests[i] = q->requests[i + 1];
    }
    q->count--;

    return 0;
}

int prio_queue_peek(PriorityDiskQueue* q, int* track, int* priority) {
    int idx = find_highest_priority_idx(q);
    if (idx == -1) return -1;

    *track = q->requests[idx].track;
    *priority = q->requests[idx].priority;
    return 0;
}

int prio_queue_size(PriorityDiskQueue* q) {
    return q->count;
}

bool prio_queue_is_empty(PriorityDiskQueue* q) {
    return q->count == 0;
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
