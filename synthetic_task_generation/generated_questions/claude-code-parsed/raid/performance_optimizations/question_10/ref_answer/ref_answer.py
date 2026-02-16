#!/usr/bin/env python3
"""
Reference answer for: RAID Sequential Prefetch
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure


REFERENCE_IMPLEMENTATION = '''
void prefetch_init(struct prefetcher *pf) {
    memset(pf, 0, sizeof(struct prefetcher));
    pf->last_stripe = -1;
    pf->sequential_count = 0;
    pf->prefetch_hits = 0;
    pf->prefetch_misses = 0;
    pf->total_prefetches = 0;
}

static int find_prefetched(struct prefetcher *pf, int stripe) {
    for (int i = 0; i < MAX_PREFETCH; i++) {
        if (pf->buffer[i].valid && pf->buffer[i].stripe == stripe) {
            return i;
        }
    }
    return -1;
}

static void invalidate_unused(struct prefetcher *pf) {
    for (int i = 0; i < MAX_PREFETCH; i++) {
        if (pf->buffer[i].valid && !pf->buffer[i].used) {
            pf->prefetch_misses++;
            pf->buffer[i].valid = false;
        }
    }
}

void prefetch_issue(struct prefetcher *pf, int stripe) {
    /* Find empty slot */
    for (int i = 0; i < MAX_PREFETCH; i++) {
        if (!pf->buffer[i].valid) {
            pf->buffer[i].stripe = stripe;
            pf->buffer[i].valid = true;
            pf->buffer[i].used = false;
            pf->total_prefetches++;
            return;
        }
    }
}

int prefetch_access(struct prefetcher *pf, int stripe) {
    int ret = 0;

    /* Check if this was prefetched */
    int idx = find_prefetched(pf, stripe);
    if (idx >= 0) {
        pf->buffer[idx].used = true;
        pf->prefetch_hits++;
        ret = 1;  /* Cache hit */
    }

    /* Update sequential detection */
    if (pf->last_stripe >= 0 && stripe == pf->last_stripe + 1) {
        pf->sequential_count++;
    } else {
        /* Non-sequential - invalidate old prefetches */
        invalidate_unused(pf);
        pf->sequential_count = 0;
    }

    pf->last_stripe = stripe;

    /* If sequential pattern detected, prefetch ahead */
    if (pf->sequential_count >= 2) {
        for (int i = 1; i <= PREFETCH_DEPTH; i++) {
            int next = stripe + i;
            if (find_prefetched(pf, next) < 0) {
                prefetch_issue(pf, next);
            }
        }
    }

    return ret;
}

double get_prefetch_hit_rate(struct prefetcher *pf) {
    int total_resolved = pf->prefetch_hits + pf->prefetch_misses;
    if (total_resolved == 0) {
        /* Check unresolved prefetches */
        int used = 0;
        for (int i = 0; i < MAX_PREFETCH; i++) {
            if (pf->buffer[i].valid && pf->buffer[i].used) used++;
        }
        if (pf->total_prefetches == 0) return 0.0;
        return (double)used / pf->total_prefetches * 100.0;
    }
    return (double)pf->prefetch_hits / total_resolved * 100.0;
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
