#!/usr/bin/env python3
"""
Reference answer for: Performance Optimization Question 2: Interrupt Coalescing
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure


REFERENCE_IMPLEMENTATION = '''
void coalescer_init(struct adaptive_coalescer *c, uint32_t target_latency, uint32_t max_batch) {
    c->target_latency_us = target_latency;
    c->max_batch_size = max_batch;
    c->current_batch_size = 0;
    c->batch_start_time = 0;
    c->total_events = 0;
    c->total_interrupts = 0;
    c->total_latency_us = 0;
}

bool coalescer_event_arrived(struct adaptive_coalescer *c, uint64_t timestamp_us) {
    c->total_events++;

    /* If batch is empty, start new batch */
    if (c->current_batch_size == 0) {
        c->batch_start_time = timestamp_us;
    }
    c->current_batch_size++;

    uint64_t batch_latency = timestamp_us - c->batch_start_time;

    /* Fire interrupt if batch full */
    if (c->current_batch_size >= c->max_batch_size) {
        c->total_interrupts++;
        c->total_latency_us += batch_latency / 2;
        c->current_batch_size = 0;
        return true;
    }

    /* Check if we've already exceeded target latency - if so, fire immediately */
    if (batch_latency >= c->target_latency_us) {
        /* This is a late event, fire immediately with 0 added latency for this event */
        c->total_interrupts++;
        c->total_latency_us += 0;  /* This event fires immediately */
        c->current_batch_size = 0;
        return true;
    }

    return false;
}

double coalescer_get_interrupt_rate(struct adaptive_coalescer *c) {
    if (c->total_events == 0) return 1.0;
    return (double)c->total_interrupts / c->total_events;
}

double coalescer_get_avg_latency(struct adaptive_coalescer *c) {
    if (c->total_interrupts == 0) return 0.0;
    return (double)c->total_latency_us / c->total_interrupts;
}

double coalescer_get_avg_batch_size(struct adaptive_coalescer *c) {
    if (c->total_interrupts == 0) return 1.0;
    return (double)c->total_events / c->total_interrupts;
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
