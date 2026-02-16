#!/usr/bin/env python3
"""
Reference answer for: Add Request Timeout Handling
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_IMPLEMENTATION = '''
void timeout_init(DiskSchedulerTimeout *sched, float default_timeout_ms) {
    sched->default_timeout_ms = default_timeout_ms;
    sched->next_id = 0;
    sched->current_time = 0;
    sched->total_timeouts = 0;
    sched->cancelled_requests = 0;
    sched->timeout_wait_count = 0;
    for (int i = 0; i < MAX_REQUESTS; i++) {
        sched->requests[i].valid = false;
    }
}

int timeout_submit_io(DiskSchedulerTimeout *sched, int track, float timeout_ms) {
    int req_id = sched->next_id;
    if (req_id >= MAX_REQUESTS) {
        return -1;
    }
    sched->next_id++;

    float timeout = (timeout_ms >= 0) ? timeout_ms : sched->default_timeout_ms;

    sched->requests[req_id].track = track;
    sched->requests[req_id].submit_time = sched->current_time;
    sched->requests[req_id].timeout_ms = timeout;
    sched->requests[req_id].deadline = sched->current_time + timeout;
    sched->requests[req_id].valid = true;

    return req_id;
}

int timeout_check_timeouts(DiskSchedulerTimeout *sched, float current_time_ms, TimeoutInfo *results, int max_results) {
    sched->current_time = current_time_ms;
    int count = 0;

    for (int i = 0; i < sched->next_id && count < max_results; i++) {
        if (sched->requests[i].valid && current_time_ms >= sched->requests[i].deadline) {
            results[count].request_id = i;
            results[count].track = sched->requests[i].track;
            count++;

            /* Track timeout wait time */
            float wait_time = current_time_ms - sched->requests[i].submit_time;
            if (sched->timeout_wait_count < MAX_REQUESTS) {
                sched->timeout_waits[sched->timeout_wait_count++] = wait_time;
            }

            sched->total_timeouts++;
            sched->requests[i].valid = false;
        }
    }

    return count;
}

bool timeout_cancel_request(DiskSchedulerTimeout *sched, int request_id) {
    if (request_id < 0 || request_id >= MAX_REQUESTS) {
        return false;
    }

    if (sched->requests[request_id].valid) {
        sched->requests[request_id].valid = false;
        sched->cancelled_requests++;
        return true;
    }

    return false;
}

TimeoutStats timeout_get_stats(DiskSchedulerTimeout *sched) {
    TimeoutStats stats = {0};

    stats.total_timeouts = sched->total_timeouts;
    stats.cancelled_requests = sched->cancelled_requests;

    if (sched->timeout_wait_count > 0) {
        float sum = 0;
        for (int i = 0; i < sched->timeout_wait_count; i++) {
            sum += sched->timeout_waits[i];
        }
        stats.avg_timeout_wait = sum / sched->timeout_wait_count;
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
