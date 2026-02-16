#!/usr/bin/env python3
"""
Reference answer for: Journal Placement Optimizer
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure


REFERENCE_IMPLEMENTATION = '''
void jp_init(JournalPlacement *jp, uint64_t journal_size_mb) {
    memset(jp, 0, sizeof(JournalPlacement));
    jp->journal_size_blocks = journal_size_mb * 256;  // 4KB blocks
}

void jp_add_zone(JournalPlacement *jp, uint64_t start, uint64_t end, ZoneType type) {
    if (jp->zone_count >= MAX_ZONES) return;
    DiskZone *z = &jp->zones[jp->zone_count++];
    z->start_lba = start;
    z->end_lba = end;
    z->type = type;
    switch (type) {
        case ZONE_OUTER: z->bandwidth_mbps = 150.0; break;
        case ZONE_MIDDLE: z->bandwidth_mbps = 120.0; break;
        case ZONE_INNER: z->bandwidth_mbps = 100.0; break;
    }
}

void jp_select_location(JournalPlacement *jp) {
    // Find outer zone (highest bandwidth)
    int best_zone = 0;
    double best_bw = 0;
    for (int i = 0; i < jp->zone_count; i++) {
        if (jp->zones[i].bandwidth_mbps > best_bw) {
            best_bw = jp->zones[i].bandwidth_mbps;
            best_zone = i;
        }
    }
    jp->journal_start = jp->zones[best_zone].start_lba;
    jp->journal_end = jp->journal_start + jp->journal_size_blocks;
}
'''

def get_reference_answer() -> str:
    return REFERENCE_IMPLEMENTATION


def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=get_reference_answer())

if __name__ == "__main__":
    print(get_reference_answer())
