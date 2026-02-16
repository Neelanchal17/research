#!/usr/bin/env python3
"""
Reference answer for: Basic Implementation Question 7: File Read Path
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_IMPLEMENTATION = '''
void reader_init(LFSReader *r, uint8_t *disk, size_t disk_size,
                 int32_t *imap, size_t imap_size) {
    r->disk = disk;
    r->disk_size = disk_size;
    r->imap = imap;
    r->imap_size = imap_size;
    r->cr.imap_addr = -1;
    r->cr.log_end = 0;
}

void reader_set_cr(LFSReader *r, int32_t imap_addr, uint32_t log_end) {
    r->cr.imap_addr = imap_addr;
    r->cr.log_end = log_end;
}

Inode* reader_read_inode(LFSReader *r, int inode_num, Inode *out) {
    if (inode_num < 0 || (size_t)inode_num >= r->imap_size) {
        return NULL;
    }

    int32_t inode_block = r->imap[inode_num];
    if (inode_block < 0) {
        return NULL;
    }

    size_t offset = (size_t)inode_block * BLOCK_SIZE;
    if (offset + sizeof(Inode) > r->disk_size) {
        return NULL;
    }

    memcpy(out, r->disk + offset, sizeof(Inode));
    return out;
}

size_t reader_read_file(LFSReader *r, int inode_num, uint8_t *buf, size_t buf_size) {
    Inode inode;
    if (reader_read_inode(r, inode_num, &inode) == NULL) {
        return 0;
    }

    size_t bytes_read = 0;
    size_t file_size = inode.size;
    size_t to_read = file_size < buf_size ? file_size : buf_size;

    for (uint32_t i = 0; i < inode.num_blocks && bytes_read < to_read; i++) {
        int32_t block_addr = inode.block_pointers[i];
        if (block_addr < 0) {
            break;
        }

        size_t offset = (size_t)block_addr * BLOCK_SIZE;
        if (offset + BLOCK_SIZE > r->disk_size) {
            break;
        }

        size_t chunk = to_read - bytes_read;
        if (chunk > BLOCK_SIZE) {
            chunk = BLOCK_SIZE;
        }

        memcpy(buf + bytes_read, r->disk + offset, chunk);
        bytes_read += chunk;
    }

    return bytes_read;
}

int32_t reader_get_file_size(LFSReader *r, int inode_num) {
    Inode inode;
    if (reader_read_inode(r, inode_num, &inode) == NULL) {
        return -1;
    }
    return (int32_t)inode.size;
}
'''

def get_reference_answer() -> str:
    return REFERENCE_IMPLEMENTATION

def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=REFERENCE_IMPLEMENTATION)

if __name__ == "__main__":
    print(get_reference_answer())
