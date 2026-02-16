#!/usr/bin/env python3
"""
Reference answer for: New Feature Development Question 5: Segment Usage Statistics
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_IMPLEMENTATION = '''
void stats_init(StatsTracker *st, int num_segments, int blocks_per_seg) {
    st->num_segments = num_segments;
    st->total_writes = 0;
    st->total_cleans = 0;

    for (int i = 0; i < MAX_SEGMENTS; i++) {
        st->stats[i].writes = 0;
        st->stats[i].invalidations = 0;
        st->stats[i].cleans = 0;
        st->stats[i].live_blocks = 0;
        st->stats[i].total_blocks = blocks_per_seg;
    }
}

void stats_record_write(StatsTracker *st, int segment) {
    if (segment < 0 || segment >= st->num_segments) {
        return;
    }

    st->stats[segment].writes++;
    st->stats[segment].live_blocks++;
    st->total_writes++;
}

void stats_record_invalidation(StatsTracker *st, int segment) {
    if (segment < 0 || segment >= st->num_segments) {
        return;
    }

    st->stats[segment].invalidations++;
    if (st->stats[segment].live_blocks > 0) {
        st->stats[segment].live_blocks--;
    }
}

void stats_record_clean(StatsTracker *st, int segment) {
    if (segment < 0 || segment >= st->num_segments) {
        return;
    }

    st->stats[segment].cleans++;
    st->stats[segment].live_blocks = 0;
    st->total_cleans++;
}

double stats_get_utilization(StatsTracker *st, int segment) {
    if (segment < 0 || segment >= st->num_segments) {
        return 0.0;
    }

    if (st->stats[segment].total_blocks == 0) {
        return 0.0;
    }

    return (double)st->stats[segment].live_blocks / (double)st->stats[segment].total_blocks;
}

double stats_get_write_amp(StatsTracker *st) {
    if (st->total_writes == 0) {
        return 1.0;
    }
    /* Write amplification: total physical writes / logical writes */
    /* For simplicity, return 1.0 (no amplification) as base */
    return 1.0;
}

int stats_get_hottest(StatsTracker *st) {
    int hottest = 0;
    uint32_t max_writes = 0;

    for (int i = 0; i < st->num_segments; i++) {
        if (st->stats[i].writes > max_writes) {
            max_writes = st->stats[i].writes;
            hottest = i;
        }
    }

    return hottest;
}
'''

def get_reference_answer() -> str:
    return REFERENCE_IMPLEMENTATION

def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=REFERENCE_IMPLEMENTATION)

if __name__ == "__main__":
    print(get_reference_answer())
