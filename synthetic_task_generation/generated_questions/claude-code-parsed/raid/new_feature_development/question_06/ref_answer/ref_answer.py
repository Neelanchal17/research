#!/usr/bin/env python3
"""
Reference answer for: RAID I/O Priority Scheduling
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_IMPLEMENTATION = '''
void sched_init(PriorityScheduler *sched) {
    memset(sched, 0, sizeof(PriorityScheduler));
    sched->queue_size = 0;
    sched->next_id = 1;
    sched->completed_count = 0;
    sched->total_submitted = 0;
}

int sched_submit(PriorityScheduler *sched, IOType type, int stripe,
                 int disk, IOPriority prio, uint8_t *data) {
    if (sched->queue_size >= MAX_REQUESTS) {
        return -1;
    }

    int idx = sched->queue_size++;
    sched->queue[idx].id = sched->next_id++;
    sched->queue[idx].type = type;
    sched->queue[idx].stripe = stripe;
    sched->queue[idx].disk = disk;
    sched->queue[idx].priority = prio;
    sched->queue[idx].age = 0;
    sched->queue[idx].completed = false;

    if (data != NULL) {
        memcpy(sched->queue[idx].data, data, BLOCK_SIZE);
    }

    sched->total_submitted++;
    return sched->queue[idx].id;
}

static int effective_priority(IORequest *req) {
    /* Lower number = higher priority */
    /* Age reduces effective priority (makes it higher priority) */
    int eff = req->priority - (req->age / 3);
    if (eff < 0) eff = 0;
    return eff;
}

IORequest* sched_next(PriorityScheduler *sched) {
    int best = -1;
    int best_prio = 999;

    for (int i = 0; i < sched->queue_size; i++) {
        if (!sched->queue[i].completed) {
            int prio = effective_priority(&sched->queue[i]);
            if (prio < best_prio) {
                best_prio = prio;
                best = i;
            }
        }
    }

    if (best < 0) return NULL;
    return &sched->queue[best];
}

int sched_complete(PriorityScheduler *sched, int request_id) {
    for (int i = 0; i < sched->queue_size; i++) {
        if (sched->queue[i].id == request_id) {
            sched->queue[i].completed = true;
            sched->completed_count++;

            /* Remove from queue */
            for (int j = i; j < sched->queue_size - 1; j++) {
                sched->queue[j] = sched->queue[j + 1];
            }
            sched->queue_size--;
            return 0;
        }
    }
    return -1;
}

void sched_age_requests(PriorityScheduler *sched) {
    for (int i = 0; i < sched->queue_size; i++) {
        if (!sched->queue[i].completed) {
            sched->queue[i].age++;
        }
    }
}

int sched_queue_depth(PriorityScheduler *sched, IOPriority prio) {
    int count = 0;
    for (int i = 0; i < sched->queue_size; i++) {
        if (!sched->queue[i].completed &&
            sched->queue[i].priority == prio) {
            count++;
        }
    }
    return count;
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
