#!/usr/bin/env python3
"""
Reference answer for: Performance Optimization Question 6: I/O Scheduler for Mixed Workloads
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure


REFERENCE_IMPLEMENTATION = '''
void scheduler_init(struct mixed_scheduler *s) {
    memset(s, 0, sizeof(*s));
    s->latency_head = s->latency_tail = s->latency_count = 0;
    s->throughput_head = s->throughput_tail = s->throughput_count = 0;
    s->request_count = 0;
    s->completed_count = 0;
    s->current_time_us = 0;
    s->latency_p50_us = s->latency_p99_us = s->latency_max_us = 0;
}

int scheduler_submit(struct mixed_scheduler *s, int request_id, int priority, uint64_t deadline) {
    if (s->request_count >= MAX_REQUESTS) return -1;

    int idx = s->request_count++;
    s->requests[idx].request_id = request_id;
    s->requests[idx].priority = priority;
    s->requests[idx].deadline_us = s->current_time_us + deadline;
    s->requests[idx].submit_time_us = s->current_time_us;
    s->requests[idx].completed = false;

    if (priority == PRIORITY_LATENCY) {
        s->latency_queue[s->latency_tail] = idx;
        s->latency_tail = (s->latency_tail + 1) % MAX_REQUESTS;
        s->latency_count++;
    } else {
        s->throughput_queue[s->throughput_tail] = idx;
        s->throughput_tail = (s->throughput_tail + 1) % MAX_REQUESTS;
        s->throughput_count++;
    }
    return 0;
}

int scheduler_get_next(struct mixed_scheduler *s) {
    /* Latency-sensitive first */
    if (s->latency_count > 0) {
        int idx = s->latency_queue[s->latency_head];
        s->latency_head = (s->latency_head + 1) % MAX_REQUESTS;
        s->latency_count--;
        /* Mark the dispatch time for latency calculation */
        s->requests[idx].submit_time_us = s->current_time_us;
        return s->requests[idx].request_id;
    }
    /* Then throughput */
    if (s->throughput_count > 0) {
        int idx = s->throughput_queue[s->throughput_head];
        s->throughput_head = (s->throughput_head + 1) % MAX_REQUESTS;
        s->throughput_count--;
        return s->requests[idx].request_id;
    }
    return -1;
}

void scheduler_complete(struct mixed_scheduler *s, int request_id) {
    for (int i = 0; i < s->request_count; i++) {
        if (s->requests[i].request_id == request_id && !s->requests[i].completed) {
            s->requests[i].completed = true;
            s->requests[i].complete_time_us = s->current_time_us;
            s->completed_count++;
            break;
        }
    }
}

void scheduler_get_latency_stats(struct mixed_scheduler *s, uint64_t *p50, uint64_t *p99, uint64_t *max) {
    uint64_t latencies[MAX_REQUESTS];
    int count = 0;

    for (int i = 0; i < s->request_count; i++) {
        if (s->requests[i].completed && s->requests[i].priority == PRIORITY_LATENCY) {
            latencies[count++] = s->requests[i].complete_time_us - s->requests[i].submit_time_us;
        }
    }

    if (count == 0) {
        *p50 = *p99 = *max = 0;
        return;
    }

    /* Simple sort */
    for (int i = 0; i < count - 1; i++) {
        for (int j = i + 1; j < count; j++) {
            if (latencies[j] < latencies[i]) {
                uint64_t tmp = latencies[i];
                latencies[i] = latencies[j];
                latencies[j] = tmp;
            }
        }
    }

    *p50 = latencies[count / 2];
    *p99 = latencies[(count * 99) / 100];
    *max = latencies[count - 1];
}

double scheduler_get_throughput(struct mixed_scheduler *s) {
    if (s->current_time_us == 0) return 0.0;
    return (double)s->completed_count / s->current_time_us * 1000000.0;
}
'''

def get_reference_answer() -> str:
    """Return the reference implementation."""
    return REFERENCE_IMPLEMENTATION



def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=get_reference_answer())

if __name__ == "__main__":
    print(get_reference_answer())
