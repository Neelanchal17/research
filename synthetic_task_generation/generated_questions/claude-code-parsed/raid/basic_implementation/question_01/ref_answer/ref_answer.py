#!/usr/bin/env python3
"""
Reference answer for: RAID-0 Striping Mapper
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_IMPLEMENTATION = '''
void raid0_init(RAID0Mapper *mapper, int num_disks, int blocks_per_disk) {
    mapper->num_disks = num_disks;
    mapper->blocks_per_disk = blocks_per_disk;
    mapper->total_capacity = num_disks * blocks_per_disk;
}

int raid0_logical_to_physical(RAID0Mapper *mapper, int logical_block,
                               PhysicalLocation *loc) {
    if (logical_block < 0 || logical_block >= mapper->total_capacity) {
        return -1;
    }
    loc->disk = logical_block % mapper->num_disks;
    loc->offset = logical_block / mapper->num_disks;
    return 0;
}

int raid0_physical_to_logical(RAID0Mapper *mapper, int disk, int offset) {
    if (disk < 0 || disk >= mapper->num_disks) {
        return -1;
    }
    if (offset < 0 || offset >= mapper->blocks_per_disk) {
        return -1;
    }
    return offset * mapper->num_disks + disk;
}

int raid0_get_total_capacity(RAID0Mapper *mapper) {
    return mapper->total_capacity;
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
