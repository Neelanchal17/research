#!/usr/bin/env python3
"""Reference answer for: Basic Implementation Question 10: Superblock Replication"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

def get_reference_answer() -> str:
    return """
#include <string.h>

uint32_t sb_checksum(struct ffs_superblock *sb) {
    uint32_t sum = 0;
    uint8_t *p = (uint8_t *)sb;
    size_t len = sizeof(*sb) - sizeof(sb->checksum);
    for (size_t i = 0; i < len; i++) {
        sum = (sum << 1) ^ p[i];
    }
    return sum;
}

void sb_init(struct ffs_sb_manager *sm, uint32_t blk_size, uint32_t blks_per_cg) {
    memset(sm, 0, sizeof(*sm));
    sm->primary.magic = SB_MAGIC;
    sm->primary.block_size = blk_size;
    sm->primary.frag_size = blk_size / 8;
    sm->primary.blocks_per_cg = blks_per_cg;
    sm->primary.inodes_per_cg = blks_per_cg / 4;
    sm->primary.num_cg = NUM_CG;
    sm->primary.checksum = sb_checksum(&sm->primary);
    sm->backup_count = 0;
}

void sb_replicate(struct ffs_sb_manager *sm) {
    for (int i = 0; i < NUM_CG; i++) {
        memcpy(&sm->backups[i], &sm->primary, sizeof(struct ffs_superblock));
    }
    sm->backup_count = NUM_CG;
}

int sb_verify(struct ffs_sb_manager *sm) {
    if (sm->primary.magic != SB_MAGIC) return 0;
    uint32_t expected = sb_checksum(&sm->primary);
    if (sm->primary.checksum != expected) return 0;
    return 1;
}

int sb_recover(struct ffs_sb_manager *sm) {
    for (int i = 0; i < sm->backup_count; i++) {
        if (sm->backups[i].magic == SB_MAGIC) {
            uint32_t expected = sb_checksum(&sm->backups[i]);
            if (sm->backups[i].checksum == expected) {
                memcpy(&sm->primary, &sm->backups[i], sizeof(struct ffs_superblock));
                return i;
            }
        }
    }
    return -1;
}
"""

def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=get_reference_answer())

if __name__ == "__main__":
    print(get_reference_answer())
