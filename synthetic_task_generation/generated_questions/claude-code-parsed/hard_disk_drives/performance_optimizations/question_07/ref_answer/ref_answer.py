#!/usr/bin/env python3
"""
Reference answer for: Multi-Queue I/O Scheduler
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure


REFERENCE_IMPLEMENTATION = '''
static struct priority_queue *find_queue(struct multi_queue_scheduler *sched, const char *name) {
    for (int i = 0; i < sched->queue_count; i++) {
        if (strcmp(sched->queues[i].name, name) == 0) {
            return &sched->queues[i];
        }
    }
    return NULL;
}

void mq_init(struct multi_queue_scheduler *sched, const char *names[], const int weights[], const int max_latencies[], int num_queues) {
    memset(sched, 0, sizeof(struct multi_queue_scheduler));
    sched->queue_count = num_queues;
    sched->current_time = 0;
    sched->request_counter = 0;

    for (int i = 0; i < num_queues && i < MAX_QUEUES; i++) {
        strncpy(sched->queues[i].name, names[i], 31);
        sched->queues[i].name[31] = '\\0';
        sched->queues[i].weight = weights[i];
        sched->queues[i].max_latency_ms = max_latencies[i];
        sched->queues[i].request_count = 0;
        sched->queues[i].requests_served = 0;
        sched->queues[i].total_latency = 0;
        sched->queues[i].deadline_misses = 0;
    }
}

void mq_add_request(struct multi_queue_scheduler *sched, int track, const char *queue_name) {
    struct priority_queue *pq = find_queue(sched, queue_name);
    if (pq == NULL || pq->request_count >= MAX_REQUESTS) return;

    int idx = pq->request_count++;
    pq->requests[idx].track = track;
    pq->requests[idx].arrival_time = sched->current_time;
    pq->requests[idx].id = ++sched->request_counter;
}

int mq_get_next_request(struct multi_queue_scheduler *sched, int current_track, char *out_queue_name) {
    /* Sort queues by weight (descending) and find first non-empty */
    int best_queue = -1;
    int best_weight = -1;

    for (int i = 0; i < sched->queue_count; i++) {
        if (sched->queues[i].request_count > 0 && sched->queues[i].weight > best_weight) {
            best_weight = sched->queues[i].weight;
            best_queue = i;
        }
    }

    if (best_queue < 0) {
        if (out_queue_name) out_queue_name[0] = '\\0';
        return -1;
    }

    struct priority_queue *pq = &sched->queues[best_queue];

    /* Find closest track (SSTF within queue) */
    int best_idx = 0;
    int best_dist = abs(pq->requests[0].track - current_track);
    for (int i = 1; i < pq->request_count; i++) {
        int dist = abs(pq->requests[i].track - current_track);
        if (dist < best_dist) {
            best_dist = dist;
            best_idx = i;
        }
    }

    struct io_request req = pq->requests[best_idx];

    /* Remove from queue */
    for (int i = best_idx; i < pq->request_count - 1; i++) {
        pq->requests[i] = pq->requests[i + 1];
    }
    pq->request_count--;

    /* Update stats */
    int latency = sched->current_time - req.arrival_time;
    pq->requests_served++;
    pq->total_latency += latency;
    if (latency > pq->max_latency_ms) {
        pq->deadline_misses++;
    }

    sched->current_time++;

    if (out_queue_name) {
        strcpy(out_queue_name, pq->name);
    }

    return req.track;
}

int mq_get_requests_served(struct multi_queue_scheduler *sched, const char *queue_name) {
    struct priority_queue *pq = find_queue(sched, queue_name);
    if (pq == NULL) return 0;
    return pq->requests_served;
}

double mq_get_avg_latency(struct multi_queue_scheduler *sched, const char *queue_name) {
    struct priority_queue *pq = find_queue(sched, queue_name);
    if (pq == NULL || pq->requests_served == 0) return 0.0;
    return (double)pq->total_latency / pq->requests_served;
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
