#!/usr/bin/env python3
"""
Reference answer for: Performance Optimization Question 8: Inode Preallocation

This file contains the reference implementation that passes all tests.
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure



def get_reference_answer() -> str:
    """Return the reference answer as C code."""
    return """
void ia_init(struct inode_allocator *ia) {
    memset(ia->preallocated, -1, sizeof(ia->preallocated));
    ia->prealloc_count = 0;
    ia->disk_reads = 0;
    ia->total_allocs = 0;
}

static void ia_refill_prealloc(struct inode_allocator *ia, uint8_t *bitmap) {
    ia->disk_reads++;  /* Reading bitmap from disk */

    for (int i = 0; i < INODES_PER_CG && ia->prealloc_count < PREALLOC_BATCH; i++) {
        int byte_idx = i / 8;
        int bit_idx = i % 8;

        if (!(bitmap[byte_idx] & (1 << bit_idx))) {
            /* Found free inode */
            bitmap[byte_idx] |= (1 << bit_idx);  /* Mark as allocated */
            ia->preallocated[ia->prealloc_count++] = i;
        }
    }
}

int ia_alloc_inode(struct inode_allocator *ia, uint8_t *bitmap) {
    /* Check if we need to refill preallocation pool */
    if (ia->prealloc_count == 0) {
        ia_refill_prealloc(ia, bitmap);
    }

    if (ia->prealloc_count == 0) {
        return -1;  /* No free inodes */
    }

    /* Return preallocated inode */
    int inum = ia->preallocated[--ia->prealloc_count];
    ia->preallocated[ia->prealloc_count] = -1;
    ia->total_allocs++;

    return inum;
}

void ia_free_inode(struct inode_allocator *ia, int inum, uint8_t *bitmap) {
    if (inum < 0 || inum >= INODES_PER_CG) return;

    int byte_idx = inum / 8;
    int bit_idx = inum % 8;

    bitmap[byte_idx] &= ~(1 << bit_idx);  /* Mark as free */

    /* Add to preallocation pool if there's room */
    if (ia->prealloc_count < PREALLOC_BATCH) {
        ia->preallocated[ia->prealloc_count++] = inum;
        bitmap[byte_idx] |= (1 << bit_idx);  /* Re-mark as allocated */
    }
}

double ia_reads_per_alloc(struct inode_allocator *ia) {
    if (ia->total_allocs == 0) return 0.0;
    return (double)ia->disk_reads / ia->total_allocs;
}
"""



def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=get_reference_answer())

if __name__ == "__main__":
    print(get_reference_answer())
