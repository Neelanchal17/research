#!/usr/bin/env python3
"""
Reference answer for: Request Merging and Splitting
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_IMPLEMENTATION = '''
void reqmgr_init(DiskRequestManager *mgr, int max_request_size, int min_merge_gap) {
    memset(mgr, 0, sizeof(DiskRequestManager));
    mgr->max_request_size = max_request_size;
    mgr->min_merge_gap = min_merge_gap;
    mgr->next_id = 0;
}

static int count_pending(DiskRequestManager *mgr) {
    int count = 0;
    for (int i = 0; i < MAX_REQUESTS; i++) {
        if (mgr->requests[i].active) {
            count++;
        }
    }
    return count;
}

static int find_free_slot(DiskRequestManager *mgr) {
    for (int i = 0; i < MAX_REQUESTS; i++) {
        if (!mgr->requests[i].active) {
            return i;
        }
    }
    return -1;
}

int reqmgr_submit_request(DiskRequestManager *mgr, int start_sector, int num_sectors, bool is_read) {
    mgr->stats.requests_submitted++;

    int max_sectors = mgr->max_request_size / SECTOR_SIZE;

    /* Check if request needs splitting */
    if (num_sectors > max_sectors) {
        mgr->stats.requests_split++;
        int first_id = -1;
        int remaining = num_sectors;
        int current_start = start_sector;

        while (remaining > 0) {
            int chunk = remaining;
            if (chunk > max_sectors) chunk = max_sectors;

            int slot = find_free_slot(mgr);
            if (slot < 0) return -1;

            mgr->requests[slot].start_sector = current_start;
            mgr->requests[slot].num_sectors = chunk;
            mgr->requests[slot].is_read = is_read;
            mgr->requests[slot].request_id = mgr->next_id++;
            mgr->requests[slot].active = true;

            if (first_id < 0) first_id = mgr->requests[slot].request_id;

            current_start += chunk;
            remaining -= chunk;
        }

        mgr->stats.current_pending = count_pending(mgr);
        return first_id;
    }

    /* Try to merge with existing request */
    for (int i = 0; i < MAX_REQUESTS; i++) {
        if (!mgr->requests[i].active) continue;
        if (mgr->requests[i].is_read != is_read) continue;

        int req_end = mgr->requests[i].start_sector + mgr->requests[i].num_sectors;
        int new_end = start_sector + num_sectors;

        /* Check if adjacent (can merge after existing) */
        if (start_sector == req_end ||
            (start_sector <= req_end + mgr->min_merge_gap && start_sector >= req_end)) {
            int merged_sectors = mgr->requests[i].num_sectors + num_sectors;
            if (merged_sectors <= max_sectors) {
                mgr->requests[i].num_sectors = merged_sectors;
                mgr->stats.requests_merged++;
                mgr->stats.current_pending = count_pending(mgr);
                return mgr->requests[i].request_id;
            }
        }

        /* Check if adjacent (can merge before existing) */
        if (mgr->requests[i].start_sector == new_end ||
            (mgr->requests[i].start_sector <= new_end + mgr->min_merge_gap &&
             mgr->requests[i].start_sector >= new_end)) {
            int merged_sectors = mgr->requests[i].num_sectors + num_sectors;
            if (merged_sectors <= max_sectors) {
                mgr->requests[i].start_sector = start_sector;
                mgr->requests[i].num_sectors = merged_sectors;
                mgr->stats.requests_merged++;
                mgr->stats.current_pending = count_pending(mgr);
                return mgr->requests[i].request_id;
            }
        }
    }

    /* Create new request */
    int slot = find_free_slot(mgr);
    if (slot < 0) return -1;

    int req_id = mgr->next_id++;
    mgr->requests[slot].start_sector = start_sector;
    mgr->requests[slot].num_sectors = num_sectors;
    mgr->requests[slot].is_read = is_read;
    mgr->requests[slot].request_id = req_id;
    mgr->requests[slot].active = true;

    mgr->stats.current_pending = count_pending(mgr);
    return req_id;
}

int reqmgr_get_pending_requests(DiskRequestManager *mgr, DiskRequest *out, int max_count) {
    int count = 0;
    for (int i = 0; i < MAX_REQUESTS && count < max_count; i++) {
        if (mgr->requests[i].active) {
            out[count] = mgr->requests[i];
            count++;
        }
    }
    return count;
}

MergeStats reqmgr_get_merge_stats(DiskRequestManager *mgr) {
    mgr->stats.current_pending = count_pending(mgr);
    return mgr->stats;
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
