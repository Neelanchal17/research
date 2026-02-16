#!/usr/bin/env python3
"""
Reference answer for: Basic Implementation Question 8: Versioned Inode Map
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_IMPLEMENTATION = '''
void vimap_init(VersionedImap *vim, InodeEntry *storage, size_t max_inodes) {
    vim->entries = storage;
    vim->max_inodes = max_inodes;

    for (size_t i = 0; i < max_inodes; i++) {
        vim->entries[i].addr = -1;
        vim->entries[i].version = 0;
    }
}

int vimap_allocate(VersionedImap *vim, uint32_t *version_out) {
    for (size_t i = 0; i < vim->max_inodes; i++) {
        if (vim->entries[i].addr == -1 && vim->entries[i].version == 0) {
            vim->entries[i].version = 1;
            vim->entries[i].addr = 0;  /* Mark as allocated but no address yet */
            *version_out = 1;
            return (int)i;
        }
    }
    return -1;
}

uint32_t vimap_update(VersionedImap *vim, int inode_num, int32_t new_addr) {
    if (inode_num < 0 || (size_t)inode_num >= vim->max_inodes) {
        return 0;
    }

    if (vim->entries[inode_num].version == 0) {
        return 0;  /* Inode not allocated */
    }

    vim->entries[inode_num].addr = new_addr;
    vim->entries[inode_num].version++;

    return vim->entries[inode_num].version;
}

uint32_t vimap_get_info(VersionedImap *vim, int inode_num, int32_t *addr_out) {
    if (inode_num < 0 || (size_t)inode_num >= vim->max_inodes) {
        return 0;
    }

    *addr_out = vim->entries[inode_num].addr;
    return vim->entries[inode_num].version;
}

bool vimap_free(VersionedImap *vim, int inode_num) {
    if (inode_num < 0 || (size_t)inode_num >= vim->max_inodes) {
        return false;
    }

    if (vim->entries[inode_num].version == 0) {
        return false;  /* Not allocated */
    }

    vim->entries[inode_num].addr = -1;
    /* Version is kept, not reset */

    return true;
}

bool vimap_is_version_current(VersionedImap *vim, int inode_num, uint32_t version) {
    if (inode_num < 0 || (size_t)inode_num >= vim->max_inodes) {
        return false;
    }

    return vim->entries[inode_num].version == version;
}

int vimap_check_liveness(VersionedImap *vim, int inode_num, uint32_t version, int32_t block_addr) {
    if (inode_num < 0 || (size_t)inode_num >= vim->max_inodes) {
        return 2;  /* DEAD_DELETED - inode doesn\'t exist */
    }

    InodeEntry *entry = &vim->entries[inode_num];

    if (entry->version == 0 || entry->addr == -1) {
        return 2;  /* DEAD_DELETED */
    }

    if (entry->version != version) {
        return 1;  /* DEAD_VERSION */
    }

    /* Version matches and inode is valid */
    return 0;  /* LIVE */
}
'''

def get_reference_answer() -> str:
    return REFERENCE_IMPLEMENTATION

def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=REFERENCE_IMPLEMENTATION)

if __name__ == "__main__":
    print(get_reference_answer())
