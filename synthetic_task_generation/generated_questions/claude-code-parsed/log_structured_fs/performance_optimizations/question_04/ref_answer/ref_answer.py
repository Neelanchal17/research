#!/usr/bin/env python3
"""
Reference answer for: Performance Optimization Question 4: Write Coalescing
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure


REFERENCE_IMPLEMENTATION = '''
void coal_init(WriteCoalescer *wc) {
    wc->count = 0;
    wc->logical_writes = 0;
    wc->physical_writes = 0;
    for (int i = 0; i < MAX_PENDING; i++) {
        wc->pending[i].valid = false;
    }
}

bool coal_write(WriteCoalescer *wc, int32_t inode, int32_t block_num,
                const uint8_t *data, size_t len) {
    wc->logical_writes++;

    /* Check if block already exists - coalesce */
    for (int i = 0; i < MAX_PENDING; i++) {
        if (wc->pending[i].valid &&
            wc->pending[i].inode == inode &&
            wc->pending[i].block_num == block_num) {
            memcpy(wc->pending[i].data, data, len < BLOCK_SIZE ? len : BLOCK_SIZE);
            return true;
        }
    }

    /* Find empty slot */
    for (int i = 0; i < MAX_PENDING; i++) {
        if (!wc->pending[i].valid) {
            wc->pending[i].inode = inode;
            wc->pending[i].block_num = block_num;
            memcpy(wc->pending[i].data, data, len < BLOCK_SIZE ? len : BLOCK_SIZE);
            wc->pending[i].valid = true;
            wc->count++;
            return true;
        }
    }

    return false;  /* Buffer full */
}

int coal_flush(WriteCoalescer *wc, uint8_t *disk) {
    int written = 0;
    size_t disk_offset = 0;

    for (int i = 0; i < MAX_PENDING; i++) {
        if (wc->pending[i].valid) {
            memcpy(disk + disk_offset, wc->pending[i].data, BLOCK_SIZE);
            disk_offset += BLOCK_SIZE;
            wc->pending[i].valid = false;
            written++;
        }
    }

    wc->physical_writes += written;
    wc->count = 0;
    return written;
}

double coal_get_amplification(WriteCoalescer *wc) {
    if (wc->logical_writes == 0) return 1.0;
    return (double)wc->physical_writes / wc->logical_writes;
}
'''

def get_reference_answer() -> str:
    return REFERENCE_IMPLEMENTATION


def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=get_reference_answer())

if __name__ == "__main__":
    print(get_reference_answer())
