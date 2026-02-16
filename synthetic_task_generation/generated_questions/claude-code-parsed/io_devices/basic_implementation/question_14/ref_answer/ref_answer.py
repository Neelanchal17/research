#!/usr/bin/env python3
"""
Reference answer for: Basic Implementation Question 14: Ring Buffer for I/O Queue
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_IMPLEMENTATION = '''
void queue_init(struct io_queue *q, int capacity) {
    q->buffer = (struct io_request *)malloc(capacity * sizeof(struct io_request));
    q->capacity = capacity;
    q->head = 0;
    q->tail = 0;
    q->count = 0;
}

void queue_destroy(struct io_queue *q) {
    if (q->buffer) {
        free(q->buffer);
        q->buffer = NULL;
    }
}

bool queue_enqueue(struct io_queue *q, int request_id, int operation, int block_num) {
    if (queue_is_full(q)) {
        return false;
    }
    q->buffer[q->tail].request_id = request_id;
    q->buffer[q->tail].operation = operation;
    q->buffer[q->tail].block_num = block_num;
    q->tail = (q->tail + 1) % q->capacity;
    q->count++;
    return true;
}

bool queue_dequeue(struct io_queue *q, struct io_request *out) {
    if (queue_is_empty(q)) {
        return false;
    }
    *out = q->buffer[q->head];
    q->head = (q->head + 1) % q->capacity;
    q->count--;
    return true;
}

bool queue_is_empty(struct io_queue *q) {
    return q->count == 0;
}

bool queue_is_full(struct io_queue *q) {
    return q->count >= q->capacity;
}

int queue_size(struct io_queue *q) {
    return q->count;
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
