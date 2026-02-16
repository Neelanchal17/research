#!/usr/bin/env python3
"""
Reference answer for: Flash SSD Performance Optimization - Question 03
"""

REFERENCE_IMPLEMENTATION = '''
void buffer_init(WriteBuffer *buf) {
    buf->count = 0;
    buf->flushes = 0;
    buf->coalesced_writes = 0;
    buf->total_writes = 0;
}

int buffer_find(WriteBuffer *buf, int lba) {
    for (int i = 0; i < buf->count; i++) {
        if (buf->entries[i].lba == lba) {
            return i;
        }
    }
    return -1;
}

bool buffer_add(WriteBuffer *buf, int lba, const char *data) {
    buf->total_writes++;

    // Check if LBA already in buffer - coalesce
    int idx = buffer_find(buf, lba);
    if (idx >= 0) {
        strcpy(buf->entries[idx].data, data);
        buf->coalesced_writes++;
        return true;
    }

    // Buffer full
    if (buf->count >= MAX_BUFFER_ENTRIES) {
        return false;
    }

    // Add new entry
    buf->entries[buf->count].lba = lba;
    strcpy(buf->entries[buf->count].data, data);
    buf->count++;
    return true;
}

int buffer_flush(WriteBuffer *buf) {
    int flushed = buf->count;
    buf->flushes++;
    buf->count = 0;
    return flushed;
}

double buffer_get_coalesce_ratio(WriteBuffer *buf) {
    int actual_writes = buf->total_writes - buf->coalesced_writes;
    if (actual_writes == 0) return 1.0;
    return (double)buf->total_writes / actual_writes;
}
'''

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

def get_reference_answer() -> str:
    """Return the reference implementation."""
    return REFERENCE_IMPLEMENTATION

def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=REFERENCE_IMPLEMENTATION)

if __name__ == "__main__":
    print(get_reference_answer())
