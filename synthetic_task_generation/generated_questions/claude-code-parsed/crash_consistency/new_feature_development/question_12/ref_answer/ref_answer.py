#!/usr/bin/env python3
"""
Reference answer for: Dual-Copy Superblock Manager
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_IMPLEMENTATION = '''
#define SB_MAGIC 0x53425F4D

uint32_t dsb_compute_checksum(const Superblock *sb) {
    uint32_t sum = 0;
    const uint8_t *p = (const uint8_t*)sb;
    // Compute checksum over all fields except the checksum field itself
    // Offsets: magic(0-3), version(4-7), block_count(8-15), free_blocks(16-23),
    // root_inode(24-31), checksum(32-35), sequence(36-39)
    // Exclude checksum field at offset 32-35
    for (size_t i = 0; i < 32; i++)
        sum += p[i];
    for (size_t i = 36; i < sizeof(Superblock); i++)
        sum += p[i];
    return sum;
}

bool dsb_validate(const Superblock *sb) {
    return sb->checksum == dsb_compute_checksum(sb);
}

void dsb_init(DualSuperblock *dsb, uint64_t block_count) {
    memset(dsb, 0, sizeof(DualSuperblock));
    dsb->copy_a.magic = SB_MAGIC;
    dsb->copy_a.version = 1;
    dsb->copy_a.block_count = block_count;
    dsb->copy_a.free_blocks = block_count;
    dsb->copy_a.sequence = 1;
    dsb->copy_a.checksum = dsb_compute_checksum(&dsb->copy_a);
    memcpy(&dsb->copy_b, &dsb->copy_a, sizeof(Superblock));
    dsb->copy_a_valid = true;
    dsb->copy_b_valid = true;
    dsb->active_copy = 0;
}

bool dsb_read(DualSuperblock *dsb, Superblock *out) {
    if (dsb->active_copy == 0 && dsb->copy_a_valid) {
        memcpy(out, &dsb->copy_a, sizeof(Superblock));
        return true;
    } else if (dsb->copy_b_valid) {
        memcpy(out, &dsb->copy_b, sizeof(Superblock));
        return true;
    }
    return false;
}

bool dsb_update(DualSuperblock *dsb, const Superblock *new_sb) {
    Superblock updated = *new_sb;
    updated.sequence++;
    updated.checksum = dsb_compute_checksum(&updated);
    if (dsb->active_copy == 0) {
        memcpy(&dsb->copy_b, &updated, sizeof(Superblock));
        dsb->copy_b_valid = true;
        dsb->active_copy = 1;
    } else {
        memcpy(&dsb->copy_a, &updated, sizeof(Superblock));
        dsb->copy_a_valid = true;
        dsb->active_copy = 0;
    }
    dsb->updates++;
    return true;
}

bool dsb_recover(DualSuperblock *dsb) {
    if (dsb->copy_a_valid && dsb->copy_b_valid) {
        dsb->active_copy = (dsb->copy_a.sequence >= dsb->copy_b.sequence) ? 0 : 1;
    } else if (dsb->copy_a_valid) {
        dsb->active_copy = 0;
    } else if (dsb->copy_b_valid) {
        dsb->active_copy = 1;
    } else {
        return false;
    }
    return true;
}

void dsb_get_status(DualSuperblock *dsb, int *active, bool *a_valid, bool *b_valid) {
    *active = dsb->active_copy;
    *a_valid = dsb->copy_a_valid;
    *b_valid = dsb->copy_b_valid;
}
'''

def get_reference_answer() -> str:
    return REFERENCE_IMPLEMENTATION

def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=REFERENCE_IMPLEMENTATION)

if __name__ == "__main__":
    print(get_reference_answer())
