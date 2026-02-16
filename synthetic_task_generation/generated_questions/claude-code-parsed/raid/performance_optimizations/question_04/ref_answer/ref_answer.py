#!/usr/bin/env python3
"""
Reference answer for: RAID Read Load Balancing
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure


REFERENCE_IMPLEMENTATION = '''
void mirror_init(struct raid_mirror *m) {
    memset(m, 0, sizeof(struct raid_mirror));
    m->total_reads = 0;
}

int select_mirror_optimized(struct raid_mirror *m, int block) {
    (void)block;  /* Could use for locality optimization */

    /* Round-robin with least-queue-depth tie-breaking */
    int best = 0;
    int min_reads = m->stats[0].read_count;

    for (int i = 1; i < NUM_MIRRORS; i++) {
        if (m->stats[i].read_count < min_reads) {
            min_reads = m->stats[i].read_count;
            best = i;
        }
    }

    return best;
}

void record_read(struct raid_mirror *m, int mirror) {
    if (mirror >= 0 && mirror < NUM_MIRRORS) {
        m->stats[mirror].read_count++;
        m->total_reads++;
    }
}

double get_load_variance(struct raid_mirror *m) {
    if (m->total_reads == 0) return 0.0;

    /* Calculate mean */
    double mean = (double)m->total_reads / NUM_MIRRORS;

    /* Calculate variance */
    double sum_sq = 0.0;
    for (int i = 0; i < NUM_MIRRORS; i++) {
        double diff = m->stats[i].read_count - mean;
        sum_sq += diff * diff;
    }

    double variance = sqrt(sum_sq / NUM_MIRRORS);
    return (variance / mean) * 100.0;  /* Return as percentage */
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
