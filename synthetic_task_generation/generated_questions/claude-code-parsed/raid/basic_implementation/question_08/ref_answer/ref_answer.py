#!/usr/bin/env python3
"""
Reference answer for: RAID Chunk Size Handler
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_IMPLEMENTATION = '''
void chunked_raid_init(ChunkedRAID *raid, int num_disks, int chunk_size,
                       int blocks_per_disk) {
    raid->num_disks = num_disks;
    raid->chunk_size = chunk_size;
    raid->blocks_per_disk = blocks_per_disk;
}

void chunked_raid_map_block(ChunkedRAID *raid, int logical_block,
                            int *disk, int *offset) {
    int chunk_num = logical_block / raid->chunk_size;
    int block_in_chunk = logical_block % raid->chunk_size;

    *disk = chunk_num % raid->num_disks;
    int stripe = chunk_num / raid->num_disks;
    *offset = stripe * raid->chunk_size + block_in_chunk;
}

int chunked_raid_split_io(ChunkedRAID *raid, int start_block, int num_blocks,
                          SplitIO *split) {
    split->num_fragments = 0;

    int remaining = num_blocks;
    int current_block = start_block;

    while (remaining > 0 && split->num_fragments < MAX_IO_SPLITS) {
        int disk, offset;
        chunked_raid_map_block(raid, current_block, &disk, &offset);

        /* Calculate how many blocks until end of current chunk */
        int block_in_chunk = current_block % raid->chunk_size;
        int blocks_to_chunk_end = raid->chunk_size - block_in_chunk;
        int blocks_this_fragment = remaining < blocks_to_chunk_end ?
                                   remaining : blocks_to_chunk_end;

        split->fragments[split->num_fragments].disk = disk;
        split->fragments[split->num_fragments].start_block = offset;
        split->fragments[split->num_fragments].num_blocks = blocks_this_fragment;
        split->num_fragments++;

        current_block += blocks_this_fragment;
        remaining -= blocks_this_fragment;
    }

    return split->num_fragments;
}

int chunked_raid_capacity(ChunkedRAID *raid) {
    return raid->num_disks * raid->blocks_per_disk;
}

int chunked_raid_count_disks_touched(ChunkedRAID *raid, int start_block,
                                     int num_blocks) {
    bool disk_touched[MAX_DISKS] = {false};
    int count = 0;

    for (int b = start_block; b < start_block + num_blocks; b++) {
        int disk, offset;
        chunked_raid_map_block(raid, b, &disk, &offset);
        if (!disk_touched[disk]) {
            disk_touched[disk] = true;
            count++;
        }
    }

    return count;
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
