#!/usr/bin/env python3
"""
Reference answer for: New Feature Development Question 5: Symbolic Link Support

This file contains the reference implementation that passes all tests.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure


def get_reference_answer() -> str:
    """Return the reference answer as C code."""
    return """
void symlink_init(struct symlink_fs *fs) {
    fs->inode_count = 0;
    for (int i = 0; i < MAX_INODES; i++) {
        fs->inodes[i].is_symlink = false;
        fs->inodes[i].link_target[0] = '\\0';
        fs->inodes[i].size = 0;
    }
}

int symlink_create(struct symlink_fs *fs, int inode, const char *target) {
    if (inode < 0 || inode >= MAX_INODES) return -1;
    fs->inodes[inode].is_symlink = true;
    strncpy(fs->inodes[inode].link_target, target, MAX_PATH - 1);
    fs->inodes[inode].link_target[MAX_PATH - 1] = '\\0';
    fs->inodes[inode].size = strlen(target);
    return 0;
}

int symlink_resolve(struct symlink_fs *fs, int inode, char *resolved, int max_len) {
    if (inode < 0 || inode >= MAX_INODES) return -1;
    if (!fs->inodes[inode].is_symlink) {
        snprintf(resolved, max_len, "%d", inode);
        return 0;
    }
    strncpy(resolved, fs->inodes[inode].link_target, max_len - 1);
    resolved[max_len - 1] = '\\0';
    return 0;
}

bool symlink_is_link(struct symlink_fs *fs, int inode) {
    if (inode < 0 || inode >= MAX_INODES) return false;
    return fs->inodes[inode].is_symlink;
}

int symlink_readlink(struct symlink_fs *fs, int inode, char *buf, int buflen) {
    if (inode < 0 || inode >= MAX_INODES) return -1;
    if (!fs->inodes[inode].is_symlink) return -1;
    int len = strlen(fs->inodes[inode].link_target);
    if (len >= buflen) len = buflen - 1;
    memcpy(buf, fs->inodes[inode].link_target, len);
    buf[len] = '\\0';
    return len;
}
"""


def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=get_reference_answer())

if __name__ == "__main__":
    print(get_reference_answer())
