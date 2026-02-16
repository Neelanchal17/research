#!/usr/bin/env python3
"""
Reference answer for: Disk Request Merger
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_IMPLEMENTATION = '''
static int last_merged_count = 0;

int compare_requests(const void* a, const void* b) {
    DiskRequest* ra = (DiskRequest*)a;
    DiskRequest* rb = (DiskRequest*)b;
    return ra->start_sector - rb->start_sector;
}

void merger_init(DiskRequestMerger* merger, int max_merge_size_sectors) {
    merger->request_count = 0;
    merger->max_merge_size_sectors = max_merge_size_sectors;
}

void merger_add_request(DiskRequestMerger* merger, int start_sector, int num_sectors) {
    if (merger->request_count < MAX_REQUESTS) {
        merger->requests[merger->request_count].start_sector = start_sector;
        merger->requests[merger->request_count].num_sectors = num_sectors;
        merger->request_count++;
    }
}

int merger_merge_requests(DiskRequestMerger* merger, DiskRequest* merged_list) {
    if (merger->request_count == 0) {
        last_merged_count = 0;
        return 0;
    }

    // Sort by start sector
    qsort(merger->requests, merger->request_count, sizeof(DiskRequest), compare_requests);

    int merged_count = 0;
    merged_list[0] = merger->requests[0];

    for (int i = 1; i < merger->request_count; i++) {
        DiskRequest* current = &merger->requests[i];
        DiskRequest* last_merged = &merged_list[merged_count];

        int last_end = last_merged->start_sector + last_merged->num_sectors;
        int new_size = current->start_sector + current->num_sectors - last_merged->start_sector;

        // Check if adjacent or overlapping and within max merge size
        if (current->start_sector <= last_end && new_size <= merger->max_merge_size_sectors) {
            // Merge
            last_merged->num_sectors = new_size;
        } else {
            // Start new merged request
            merged_count++;
            merged_list[merged_count] = *current;
        }
    }

    last_merged_count = merged_count + 1;
    return last_merged_count;
}

void merger_get_stats(DiskRequestMerger* merger, int* original_count, int* merged_count, double* merge_ratio) {
    *original_count = merger->request_count;
    *merged_count = last_merged_count;
    if (*original_count > 0) {
        *merge_ratio = (double)*merged_count / *original_count;
    } else {
        *merge_ratio = 0.0;
    }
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
