#!/usr/bin/env python3
"""
Reference answer for: Basic Implementation Question 5: I/O Request Queue
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_IMPLEMENTATION = '''
#define MAX_ALL_REQUESTS 100

void queue_init(struct io_request_queue *q, int max_size) {
    q->max_size = max_size;
    q->requests = (struct io_request **)malloc(max_size * sizeof(struct io_request *));
    q->all_requests = (struct io_request **)malloc(MAX_ALL_REQUESTS * sizeof(struct io_request *));
    q->head = 0;
    q->tail = 0;
    q->count = 0;
    q->all_count = 0;
}

void queue_destroy(struct io_request_queue *q) {
    free(q->requests);
    free(q->all_requests);
}

int queue_submit(struct io_request_queue *q, struct io_request *req) {
    if (q->count >= q->max_size) {
        return -1;
    }
    req->status = REQ_STATUS_PENDING;
    q->requests[q->tail] = req;
    q->tail = (q->tail + 1) % q->max_size;
    q->count++;

    /* Track in all_requests for status lookup */
    if (q->all_count < MAX_ALL_REQUESTS) {
        q->all_requests[q->all_count++] = req;
    }
    return 0;
}

struct io_request *queue_get_next(struct io_request_queue *q) {
    if (q->count == 0) {
        return NULL;
    }
    struct io_request *req = q->requests[q->head];
    q->head = (q->head + 1) % q->max_size;
    q->count--;
    req->status = REQ_STATUS_IN_PROGRESS;
    return req;
}

int queue_complete(struct io_request_queue *q, uint32_t request_id, bool success) {
    for (int i = 0; i < q->all_count; i++) {
        if (q->all_requests[i]->request_id == request_id) {
            q->all_requests[i]->status = success ? REQ_STATUS_COMPLETED : REQ_STATUS_ERROR;
            return 0;
        }
    }
    return -1;
}

int queue_get_status(struct io_request_queue *q, uint32_t request_id) {
    for (int i = 0; i < q->all_count; i++) {
        if (q->all_requests[i]->request_id == request_id) {
            return q->all_requests[i]->status;
        }
    }
    return -1;
}

int queue_pending_count(struct io_request_queue *q) {
    return q->count;
}

int queue_cancel(struct io_request_queue *q, uint32_t request_id) {
    /* Find in pending queue */
    for (int i = 0; i < q->count; i++) {
        int idx = (q->head + i) % q->max_size;
        if (q->requests[idx]->request_id == request_id) {
            if (q->requests[idx]->status != REQ_STATUS_PENDING) {
                return -1;  /* Cannot cancel non-pending */
            }
            q->requests[idx]->status = REQ_STATUS_CANCELLED;
            /* Remove from queue by shifting */
            for (int j = i; j < q->count - 1; j++) {
                int curr = (q->head + j) % q->max_size;
                int next = (q->head + j + 1) % q->max_size;
                q->requests[curr] = q->requests[next];
            }
            q->count--;
            q->tail = (q->tail - 1 + q->max_size) % q->max_size;
            return 0;
        }
    }
    return -1;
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
