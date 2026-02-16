#!/usr/bin/env python3
"""
Reference answer for: Flash SSD Performance Optimization - Question 04
"""

REFERENCE_IMPLEMENTATION = '''
void channel_init(ChannelManager *cm, int num_channels, int pages_per_channel) {
    cm->num_channels = num_channels;
    cm->pages_per_channel = pages_per_channel;
    cm->channel_io_count = (int *)calloc(num_channels, sizeof(int));
    cm->total_ios = 0;
}

int channel_get_for_page(ChannelManager *cm, int page_num) {
    // Round-robin striping across channels
    return page_num % cm->num_channels;
}

void channel_record_io(ChannelManager *cm, int channel) {
    cm->channel_io_count[channel]++;
    cm->total_ios++;
}

double channel_get_utilization(ChannelManager *cm) {
    if (cm->total_ios == 0) return 0.0;

    // Count channels with at least one IO
    int active_channels = 0;
    for (int i = 0; i < cm->num_channels; i++) {
        if (cm->channel_io_count[i] > 0) {
            active_channels++;
        }
    }
    return (double)active_channels / cm->num_channels;
}

int channel_find_least_busy(ChannelManager *cm) {
    int min_idx = 0;
    int min_count = cm->channel_io_count[0];
    for (int i = 1; i < cm->num_channels; i++) {
        if (cm->channel_io_count[i] < min_count) {
            min_count = cm->channel_io_count[i];
            min_idx = i;
        }
    }
    return min_idx;
}

void channel_destroy(ChannelManager *cm) {
    if (cm->channel_io_count) free(cm->channel_io_count);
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
