#!/usr/bin/env python3
"""
Reference answer for: Basic Implementation Question 9: Simple Block Device
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_IMPLEMENTATION = '''
void bdev_init(struct block_device *dev, uint32_t num_blocks, uint32_t block_size) {
    dev->num_blocks = num_blocks;
    dev->block_size = block_size;
    dev->storage = (uint8_t *)calloc(num_blocks, block_size);
}

void bdev_destroy(struct block_device *dev) {
    if (dev->storage) {
        free(dev->storage);
        dev->storage = NULL;
    }
}

int bdev_read_block(struct block_device *dev, uint32_t block_num, void *buf) {
    if (block_num >= dev->num_blocks) {
        return -1;
    }
    memcpy(buf, dev->storage + block_num * dev->block_size, dev->block_size);
    return 0;
}

int bdev_write_block(struct block_device *dev, uint32_t block_num, const void *data) {
    if (block_num >= dev->num_blocks) {
        return -1;
    }
    memcpy(dev->storage + block_num * dev->block_size, data, dev->block_size);
    return 0;
}

uint64_t bdev_get_capacity(struct block_device *dev) {
    return (uint64_t)dev->num_blocks * dev->block_size;
}

uint32_t bdev_get_block_size(struct block_device *dev) {
    return dev->block_size;
}

uint32_t bdev_get_num_blocks(struct block_device *dev) {
    return dev->num_blocks;
}

int bdev_flush(struct block_device *dev) {
    /* In this simulation, writes are synchronous, so flush is a no-op */
    return 0;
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
