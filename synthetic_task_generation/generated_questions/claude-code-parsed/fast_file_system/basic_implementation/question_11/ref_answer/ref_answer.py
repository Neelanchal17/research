#!/usr/bin/env python3
"""Reference answer for: Basic Implementation Question 11: Free Block Clustering"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

def get_reference_answer() -> str:
    return """
#include <string.h>

void cluster_init(struct cluster_allocator *ca) {
    memset(ca, 0, sizeof(*ca));
    ca->clusters[0].start = 0;
    ca->clusters[0].length = BLOCKS_PER_CG;
    ca->clusters[0].valid = true;
    ca->cluster_count = 1;
    ca->total_free = BLOCKS_PER_CG;
}

int cluster_find_best(struct cluster_allocator *ca, uint32_t count) {
    int best = -1;
    uint32_t best_len = 0xFFFFFFFF;
    for (int i = 0; i < ca->cluster_count; i++) {
        if (ca->clusters[i].valid && ca->clusters[i].length >= count) {
            if (ca->clusters[i].length < best_len) {
                best_len = ca->clusters[i].length;
                best = i;
            }
        }
    }
    return best;
}

int cluster_alloc(struct cluster_allocator *ca, uint32_t count) {
    int idx = cluster_find_best(ca, count);
    if (idx < 0) return -1;
    uint32_t start = ca->clusters[idx].start;
    ca->clusters[idx].start += count;
    ca->clusters[idx].length -= count;
    ca->total_free -= count;
    if (ca->clusters[idx].length == 0) {
        ca->clusters[idx].valid = false;
    }
    return start;
}

void cluster_free(struct cluster_allocator *ca, uint32_t start, uint32_t count) {
    uint32_t end = start + count;
    for (int i = 0; i < ca->cluster_count; i++) {
        if (!ca->clusters[i].valid) continue;
        uint32_t c_end = ca->clusters[i].start + ca->clusters[i].length;
        if (c_end == start) {
            ca->clusters[i].length += count;
            ca->total_free += count;
            for (int j = 0; j < ca->cluster_count; j++) {
                if (j != i && ca->clusters[j].valid && ca->clusters[j].start == end) {
                    ca->clusters[i].length += ca->clusters[j].length;
                    ca->clusters[j].valid = false;
                }
            }
            return;
        }
        if (ca->clusters[i].start == end) {
            ca->clusters[i].start = start;
            ca->clusters[i].length += count;
            ca->total_free += count;
            return;
        }
    }
    for (int i = 0; i < MAX_CLUSTERS; i++) {
        if (!ca->clusters[i].valid) {
            ca->clusters[i].start = start;
            ca->clusters[i].length = count;
            ca->clusters[i].valid = true;
            if (i >= ca->cluster_count) ca->cluster_count = i + 1;
            ca->total_free += count;
            return;
        }
    }
}

uint32_t cluster_largest(struct cluster_allocator *ca) {
    uint32_t max_len = 0;
    for (int i = 0; i < ca->cluster_count; i++) {
        if (ca->clusters[i].valid && ca->clusters[i].length > max_len) {
            max_len = ca->clusters[i].length;
        }
    }
    return max_len;
}
"""

def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=get_reference_answer())

if __name__ == "__main__":
    print(get_reference_answer())
