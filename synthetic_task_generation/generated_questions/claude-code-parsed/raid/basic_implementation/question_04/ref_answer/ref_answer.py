#!/usr/bin/env python3
"""
Reference answer for: RAID-5 Rotating Parity Mapper
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_IMPLEMENTATION = '''
void raid5_init(RAID5Mapper *mapper, int num_disks, int blocks_per_disk) {
    mapper->num_disks = num_disks;
    mapper->blocks_per_disk = blocks_per_disk;
}

int raid5_get_parity_disk(RAID5Mapper *mapper, int stripe_num) {
    return stripe_num % mapper->num_disks;
}

int raid5_logical_to_physical(RAID5Mapper *mapper, int logical_block,
                               PhysicalBlock *result) {
    int data_disks = mapper->num_disks - 1;
    int capacity = mapper->blocks_per_disk * data_disks;

    if (logical_block < 0 || logical_block >= capacity) {
        return -1;
    }

    int stripe = logical_block / data_disks;
    int block_in_stripe = logical_block % data_disks;
    int parity_disk = raid5_get_parity_disk(mapper, stripe);

    /* Data disk: skip parity disk in ordering */
    int data_disk = block_in_stripe;
    if (data_disk >= parity_disk) {
        data_disk++;
    }

    result->disk = data_disk;
    result->offset = stripe;
    result->is_parity = false;
    return 0;
}

int raid5_get_stripe_info(RAID5Mapper *mapper, int logical_block,
                          StripeInfo *info) {
    PhysicalBlock data_block;
    if (raid5_logical_to_physical(mapper, logical_block, &data_block) != 0) {
        return -1;
    }

    int data_disks = mapper->num_disks - 1;
    int stripe = logical_block / data_disks;
    int parity_disk = raid5_get_parity_disk(mapper, stripe);

    info->data_block = data_block;
    info->parity_block.disk = parity_disk;
    info->parity_block.offset = stripe;
    info->parity_block.is_parity = true;

    info->num_other_data = 0;
    for (int d = 0; d < mapper->num_disks; d++) {
        if (d != parity_disk && d != data_block.disk) {
            info->other_data[info->num_other_data].disk = d;
            info->other_data[info->num_other_data].offset = stripe;
            info->other_data[info->num_other_data].is_parity = false;
            info->num_other_data++;
        }
    }
    return 0;
}

int raid5_get_capacity(RAID5Mapper *mapper) {
    return (mapper->num_disks - 1) * mapper->blocks_per_disk;
}
'''

def get_reference_answer() -> str:
    """Return the reference implementation."""
    return REFERENCE_IMPLEMENTATION


def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=REFERENCE_IMPLEMENTATION)

if __name__ == "__main__":
    print(get_reference_answer())
