#!/usr/bin/env python3
"""
Reference answer for: RAID Rebuild Speed
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure


REFERENCE_IMPLEMENTATION = '''
void rebuild_init(struct raid_rebuild *r, int failed_disk) {
    r->failed_disk = failed_disk;
    r->stripes_rebuilt = 0;
    r->disk_reads = 0;
    r->disk_writes = 0;
}

int rebuild_stripe_optimized(struct raid_rebuild *r, int stripe) {
    int failed = r->failed_disk;

    /* Read all surviving disks (parallel in real implementation) */
    uint8_t reconstructed[BLOCK_SIZE] = {0};

    for (int d = 0; d < NUM_DISKS; d++) {
        if (d != failed) {
            r->disk_reads++;  /* Count each disk read */
            for (int i = 0; i < BLOCK_SIZE; i++) {
                reconstructed[i] ^= r->disks[d][stripe][i];
            }
        }
    }

    /* Write reconstructed data to spare */
    memcpy(r->disks[failed][stripe], reconstructed, BLOCK_SIZE);
    r->disk_writes++;
    r->stripes_rebuilt++;

    return 0;
}

double get_rebuild_efficiency(struct raid_rebuild *r) {
    if (r->stripes_rebuilt == 0) return 0.0;
    return (double)r->disk_reads / r->stripes_rebuilt;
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
