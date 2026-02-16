#!/usr/bin/env python3
"""
Reference answer for: Performance Optimization Question 1: Segment Write Throughput
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure


REFERENCE_IMPLEMENTATION = '''
void opt_writer_init(OptimizedWriter *w, uint8_t *disk) {
    w->buffer_offset = 0;
    w->disk = disk;
    w->disk_pos = 0;
    w->segments_written = 0;
    w->total_bytes = 0;
}

bool opt_writer_add(OptimizedWriter *w, const uint8_t *data, size_t len) {
    /* Check if we need to flush first */
    if (w->buffer_offset + len > SEGMENT_SIZE) {
        opt_writer_flush(w);
    }
    
    /* Copy data to buffer */
    memcpy(w->segment_buffer + w->buffer_offset, data, len);
    w->buffer_offset += len;
    w->total_bytes += len;
    
    return true;
}

void opt_writer_flush(OptimizedWriter *w) {
    if (w->buffer_offset == 0) {
        return;  /* Nothing to flush */
    }
    
    /* Write entire buffer to disk in one operation */
    memcpy(w->disk + w->disk_pos, w->segment_buffer, w->buffer_offset);
    w->disk_pos += w->buffer_offset;
    w->segments_written++;
    w->buffer_offset = 0;
}

size_t opt_writer_get_bytes(OptimizedWriter *w) {
    return w->total_bytes;
}

size_t opt_writer_get_flushes(OptimizedWriter *w) {
    return w->segments_written;
}
'''

def get_reference_answer() -> str:
    return REFERENCE_IMPLEMENTATION


def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=get_reference_answer())

if __name__ == "__main__":
    print(get_reference_answer())
