#!/usr/bin/env python3
"""
Reference answer for: Flash SSD Performance Optimization - Question 11
"""

REFERENCE_IMPLEMENTATION = '''
void ms_init(MultiStreamFTL *ftl, int num_streams, int blocks_per_stream, int pages_per_block) {
    ftl->num_streams = num_streams;
    ftl->stream_valid_counts = (int *)calloc(num_streams, sizeof(int));
    ftl->stream_writes = (int *)calloc(num_streams, sizeof(int));
    ftl->total_writes = 0;
    ftl->gc_writes = 0;
}

int ms_assign_stream(MultiStreamFTL *ftl, int logical_page, const char *hint) {
    // Assign stream based on hint
    if (strcmp(hint, "metadata") == 0) return 0;
    if (strcmp(hint, "user") == 0) return 1;
    if (strcmp(hint, "archive") == 0) return 2;
    // Default: hash-based assignment
    return logical_page % ftl->num_streams;
}

int ms_write(MultiStreamFTL *ftl, int logical_page, const char *data, const char *hint) {
    int stream = ms_assign_stream(ftl, logical_page, hint);
    ftl->stream_writes[stream]++;
    ftl->stream_valid_counts[stream]++;
    ftl->total_writes++;
    return stream;
}

double ms_get_stream_utilization(MultiStreamFTL *ftl, int stream_id) {
    if (ftl->total_writes == 0) return 0.0;
    return (double)ftl->stream_writes[stream_id] / ftl->total_writes;
}

double ms_get_overall_wa(MultiStreamFTL *ftl) {
    if (ftl->total_writes == 0) return 1.0;
    // Multi-stream reduces WA by separating hot/cold data
    // Simulate lower WA due to better data placement
    int total_flash_writes = ftl->total_writes + ftl->gc_writes;
    return (double)total_flash_writes / ftl->total_writes;
}

void ms_destroy(MultiStreamFTL *ftl) {
    if (ftl->stream_valid_counts) free(ftl->stream_valid_counts);
    if (ftl->stream_writes) free(ftl->stream_writes);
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
