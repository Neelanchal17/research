#!/usr/bin/env python3
"""
Reference answer for: Performance Optimization Question 10: I/O Priority Queue with Deadline Scheduling
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure


REFERENCE_IMPLEMENTATION = '''
void deadline_init(struct deadline_scheduler *s) {
    memset(s, 0, sizeof(*s));
    s->request_count = 0;
    s->heap_size = 0;
    s->completed_count = 0;
    s->deadline_misses = 0;
    for (int i = 0; i < SLACK_BUCKETS; i++) {
        s->slack_histogram[i] = 0;
    }
}

static void heap_swap(struct deadline_scheduler *s, int i, int j) {
    int tmp = s->heap[i];
    s->heap[i] = s->heap[j];
    s->heap[j] = tmp;
}

static void heap_bubble_up(struct deadline_scheduler *s, int idx) {
    while (idx > 0) {
        int parent = (idx - 1) / 2;
        if (s->requests[s->heap[idx]].deadline_us < s->requests[s->heap[parent]].deadline_us) {
            heap_swap(s, idx, parent);
            idx = parent;
        } else {
            break;
        }
    }
}

static void heap_bubble_down(struct deadline_scheduler *s, int idx) {
    while (1) {
        int left = 2 * idx + 1;
        int right = 2 * idx + 2;
        int smallest = idx;

        if (left < s->heap_size &&
            s->requests[s->heap[left]].deadline_us < s->requests[s->heap[smallest]].deadline_us) {
            smallest = left;
        }
        if (right < s->heap_size &&
            s->requests[s->heap[right]].deadline_us < s->requests[s->heap[smallest]].deadline_us) {
            smallest = right;
        }

        if (smallest != idx) {
            heap_swap(s, idx, smallest);
            idx = smallest;
        } else {
            break;
        }
    }
}

int deadline_submit(struct deadline_scheduler *s, int request_id, uint64_t deadline, uint32_t size) {
    if (s->request_count >= MAX_REQUESTS) return -1;

    int idx = s->request_count++;
    s->requests[idx].request_id = request_id;
    s->requests[idx].deadline_us = deadline;
    s->requests[idx].size = size;
    s->requests[idx].submit_time_us = 0;
    s->requests[idx].completed = false;
    s->requests[idx].deadline_met = false;

    s->heap[s->heap_size] = idx;
    heap_bubble_up(s, s->heap_size);
    s->heap_size++;

    return 0;
}

int deadline_get_next(struct deadline_scheduler *s, uint64_t current_time) {
    if (s->heap_size == 0) return -1;

    int idx = s->heap[0];
    s->requests[idx].submit_time_us = current_time;

    /* Remove from heap */
    s->heap[0] = s->heap[--s->heap_size];
    if (s->heap_size > 0) {
        heap_bubble_down(s, 0);
    }

    return s->requests[idx].request_id;
}

void deadline_complete(struct deadline_scheduler *s, int request_id, uint64_t complete_time) {
    for (int i = 0; i < s->request_count; i++) {
        if (s->requests[i].request_id == request_id && !s->requests[i].completed) {
            s->requests[i].completed = true;
            s->requests[i].complete_time_us = complete_time;
            s->completed_count++;

            if (complete_time <= s->requests[i].deadline_us) {
                s->requests[i].deadline_met = true;
                /* Calculate slack and add to histogram */
                int64_t slack = s->requests[i].deadline_us - complete_time;
                int bucket = (slack * SLACK_BUCKETS) / (s->requests[i].deadline_us + 1);
                if (bucket >= SLACK_BUCKETS) bucket = SLACK_BUCKETS - 1;
                if (bucket < 0) bucket = 0;
                s->slack_histogram[bucket]++;
            } else {
                s->deadline_misses++;
                /* Negative slack goes to bucket 0 */
                s->slack_histogram[0]++;
            }
            break;
        }
    }
}

double deadline_get_miss_rate(struct deadline_scheduler *s) {
    if (s->completed_count == 0) return 0.0;
    return (double)s->deadline_misses / s->completed_count;
}

void deadline_get_slack_histogram(struct deadline_scheduler *s, int *histogram) {
    for (int i = 0; i < SLACK_BUCKETS; i++) {
        histogram[i] = s->slack_histogram[i];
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
