#!/usr/bin/env python3
"""
Reference answer for: Basic Implementation Question 12: LFS Directory Entry Management
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_IMPLEMENTATION = '''
void dir_init(LFSDirectory *dir, int32_t inode_num) {
    dir->dir_inode = inode_num;
    dir->count = 0;

    for (size_t i = 0; i < MAX_ENTRIES; i++) {
        dir->entries[i].valid = false;
        dir->entries[i].name[0] = 0;
        dir->entries[i].inode_num = -1;
    }
}

bool dir_add(LFSDirectory *dir, const char *name, int32_t inode) {
    /* Check if entry already exists */
    if (dir_lookup(dir, name) != -1) {
        return false;
    }

    /* Find empty slot */
    for (size_t i = 0; i < MAX_ENTRIES; i++) {
        if (!dir->entries[i].valid) {
            strncpy(dir->entries[i].name, name, MAX_NAME_LEN);
            dir->entries[i].name[MAX_NAME_LEN] = 0;
            dir->entries[i].inode_num = inode;
            dir->entries[i].valid = true;
            dir->count++;
            return true;
        }
    }

    return false;  /* No space */
}

int32_t dir_remove(LFSDirectory *dir, const char *name) {
    for (size_t i = 0; i < MAX_ENTRIES; i++) {
        if (dir->entries[i].valid && strcmp(dir->entries[i].name, name) == 0) {
            int32_t inode = dir->entries[i].inode_num;
            dir->entries[i].valid = false;
            dir->entries[i].name[0] = 0;
            dir->entries[i].inode_num = -1;
            dir->count--;
            return inode;
        }
    }
    return -1;
}

int32_t dir_lookup(LFSDirectory *dir, const char *name) {
    for (size_t i = 0; i < MAX_ENTRIES; i++) {
        if (dir->entries[i].valid && strcmp(dir->entries[i].name, name) == 0) {
            return dir->entries[i].inode_num;
        }
    }
    return -1;
}

bool dir_rename(LFSDirectory *dir, const char *old_name, const char *new_name) {
    /* Check if new name already exists */
    if (dir_lookup(dir, new_name) != -1) {
        return false;
    }

    for (size_t i = 0; i < MAX_ENTRIES; i++) {
        if (dir->entries[i].valid && strcmp(dir->entries[i].name, old_name) == 0) {
            strncpy(dir->entries[i].name, new_name, MAX_NAME_LEN);
            dir->entries[i].name[MAX_NAME_LEN] = 0;
            return true;
        }
    }
    return false;
}

size_t dir_count(LFSDirectory *dir) {
    return dir->count;
}

bool dir_is_empty(LFSDirectory *dir) {
    return dir->count == 0;
}
'''

def get_reference_answer() -> str:
    return REFERENCE_IMPLEMENTATION

def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=REFERENCE_IMPLEMENTATION)

if __name__ == "__main__":
    print(get_reference_answer())
