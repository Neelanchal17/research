#!/usr/bin/env python3
"""
Reference answer for: Basic Implementation Question 20: Interrupt Coalescing Timer
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_IMPLEMENTATION = '''
void coalesce_init(struct interrupt_coalescer *ic, int max_events, uint64_t max_delay_ms) {
    ic->max_events = max_events;
    ic->max_delay_ms = max_delay_ms;
    ic->pending_count = 0;
    ic->first_event_time = 0;
    ic->has_pending = false;
    ic->interrupt_count = 0;
}

bool coalesce_record_event(struct interrupt_coalescer *ic, uint64_t timestamp_ms) {
    if (!ic->has_pending) {
        ic->first_event_time = timestamp_ms;
        ic->has_pending = true;
    }
    ic->pending_count++;

    if (ic->pending_count >= ic->max_events) {
        ic->interrupt_count++;
        return true;
    }
    return false;
}

bool coalesce_check_timer(struct interrupt_coalescer *ic, uint64_t current_time_ms) {
    if (!ic->has_pending || ic->pending_count == 0) {
        return false;
    }
    if (current_time_ms >= ic->first_event_time + ic->max_delay_ms) {
        ic->interrupt_count++;
        return true;
    }
    return false;
}

int coalesce_get_pending_count(struct interrupt_coalescer *ic) {
    return ic->pending_count;
}

void coalesce_reset(struct interrupt_coalescer *ic) {
    ic->pending_count = 0;
    ic->has_pending = false;
    ic->first_event_time = 0;
}

int coalesce_get_interrupt_count(struct interrupt_coalescer *ic) {
    return ic->interrupt_count;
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
