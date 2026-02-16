#!/usr/bin/env python3
"""
Reference answer for: Basic Implementation Question 2: Read/Write with File Offset

This file contains the reference implementation that passes all tests.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure


def get_reference_answer() -> str:
    """Return the reference answer as C code."""
    return """
/* Initialize file handle with empty file */
void file_init(file_handle_t *fh, int flags) {
    memset(fh->data, 0, MAX_FILE_SIZE);
    fh->size = 0;
    fh->offset = 0;
    fh->flags = flags;
}

/* Read up to count bytes from file into buf.
 * Returns number of bytes read, 0 at EOF, -1 on error.
 * Updates offset after read.
 */
ssize_t file_read(file_handle_t *fh, void *buf, size_t count) {
    /* Check if file is opened for reading (O_RDONLY=0 or O_RDWR=2) */
    if (fh->flags == 1) {  /* O_WRONLY */
        return -1;
    }

    /* Check for EOF */
    if (fh->offset >= fh->size) {
        return 0;
    }

    /* Calculate how many bytes we can actually read */
    size_t available = fh->size - fh->offset;
    size_t to_read = (count < available) ? count : available;

    /* Copy data to buffer */
    memcpy(buf, fh->data + fh->offset, to_read);
    fh->offset += to_read;

    return (ssize_t)to_read;
}

/* Write count bytes from buf to file.
 * Returns number of bytes written, -1 on error.
 * Extends file if writing past current size.
 * Updates offset after write.
 */
ssize_t file_write(file_handle_t *fh, const void *buf, size_t count) {
    /* Check if file is opened for writing (O_WRONLY=1 or O_RDWR=2) */
    if (fh->flags == 0) {  /* O_RDONLY */
        return -1;
    }

    /* Check if write would exceed max file size */
    if (fh->offset + count > MAX_FILE_SIZE) {
        count = MAX_FILE_SIZE - fh->offset;
    }

    if (count == 0) {
        return 0;
    }

    /* Copy data from buffer */
    memcpy(fh->data + fh->offset, buf, count);
    fh->offset += count;

    /* Extend file size if needed */
    if (fh->offset > fh->size) {
        fh->size = fh->offset;
    }

    return (ssize_t)count;
}

/* Seek to position in file.
 * whence: 0=SEEK_SET, 1=SEEK_CUR, 2=SEEK_END
 * Returns new offset, -1 on error.
 */
off_t file_seek(file_handle_t *fh, off_t offset, int whence) {
    off_t new_offset;

    switch (whence) {
        case 0:  /* SEEK_SET */
            new_offset = offset;
            break;
        case 1:  /* SEEK_CUR */
            new_offset = (off_t)fh->offset + offset;
            break;
        case 2:  /* SEEK_END */
            new_offset = (off_t)fh->size + offset;
            break;
        default:
            return -1;
    }

    if (new_offset < 0) {
        return -1;
    }

    if (new_offset > MAX_FILE_SIZE) {
        new_offset = MAX_FILE_SIZE;
    }

    fh->offset = (size_t)new_offset;
    return new_offset;
}

/* Get current file offset */
off_t file_tell(file_handle_t *fh) {
    return (off_t)fh->offset;
}
"""


def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=get_reference_answer())

if __name__ == "__main__":
    print(get_reference_answer())
