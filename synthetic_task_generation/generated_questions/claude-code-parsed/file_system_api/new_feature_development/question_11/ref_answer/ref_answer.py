#!/usr/bin/env python3
"""
Reference answer for: New Feature Development Question 11: Asynchronous I/O Queue

This file contains the reference implementation that passes all tests.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

def get_reference_answer() -> str:
    """Return the reference answer as C code."""
    return """
/* Find request by ID */
static int find_request(aio_queue_t *q, int req_id) {
    for (int i = 0; i < MAX_REQUESTS; i++) {
        if (q->requests[i].in_use && q->requests[i].id == req_id) {
            return i;
        }
    }
    return -1;
}

/* Find free slot */
static int find_free_slot(aio_queue_t *q) {
    for (int i = 0; i < MAX_REQUESTS; i++) {
        if (!q->requests[i].in_use) {
            return i;
        }
    }
    return -1;
}

/* Initialize AIO queue */
void aio_init(aio_queue_t *q) {
    memset(q, 0, sizeof(aio_queue_t));
    q->next_id = 1;
}

/* Submit async read request. Returns request ID or -1 */
int aio_submit_read(aio_queue_t *q, int fd, size_t offset, size_t length, int priority) {
    int slot = find_free_slot(q);
    if (slot < 0) return -1;

    aio_request_t *req = &q->requests[slot];
    req->id = q->next_id++;
    req->fd = fd;
    req->op = AIO_READ;
    req->offset = offset;
    req->length = length;
    req->status = AIO_PENDING;
    req->priority = priority;
    req->result = 0;
    req->in_use = true;

    q->pending_count++;
    return req->id;
}

/* Submit async write request. Returns request ID or -1 */
int aio_submit_write(aio_queue_t *q, int fd, size_t offset,
                     const void *data, size_t length, int priority) {
    if (length > MAX_DATA) return -1;

    int slot = find_free_slot(q);
    if (slot < 0) return -1;

    aio_request_t *req = &q->requests[slot];
    req->id = q->next_id++;
    req->fd = fd;
    req->op = AIO_WRITE;
    req->offset = offset;
    memcpy(req->data, data, length);
    req->length = length;
    req->status = AIO_PENDING;
    req->priority = priority;
    req->result = 0;
    req->in_use = true;

    q->pending_count++;
    return req->id;
}

/* Get status of request */
aio_status_t aio_get_status(aio_queue_t *q, int req_id) {
    int idx = find_request(q, req_id);
    if (idx < 0) return AIO_ERROR;
    return q->requests[idx].status;
}

/* Wait for request completion. Returns result. */
ssize_t aio_wait(aio_queue_t *q, int req_id) {
    int idx = find_request(q, req_id);
    if (idx < 0) return -1;

    /* Simulate waiting - just process until done */
    while (q->requests[idx].status == AIO_PENDING ||
           q->requests[idx].status == AIO_IN_PROGRESS) {
        aio_process_one(q);
    }

    return q->requests[idx].result;
}

/* Process one pending request (simulate completion) - process highest priority first */
int aio_process_one(aio_queue_t *q) {
    int best_idx = -1;
    int best_priority = 0x7FFFFFFF;

    /* Find highest priority (lowest number) pending request */
    for (int i = 0; i < MAX_REQUESTS; i++) {
        if (q->requests[i].in_use && q->requests[i].status == AIO_PENDING) {
            if (q->requests[i].priority < best_priority) {
                best_priority = q->requests[i].priority;
                best_idx = i;
            }
        }
    }

    if (best_idx < 0) return -1;

    aio_request_t *req = &q->requests[best_idx];

    /* Mark as completed and set result */
    req->status = AIO_COMPLETED;
    req->result = (ssize_t)req->length;  /* Simulate successful transfer */

    q->pending_count--;
    q->completed_count++;

    return req->id;
}

/* Cancel pending request */
int aio_cancel(aio_queue_t *q, int req_id) {
    int idx = find_request(q, req_id);
    if (idx < 0) return -1;

    if (q->requests[idx].status != AIO_PENDING) {
        return -1;  /* Can only cancel pending requests */
    }

    q->requests[idx].in_use = false;
    q->pending_count--;
    return 0;
}

/* Get count of pending requests */
int aio_pending_count(aio_queue_t *q) {
    return q->pending_count;
}
"""



def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=get_reference_answer())

if __name__ == "__main__":
    print(get_reference_answer())
