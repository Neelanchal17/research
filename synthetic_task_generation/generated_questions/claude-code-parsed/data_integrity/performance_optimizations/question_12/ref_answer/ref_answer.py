#!/usr/bin/env python3
"""
Reference answer for: Performance Optimizations Question 12: Deferred Scrubbing with Read Verification
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_IMPLEMENTATION = '''
static int hash_extent(uint64_t extent_start) {
    return (int)(extent_start % MAX_TRACKED_EXTENTS);
}

void scrubber_init(IntegratedScrubber *scrub, uint64_t scrub_interval_sec) {
    scrub->scrub_interval_sec = scrub_interval_sec;
    scrub->count = 0;
    for (int i = 0; i < MAX_TRACKED_EXTENTS; i++) {
        scrub->entries[i].valid = false;
    }
}

void scrubber_record_verification(IntegratedScrubber *scrub, uint64_t extent_start, uint64_t extent_len, uint64_t current_time) {
    int idx = hash_extent(extent_start);

    /* Linear probing to find existing or empty slot */
    int start_idx = idx;
    do {
        if (!scrub->entries[idx].valid) {
            /* Empty slot - insert new entry */
            scrub->entries[idx].extent_start = extent_start;
            scrub->entries[idx].extent_len = extent_len;
            scrub->entries[idx].last_verified = current_time;
            scrub->entries[idx].valid = true;
            scrub->count++;
            return;
        }
        if (scrub->entries[idx].extent_start == extent_start) {
            /* Found existing - update timestamp */
            scrub->entries[idx].last_verified = current_time;
            return;
        }
        idx = (idx + 1) % MAX_TRACKED_EXTENTS;
    } while (idx != start_idx);

    /* Table full - overwrite oldest in probed sequence */
    scrub->entries[start_idx].extent_start = extent_start;
    scrub->entries[start_idx].extent_len = extent_len;
    scrub->entries[start_idx].last_verified = current_time;
}

bool scrubber_needs_scrub(IntegratedScrubber *scrub, uint64_t extent_start, uint64_t current_time) {
    int idx = hash_extent(extent_start);
    int start_idx = idx;

    do {
        if (!scrub->entries[idx].valid) {
            /* Not found - needs scrub */
            return true;
        }
        if (scrub->entries[idx].extent_start == extent_start) {
            /* Found - check if recent enough */
            uint64_t age = current_time - scrub->entries[idx].last_verified;
            return age > scrub->scrub_interval_sec;
        }
        idx = (idx + 1) % MAX_TRACKED_EXTENTS;
    } while (idx != start_idx);

    /* Not found after full probe */
    return true;
}

int scrubber_get_tracked_count(IntegratedScrubber *scrub) {
    return scrub->count;
}

void scrubber_clear_old_entries(IntegratedScrubber *scrub, uint64_t current_time) {
    uint64_t threshold = 2 * scrub->scrub_interval_sec;

    for (int i = 0; i < MAX_TRACKED_EXTENTS; i++) {
        if (scrub->entries[i].valid) {
            uint64_t age = current_time - scrub->entries[i].last_verified;
            if (age > threshold) {
                scrub->entries[i].valid = false;
                scrub->count--;
            }
        }
    }
}

double scrubber_get_coverage_ratio(IntegratedScrubber *scrub, uint64_t current_time) {
    if (scrub->count == 0) {
        return 0.0;
    }

    int recent_count = 0;
    for (int i = 0; i < MAX_TRACKED_EXTENTS; i++) {
        if (scrub->entries[i].valid) {
            uint64_t age = current_time - scrub->entries[i].last_verified;
            if (age <= scrub->scrub_interval_sec) {
                recent_count++;
            }
        }
    }

    return (double)recent_count / (double)scrub->count;
}
'''

def get_reference_answer() -> str:
    return REFERENCE_IMPLEMENTATION

def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=REFERENCE_IMPLEMENTATION)

if __name__ == "__main__":
    print(get_reference_answer())
