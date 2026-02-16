#!/usr/bin/env python3
"""
Reference answer for: Basic Implementation Question 18: I/O Scheduler with Priority Queue
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_IMPLEMENTATION = '''
void sched_init(struct priority_scheduler *sched, int num_priorities) {
    sched->num_priorities = (num_priorities > MAX_PRIORITIES) ? MAX_PRIORITIES : num_priorities;
    for (int i = 0; i < MAX_PRIORITIES; i++) {
        sched->queue_sizes[i] = 0;
    }
}

bool sched_submit_request(struct priority_scheduler *sched, int request_id, int priority) {
    if (priority < 0 || priority >= sched->num_priorities) {
        return false;
    }
    if (sched->queue_sizes[priority] >= MAX_REQUESTS_PER_PRIORITY) {
        return false;
    }
    sched->request_queues[priority][sched->queue_sizes[priority]] = request_id;
    sched->queue_sizes[priority]++;
    return true;
}

int sched_get_next_request(struct priority_scheduler *sched) {
    for (int p = 0; p < sched->num_priorities; p++) {
        if (sched->queue_sizes[p] > 0) {
            int request_id = sched->request_queues[p][0];
            /* Shift remaining elements */
            for (int i = 0; i < sched->queue_sizes[p] - 1; i++) {
                sched->request_queues[p][i] = sched->request_queues[p][i + 1];
            }
            sched->queue_sizes[p]--;
            return request_id;
        }
    }
    return -1;
}

bool sched_cancel_request(struct priority_scheduler *sched, int request_id) {
    for (int p = 0; p < sched->num_priorities; p++) {
        for (int i = 0; i < sched->queue_sizes[p]; i++) {
            if (sched->request_queues[p][i] == request_id) {
                /* Shift remaining elements */
                for (int j = i; j < sched->queue_sizes[p] - 1; j++) {
                    sched->request_queues[p][j] = sched->request_queues[p][j + 1];
                }
                sched->queue_sizes[p]--;
                return true;
            }
        }
    }
    return false;
}

int sched_get_pending_count(struct priority_scheduler *sched) {
    int total = 0;
    for (int p = 0; p < sched->num_priorities; p++) {
        total += sched->queue_sizes[p];
    }
    return total;
}

int sched_get_pending_by_priority(struct priority_scheduler *sched, int priority) {
    if (priority < 0 || priority >= sched->num_priorities) {
        return 0;
    }
    return sched->queue_sizes[priority];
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
