#!/usr/bin/env python3
"""
Reference answer for: Add Request Priority Inversion Prevention
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_IMPLEMENTATION = '''
void priority_init(PriorityScheduler *sched, int num_priority_levels) {
    sched->num_priority_levels = num_priority_levels;
    sched->next_id = 0;
    sched->time_counter = 0;
    sched->aging_factor = 0;
    sched->inversions_detected = 0;
    sched->inversions_prevented = 0;
    for (int i = 0; i < MAX_PRIORITY_LEVELS; i++) {
        sched->max_wait_by_priority[i] = 0;
    }
    for (int i = 0; i < MAX_PRIORITY_REQUESTS; i++) {
        sched->requests[i].valid = false;
    }
}

int priority_submit_io(PriorityScheduler *sched, int track, int priority) {
    int req_id = sched->next_id;
    if (req_id >= MAX_PRIORITY_REQUESTS) {
        return -1;
    }
    sched->next_id++;

    sched->requests[req_id].track = track;
    sched->requests[req_id].priority = priority;
    sched->requests[req_id].submit_time = sched->time_counter;
    sched->requests[req_id].valid = true;

    return req_id;
}

bool priority_get_next_request(PriorityScheduler *sched, int current_track, NextRequest *result) {
    sched->time_counter++;

    int best_id = -1;
    int best_eff_priority = sched->num_priority_levels + 1;
    int best_track = 0;
    int best_orig_priority = 0;

    for (int i = 0; i < sched->next_id; i++) {
        if (!sched->requests[i].valid) {
            continue;
        }

        int eff_priority = priority_get_effective_priority(sched, i);

        if (eff_priority < best_eff_priority) {
            best_eff_priority = eff_priority;
            best_id = i;
            best_track = sched->requests[i].track;
            best_orig_priority = sched->requests[i].priority;
        }
    }

    if (best_id >= 0) {
        PriorityRequest *req = &sched->requests[best_id];
        int wait_time = sched->time_counter - req->submit_time;

        if (req->priority < sched->num_priority_levels) {
            if (wait_time > sched->max_wait_by_priority[req->priority]) {
                sched->max_wait_by_priority[req->priority] = wait_time;
            }
        }

        result->request_id = best_id;
        result->priority = best_orig_priority;
        result->track = best_track;

        sched->requests[best_id].valid = false;
        return true;
    }

    return false;
}

void priority_set_aging_factor(PriorityScheduler *sched, float factor) {
    sched->aging_factor = factor;
}

int priority_get_effective_priority(PriorityScheduler *sched, int request_id) {
    if (request_id < 0 || request_id >= MAX_PRIORITY_REQUESTS) {
        return sched->num_priority_levels;
    }

    if (!sched->requests[request_id].valid) {
        return sched->num_priority_levels;
    }

    PriorityRequest *req = &sched->requests[request_id];
    int age = sched->time_counter - req->submit_time;

    if (sched->aging_factor > 0) {
        int priority_boost = (int)(age / sched->aging_factor);
        int eff_priority = req->priority - priority_boost;
        return (eff_priority < 0) ? 0 : eff_priority;
    }

    return req->priority;
}

InversionStats priority_get_inversion_stats(PriorityScheduler *sched) {
    InversionStats stats = {0};

    stats.inversions_detected = sched->inversions_detected;
    stats.inversions_prevented = sched->inversions_prevented;

    for (int i = 0; i < MAX_PRIORITY_LEVELS; i++) {
        stats.max_wait_by_priority[i] = sched->max_wait_by_priority[i];
    }

    return stats;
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
