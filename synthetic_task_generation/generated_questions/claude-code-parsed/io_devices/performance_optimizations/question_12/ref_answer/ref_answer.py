#!/usr/bin/env python3
"""
Reference answer for: Performance Optimization Question 12: Lock-Free I/O Completion Queue
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure


REFERENCE_IMPLEMENTATION = '''
void lfq_init(struct lockfree_queue *q, int size, struct completion_entry *buffer) {
    q->size = size;
    q->mask = size - 1;  /* Assumes size is power of 2 */
    q->buffer = buffer;
    atomic_store(&q->head, 0);
    atomic_store(&q->tail, 0);
    atomic_store(&q->contention_count, 0);
    atomic_store(&q->push_count, 0);
    atomic_store(&q->pop_count, 0);
}

bool lfq_push(struct lockfree_queue *q, struct completion_entry *entry) {
    int tail = atomic_load(&q->tail);
    int next_tail = (tail + 1) & q->mask;

    /* Check if full */
    if (next_tail == atomic_load(&q->head)) {
        return false;
    }

    /* Copy entry to buffer */
    q->buffer[tail] = *entry;

    /* Try to advance tail */
    if (atomic_compare_exchange_strong(&q->tail, &tail, next_tail)) {
        atomic_fetch_add(&q->push_count, 1);
        return true;
    }

    /* CAS failed - contention */
    atomic_fetch_add(&q->contention_count, 1);
    return false;
}

bool lfq_pop(struct lockfree_queue *q, struct completion_entry *entry) {
    int head = atomic_load(&q->head);

    /* Check if empty */
    if (head == atomic_load(&q->tail)) {
        return false;
    }

    /* Copy from buffer */
    *entry = q->buffer[head];

    /* Advance head */
    int next_head = (head + 1) & q->mask;
    atomic_store(&q->head, next_head);
    atomic_fetch_add(&q->pop_count, 1);

    return true;
}

int lfq_batch_pop(struct lockfree_queue *q, struct completion_entry *entries, int max_count) {
    int count = 0;
    while (count < max_count) {
        if (!lfq_pop(q, &entries[count])) {
            break;
        }
        count++;
    }
    return count;
}

bool lfq_is_empty(struct lockfree_queue *q) {
    return atomic_load(&q->head) == atomic_load(&q->tail);
}

uint64_t lfq_get_contention_count(struct lockfree_queue *q) {
    return atomic_load(&q->contention_count);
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
