#!/usr/bin/env python3
"""
Reference answer for: # Task: Log-Structured Journal

Answer Derivation:
    Implements a log-structured journal that converts random writes to sequential writes.
    Data is appended to segments sequentially, improving write throughput.
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure


REFERENCE_IMPLEMENTATION = '''
void lsj_init(LogStructuredJournal *lsj) {
    memset(lsj, 0, sizeof(LogStructuredJournal));

    // Initialize first segment
    lsj->segments[0].segment_id = 0;
    lsj->segments[0].write_offset = 0;
    lsj->segments[0].data = (uint8_t *)calloc(1, SEGMENT_SIZE);
    lsj->segments[0].sealed = false;

    lsj->segment_count = 1;
    lsj->active_segment = 0;
    lsj->total_written = 0;
    lsj->sequential_writes = 0;
    lsj->random_writes_avoided = 0;
}

uint64_t lsj_append(LogStructuredJournal *lsj, const uint8_t *data, size_t len) {
    Segment *seg = &lsj->segments[lsj->active_segment];

    // Check if need new segment
    if (seg->write_offset + len > SEGMENT_SIZE) {
        lsj_seal_segment(lsj);
        seg = &lsj->segments[lsj->active_segment];
    }

    // Calculate global offset
    uint64_t offset = (uint64_t)lsj->active_segment * SEGMENT_SIZE + seg->write_offset;

    // Append data
    memcpy(seg->data + seg->write_offset, data, len);
    seg->write_offset += len;

    lsj->total_written += len;
    lsj->sequential_writes++;
    lsj->random_writes_avoided++;  // Each append avoids a potential random write

    return offset;
}

bool lsj_seal_segment(LogStructuredJournal *lsj) {
    if (lsj->segment_count >= MAX_SEGMENTS) {
        return false;  // No room for new segments
    }

    // Seal current segment
    lsj->segments[lsj->active_segment].sealed = true;

    // Create new segment
    int new_idx = lsj->segment_count;
    lsj->segments[new_idx].segment_id = new_idx;
    lsj->segments[new_idx].write_offset = 0;
    lsj->segments[new_idx].data = (uint8_t *)calloc(1, SEGMENT_SIZE);
    lsj->segments[new_idx].sealed = false;

    lsj->segment_count++;
    lsj->active_segment = new_idx;

    return true;
}

bool lsj_read(LogStructuredJournal *lsj, uint64_t offset, uint8_t *out, size_t len) {
    int seg_idx = offset / SEGMENT_SIZE;
    size_t seg_offset = offset % SEGMENT_SIZE;

    if (seg_idx >= lsj->segment_count) return false;
    if (seg_offset + len > SEGMENT_SIZE) return false;  // Cross-segment read not supported

    Segment *seg = &lsj->segments[seg_idx];
    if (seg_offset + len > seg->write_offset && !seg->sealed) {
        return false;  // Reading beyond written data
    }

    memcpy(out, seg->data + seg_offset, len);
    return true;
}

void lsj_destroy(LogStructuredJournal *lsj) {
    for (int i = 0; i < lsj->segment_count; i++) {
        free(lsj->segments[i].data);
    }
}
'''

def get_reference_answer() -> str:
    """Return the reference answer."""
    return REFERENCE_IMPLEMENTATION



def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=get_reference_answer())

if __name__ == "__main__":
    print(get_reference_answer())
