#!/usr/bin/env python3
"""
Reference answer for: Inode Block Group Offset Calculation Error (ext2)
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

MCQ_ANSWER = "B"

REFERENCE_CODE = '''
static size_t dir_used = 0;

/* Round up to next 4-byte boundary */
static inline uint16_t align_rec_len(uint8_t name_len) {
    return (8 + name_len + 3) & ~3;
}

/* Add a directory entry */
int dir_add_entry(struct directory *dir, const char *name, uint32_t inode, uint8_t file_type) {
    uint8_t name_len = strlen(name);
    uint16_t rec_len = align_rec_len(name_len);

    if (dir_used + rec_len > dir->size) return -1;

    struct dirent *de = (struct dirent *)(dir->data + dir_used);
    de->inode = inode;
    de->rec_len = rec_len;
    de->name_len = name_len;
    de->file_type = file_type;
    strncpy(de->name, name, name_len);

    dir_used += rec_len;
    return 0;
}

/* Find a directory entry */
uint32_t dir_find_entry(struct directory *dir, const char *name) {
    size_t offset = 0;
    uint8_t name_len = strlen(name);

    while (offset < dir_used) {
        struct dirent *de = (struct dirent *)(dir->data + offset);
        if (de->inode != 0 && de->name_len == name_len &&
            strncmp(de->name, name, name_len) == 0) {
            return de->inode;
        }
        offset += de->rec_len;
    }
    return 0;  /* Not found */
}

/* Remove a directory entry */
int dir_remove_entry(struct directory *dir, const char *name) {
    size_t offset = 0;
    uint8_t name_len = strlen(name);

    while (offset < dir_used) {
        struct dirent *de = (struct dirent *)(dir->data + offset);
        if (de->inode != 0 && de->name_len == name_len &&
            strncmp(de->name, name, name_len) == 0) {
            de->inode = 0;  /* Mark as deleted */
            return 0;
        }
        offset += de->rec_len;
    }
    return -1;  /* Not found */
}
'''

def get_reference_answer() -> dict:
    """Return the reference answer."""
    return {
        "answer": MCQ_ANSWER,
        "code": REFERENCE_CODE
    }

def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(answer=MCQ_ANSWER, code=REFERENCE_CODE)

if __name__ == "__main__":
    ans = get_reference_answer()
    print(f"MCQ Answer: {ans['answer']}")
    print(f"Reference Code:\n{ans['code']}")
