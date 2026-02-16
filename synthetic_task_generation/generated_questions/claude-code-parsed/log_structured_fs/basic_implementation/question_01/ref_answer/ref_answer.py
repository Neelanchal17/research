#!/usr/bin/env python3
"""
Reference answer for: Basic Implementation Question 1: Inode Map Lookup
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_IMPLEMENTATION = '''
void imap_init(InodeMap *imap, int32_t *storage, size_t max_inodes) {
    imap->entries = storage;
    imap->max_inodes = max_inodes;
    imap->allocated_count = 0;
    for (size_t i = 0; i < max_inodes; i++) {
        imap->entries[i] = INODE_UNMAPPED;
    }
}

int32_t imap_lookup(InodeMap *imap, int inode_num) {
    if (inode_num < 0 || (size_t)inode_num >= imap->max_inodes) {
        return -1;
    }
    return imap->entries[inode_num];
}

bool imap_update(InodeMap *imap, int inode_num, int32_t disk_addr) {
    if (inode_num < 0 || (size_t)inode_num >= imap->max_inodes) {
        return false;
    }
    if (imap->entries[inode_num] == INODE_UNMAPPED && disk_addr != INODE_UNMAPPED) {
        imap->allocated_count++;
    } else if (imap->entries[inode_num] != INODE_UNMAPPED && disk_addr == INODE_UNMAPPED) {
        imap->allocated_count--;
    }
    imap->entries[inode_num] = disk_addr;
    return true;
}

int imap_allocate(InodeMap *imap) {
    for (size_t i = 0; i < imap->max_inodes; i++) {
        if (imap->entries[i] == INODE_UNMAPPED) {
            imap->entries[i] = 0;  /* Mark as allocated with address 0 */
            imap->allocated_count++;
            return (int)i;
        }
    }
    return -1;
}

bool imap_free(InodeMap *imap, int inode_num) {
    if (inode_num < 0 || (size_t)inode_num >= imap->max_inodes) {
        return false;
    }
    if (imap->entries[inode_num] != INODE_UNMAPPED) {
        imap->entries[inode_num] = INODE_UNMAPPED;
        imap->allocated_count--;
        return true;
    }
    return false;
}

size_t imap_get_allocated_count(InodeMap *imap) {
    return imap->allocated_count;
}
'''

def get_reference_answer() -> str:
    return REFERENCE_IMPLEMENTATION

def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=REFERENCE_IMPLEMENTATION)

if __name__ == "__main__":
    print(get_reference_answer())
