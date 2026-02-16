#!/usr/bin/env python3
"""
Reference answer for: Basic Implementation Question 22: Block Device Simulator
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_IMPLEMENTATION = '''
void blkdev_init(struct block_device *dev, int num_blocks, int block_size) {
    dev->num_blocks = num_blocks;
    dev->block_size = block_size;
    dev->blocks = (uint8_t *)calloc(num_blocks, block_size);
    dev->stats.reads = 0;
    dev->stats.writes = 0;
    dev->stats.errors = 0;
}

void blkdev_destroy(struct block_device *dev) {
    if (dev->blocks) {
        free(dev->blocks);
        dev->blocks = NULL;
    }
}

bool blkdev_read_block(struct block_device *dev, int block_num, uint8_t *out) {
    dev->stats.reads++;
    if (block_num < 0 || block_num >= dev->num_blocks) {
        dev->stats.errors++;
        return false;
    }
    memcpy(out, dev->blocks + (block_num * dev->block_size), dev->block_size);
    return true;
}

bool blkdev_write_block(struct block_device *dev, int block_num, const uint8_t *data) {
    if (block_num < 0 || block_num >= dev->num_blocks) {
        dev->stats.errors++;
        return false;
    }
    memcpy(dev->blocks + (block_num * dev->block_size), data, dev->block_size);
    dev->stats.writes++;
    return true;
}

void blkdev_get_stats(struct block_device *dev, struct block_device_stats *out) {
    out->reads = dev->stats.reads;
    out->writes = dev->stats.writes;
    out->errors = dev->stats.errors;
}

void blkdev_format(struct block_device *dev) {
    memset(dev->blocks, 0, dev->num_blocks * dev->block_size);
    dev->stats.reads = 0;
    dev->stats.writes = 0;
    dev->stats.errors = 0;
}

int blkdev_get_capacity(struct block_device *dev) {
    return dev->num_blocks * dev->block_size;
}

int blkdev_get_block_size(struct block_device *dev) {
    return dev->block_size;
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
