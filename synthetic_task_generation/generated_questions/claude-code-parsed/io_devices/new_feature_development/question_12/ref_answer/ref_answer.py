#!/usr/bin/env python3
"""
Reference answer for: New Feature Development Question 12: Add I/O Prioritization Framework
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure


REFERENCE_IMPLEMENTATION = '''
static int get_process_priority(struct priority_manager *pm, int pid) {
    for (int i = 0; i < pm->process_count; i++) {
        if (pm->processes[i].active && pm->processes[i].pid == pid) {
            return pm->processes[i].default_priority;
        }
    }
    return pm->num_levels - 1;  /* Default to lowest priority */
}

void priomgr_init(struct priority_manager *pm, int num_levels) {
    pm->num_levels = num_levels;
    pm->process_count = 0;
    pm->next_request_id = 0;

    for (int i = 0; i < num_levels; i++) {
        pm->queues[i].head = 0;
        pm->queues[i].tail = 0;
        pm->queues[i].count = 0;
        pm->stats[i].submitted = 0;
        pm->stats[i].completed = 0;
        pm->stats[i].total_latency_us = 0;
        pm->weights[i] = 1;
        pm->weight_counters[i] = 0;
    }

    for (int i = 0; i < MAX_PROCESSES; i++) {
        pm->processes[i].active = false;
    }
}

bool priomgr_set_process_priority(struct priority_manager *pm, int pid,
                                  int priority) {
    /* Find existing or create new */
    for (int i = 0; i < pm->process_count; i++) {
        if (pm->processes[i].active && pm->processes[i].pid == pid) {
            pm->processes[i].default_priority = priority;
            return true;
        }
    }

    if (pm->process_count >= MAX_PROCESSES) return false;
    int idx = pm->process_count++;
    pm->processes[idx].pid = pid;
    pm->processes[idx].default_priority = priority;
    pm->processes[idx].active = true;
    return true;
}

int priomgr_submit_io(struct priority_manager *pm, int pid,
                      const char *data, int priority) {
    int prio = (priority >= 0) ? priority : get_process_priority(pm, pid);
    if (prio < 0 || prio >= pm->num_levels) return -1;

    struct priority_queue *q = &pm->queues[prio];
    if (q->count >= MAX_QUEUED_IOS) return -1;

    int rid = pm->next_request_id++;
    int idx = q->tail;
    q->requests[idx].request_id = rid;
    q->requests[idx].pid = pid;
    q->requests[idx].priority = prio;
    strncpy(q->requests[idx].data, data, 63);
    q->requests[idx].data[63] = '\\0';
    q->requests[idx].valid = true;
    q->tail = (q->tail + 1) % MAX_QUEUED_IOS;
    q->count++;

    pm->stats[prio].submitted++;

    return rid;
}

bool priomgr_get_next_io(struct priority_manager *pm,
                         struct io_request *out_request) {
    /* Strict priority: check highest priority first */
    for (int prio = 0; prio < pm->num_levels; prio++) {
        struct priority_queue *q = &pm->queues[prio];
        if (q->count > 0) {
            *out_request = q->requests[q->head];
            q->head = (q->head + 1) % MAX_QUEUED_IOS;
            q->count--;
            return true;
        }
    }
    return false;
}

void priomgr_get_queue_depths(struct priority_manager *pm, int *out_depths) {
    for (int i = 0; i < pm->num_levels; i++) {
        out_depths[i] = pm->queues[i].count;
    }
}

void priomgr_set_priority_weight(struct priority_manager *pm, int priority,
                                 int weight) {
    if (priority >= 0 && priority < pm->num_levels) {
        pm->weights[priority] = weight;
    }
}

void priomgr_get_stats_by_priority(struct priority_manager *pm,
                                   struct priority_stats *out_stats) {
    for (int i = 0; i < pm->num_levels; i++) {
        out_stats[i] = pm->stats[i];
    }
}

void priomgr_complete_io(struct priority_manager *pm, int request_id,
                         uint64_t latency_us) {
    /* Find and update stats - simplified */
    for (int prio = 0; prio < pm->num_levels; prio++) {
        pm->stats[prio].completed++;
        pm->stats[prio].total_latency_us += latency_us;
        return;
    }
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
