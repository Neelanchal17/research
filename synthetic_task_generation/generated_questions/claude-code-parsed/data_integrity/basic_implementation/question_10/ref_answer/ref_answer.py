#!/usr/bin/env python3
"""
Reference answer for: LSE Recovery with RAID
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_IMPLEMENTATION = """
void raid_init(struct raid_lse_recovery *raid, int num_disks) {
    raid->num_disks = num_disks;
    memset(raid->disks, 0, sizeof(raid->disks));
    memset(raid->lse_map, 0, sizeof(raid->lse_map));
}

bool raid_write_stripe(struct raid_lse_recovery *raid, int stripe_num, uint8_t data_blocks[][BLOCK_SIZE], int num_data_blocks) {
    if (stripe_num >= MAX_STRIPES || num_data_blocks >= raid->num_disks) return false;

    size_t offset = stripe_num * BLOCK_SIZE;

    for (int i = 0; i < num_data_blocks; i++) {
        memcpy(&raid->disks[i][offset], data_blocks[i], BLOCK_SIZE);
    }

    int parity_disk = raid->num_disks - 1;
    memset(&raid->disks[parity_disk][offset], 0, BLOCK_SIZE);
    for (int i = 0; i < num_data_blocks; i++) {
        for (int j = 0; j < BLOCK_SIZE; j++) {
            raid->disks[parity_disk][offset + j] ^= data_blocks[i][j];
        }
    }

    return true;
}

bool raid_read_block(struct raid_lse_recovery *raid, int disk, int stripe, uint8_t *buffer) {
    if (disk >= raid->num_disks || stripe >= MAX_STRIPES) return false;
    if (raid->lse_map[disk][stripe]) return false;

    memcpy(buffer, &raid->disks[disk][stripe * BLOCK_SIZE], BLOCK_SIZE);
    return true;
}

void raid_inject_lse(struct raid_lse_recovery *raid, int disk, int stripe) {
    if (disk < raid->num_disks && stripe < MAX_STRIPES) {
        raid->lse_map[disk][stripe] = true;
    }
}

bool raid_recover_from_lse(struct raid_lse_recovery *raid, int failed_disk, int stripe, uint8_t *buffer) {
    if (failed_disk >= raid->num_disks || stripe >= MAX_STRIPES) return false;

    size_t offset = stripe * BLOCK_SIZE;
    memset(buffer, 0, BLOCK_SIZE);

    for (int disk = 0; disk < raid->num_disks; disk++) {
        if (disk != failed_disk && !raid->lse_map[disk][stripe]) {
            for (int j = 0; j < BLOCK_SIZE; j++) {
                buffer[j] ^= raid->disks[disk][offset + j];
            }
        }
    }

    return true;
}
"""

def get_reference_answer() -> str:
    """Return the reference implementation."""
    return REFERENCE_IMPLEMENTATION


def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=REFERENCE_IMPLEMENTATION)


if __name__ == "__main__":
    print(get_reference_answer())
