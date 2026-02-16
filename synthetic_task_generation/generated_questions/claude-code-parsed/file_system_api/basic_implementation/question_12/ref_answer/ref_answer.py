#!/usr/bin/env python3
"""
Reference answer for: Basic Implementation Question 12: File Stat Structure

This file contains the reference implementation that passes all tests.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure


def get_reference_answer() -> str:
    """Return the reference answer as C code."""
    return """
/* Initialize stat structure with default values */
void stat_init(file_stat_t *st) {
    st->st_dev = 0;
    st->st_ino = 0;
    st->st_mode = 0;
    st->st_nlink = 1;
    st->st_uid = 0;
    st->st_gid = 0;
    st->st_rdev = 0;
    st->st_size = 0;
    st->st_blksize = 4096;
    st->st_blocks = 0;
    st->st_atime = time(NULL);
    st->st_mtime = time(NULL);
    st->st_ctime = time(NULL);
}

/* Check if file is regular file */
bool S_ISREG(uint32_t mode) {
    return (mode & 0170000) == S_IFREG;
}

/* Check if file is directory */
bool S_ISDIR(uint32_t mode) {
    return (mode & 0170000) == S_IFDIR;
}

/* Check if file is symbolic link */
bool S_ISLNK(uint32_t mode) {
    return (mode & 0170000) == S_IFLNK;
}

/* Check if file is block device */
bool S_ISBLK(uint32_t mode) {
    return (mode & 0170000) == S_IFBLK;
}

/* Check if file is character device */
bool S_ISCHR(uint32_t mode) {
    return (mode & 0170000) == S_IFCHR;
}

/* Get file type from mode */
uint32_t S_IFMT(uint32_t mode) {
    return mode & 0170000;
}

/* Get permission bits from mode */
uint32_t S_IPERMS(uint32_t mode) {
    return mode & 0777;
}

/* Calculate number of 512-byte blocks from size */
int64_t size_to_blocks(int64_t size) {
    if (size == 0) return 0;
    return (size + 511) / 512;
}
"""


def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=get_reference_answer())

if __name__ == "__main__":
    print(get_reference_answer())
