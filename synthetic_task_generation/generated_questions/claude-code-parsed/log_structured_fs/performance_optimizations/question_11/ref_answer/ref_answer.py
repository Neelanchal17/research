#!/usr/bin/env python3
"""
Reference answer for: Performance Optimization Question 11: Block Pointer Compression
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure


REFERENCE_IMPLEMENTATION = '''
void cinode_init(CompressedInode *ci) {
    ci->size = 0;
    ci->num_blocks = 0;
    ci->base_segment = 0;
    for (int i = 0; i < MAX_POINTERS; i++) {
        ci->offsets[i] = 0;
    }
}

void cinode_set_size(CompressedInode *ci, uint32_t size) {
    ci->size = size;
}

bool cinode_add_block(CompressedInode *ci, uint32_t disk_addr, int blocks_per_segment) {
    if (ci->num_blocks >= MAX_POINTERS) return false;

    uint16_t segment = disk_addr / blocks_per_segment;
    uint8_t offset = disk_addr % blocks_per_segment;

    if (ci->num_blocks == 0) {
        ci->base_segment = segment;
    } else if (segment != ci->base_segment) {
        return false;  /* Can't compress - different segment */
    }

    ci->offsets[ci->num_blocks] = offset;
    ci->num_blocks++;
    return true;
}

uint32_t cinode_get_block(CompressedInode *ci, int index, int blocks_per_segment) {
    if (index < 0 || index >= ci->num_blocks) return 0;
    return (uint32_t)ci->base_segment * blocks_per_segment + ci->offsets[index];
}

int cinode_get_size(CompressedInode *ci) {
    /* sizeof(size) + sizeof(num_blocks) + sizeof(base_segment) + num_blocks offsets */
    return 4 + 2 + 2 + ci->num_blocks;
}

bool cinode_can_compress(uint32_t *addrs, int count, int blocks_per_segment) {
    if (count == 0) return true;

    uint32_t base_seg = addrs[0] / blocks_per_segment;
    for (int i = 1; i < count; i++) {
        if (addrs[i] / blocks_per_segment != base_seg) {
            return false;
        }
    }
    return true;
}
'''

def get_reference_answer() -> str:
    return REFERENCE_IMPLEMENTATION


def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=get_reference_answer())

if __name__ == "__main__":
    print(get_reference_answer())
