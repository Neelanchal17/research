#!/usr/bin/env python3
"""
Reference answer for: Read-Ahead Prefetching
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure


REFERENCE_IMPLEMENTATION = '''
void prefetcher_init(struct read_ahead_prefetcher *pf, int max_prefetch_sectors) {
    pf->max_prefetch_sectors = max_prefetch_sectors;
    pf->prefetch_hits = 0;
    pf->prefetch_misses = 0;
    pf->wasted_prefetches = 0;
    pf->last_track = -1;
    pf->last_end_sector = -1;
    pf->sequential_count = 0;
    pf->prefetch_size = 8;  /* Start with small prefetch */
}

int prefetcher_on_read(struct read_ahead_prefetcher *pf, int track, int start_sector,
                        int num_sectors, struct prefetch_request *prefetch_list, int max_prefetch) {
    /* Check if this read is sequential */
    int is_sequential = (pf->last_track == track &&
                         pf->last_end_sector >= 0 &&
                         start_sector == pf->last_end_sector);

    if (is_sequential) {
        pf->sequential_count++;
        /* Increase prefetch size for sequential patterns */
        pf->prefetch_size = pf->prefetch_size * 2;
        if (pf->prefetch_size > pf->max_prefetch_sectors) {
            pf->prefetch_size = pf->max_prefetch_sectors;
        }
    } else {
        pf->sequential_count = 0;
        pf->prefetch_size = 8;  /* Reset to small prefetch */
    }

    /* Update tracking */
    pf->last_track = track;
    pf->last_end_sector = start_sector + num_sectors;

    /* Prefetch ahead */
    int prefetch_start = start_sector + num_sectors;

    /* Calculate number of prefetch requests based on sequential pattern */
    int num_prefetch_requests = 1;
    if (pf->sequential_count > 0) {
        num_prefetch_requests = pf->sequential_count / 5 + 1;
    }
    if (num_prefetch_requests > max_prefetch) {
        num_prefetch_requests = max_prefetch;
    }

    int count = 0;
    for (int i = 0; i < num_prefetch_requests && count < max_prefetch; i++) {
        int sector_start = prefetch_start + i * pf->prefetch_size;
        if (sector_start < 10000) {  /* Arbitrary limit */
            prefetch_list[count].track = track;
            prefetch_list[count].start_sector = sector_start;
            prefetch_list[count].num_sectors = pf->prefetch_size;
            count++;
        }
    }

    return count;
}

void prefetcher_on_hit(struct read_ahead_prefetcher *pf, int track, int sector) {
    pf->prefetch_hits++;
}

void prefetcher_on_evict(struct read_ahead_prefetcher *pf, int track, int sector) {
    pf->wasted_prefetches++;
}

void prefetcher_get_stats(struct read_ahead_prefetcher *pf, struct prefetch_stats *stats) {
    stats->prefetch_hits = pf->prefetch_hits;
    stats->prefetch_misses = pf->prefetch_misses;
    stats->wasted_prefetches = pf->wasted_prefetches;

    int total = pf->prefetch_hits + pf->prefetch_misses;
    if (total > 0) {
        stats->hit_rate = (double)pf->prefetch_hits / total;
    } else {
        stats->hit_rate = 0.0;
    }
}
'''

def get_reference_answer() -> str:
    """Return the reference implementation."""
    return REFERENCE_IMPLEMENTATION



def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=get_reference_answer())

if __name__ == "__main__":
    print(get_reference_answer())
