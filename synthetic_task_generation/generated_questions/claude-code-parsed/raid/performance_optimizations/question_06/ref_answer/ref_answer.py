#!/usr/bin/env python3
"""
Reference answer for: RAID Parity Computation Optimization
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure


REFERENCE_IMPLEMENTATION = '''
void parity_init(struct parity_stats *stats) {
    stats->xor_ops = 0;
    stats->bytes_processed = 0;
}

void compute_parity_optimized(struct parity_stats *stats,
                               uint8_t *disks[], int num_disks,
                               uint8_t *parity, int block_size) {
    /* Use 64-bit XOR for efficiency */
    int i = 0;

    /* Process 8 bytes at a time */
    for (; i + 8 <= block_size; i += 8) {
        uint64_t result = *(uint64_t*)(disks[0] + i);
        stats->xor_ops++;

        for (int d = 1; d < num_disks; d++) {
            result ^= *(uint64_t*)(disks[d] + i);
            stats->xor_ops++;
        }

        *(uint64_t*)(parity + i) = result;
    }

    /* Handle remaining bytes */
    for (; i < block_size; i++) {
        uint8_t result = disks[0][i];
        stats->xor_ops++;

        for (int d = 1; d < num_disks; d++) {
            result ^= disks[d][i];
            stats->xor_ops++;
        }

        parity[i] = result;
    }

    stats->bytes_processed += block_size;
}

double get_xor_efficiency(struct parity_stats *stats) {
    if (stats->bytes_processed == 0) return 0.0;
    return (double)stats->xor_ops / stats->bytes_processed;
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
