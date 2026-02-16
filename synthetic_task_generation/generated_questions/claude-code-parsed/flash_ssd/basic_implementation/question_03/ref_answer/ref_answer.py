#!/usr/bin/env python3
"""
Reference answer for: Flash SSD Basic Implementation - Question 03
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_IMPLEMENTATION = '''
void wa_tracker_init(WriteAmplificationTracker *tracker) {
    tracker->host_writes = 0;
    tracker->gc_writes = 0;
    tracker->flash_writes = 0;
}

void wa_tracker_record_host_write(WriteAmplificationTracker *tracker, int num_pages) {
    tracker->host_writes += num_pages;
}

void wa_tracker_record_gc_write(WriteAmplificationTracker *tracker, int num_pages) {
    tracker->gc_writes += num_pages;
}

void wa_tracker_record_flash_write(WriteAmplificationTracker *tracker, int num_pages) {
    tracker->flash_writes += num_pages;
}

double wa_tracker_get_write_amplification(WriteAmplificationTracker *tracker) {
    if (tracker->host_writes == 0) {
        return 0.0;
    }
    return (double)tracker->flash_writes / (double)tracker->host_writes;
}

double wa_tracker_get_gc_overhead(WriteAmplificationTracker *tracker) {
    if (tracker->host_writes == 0) {
        return 0.0;
    }
    return (double)tracker->gc_writes / (double)tracker->host_writes;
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
