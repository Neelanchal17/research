#!/usr/bin/env python3
"""
Reference answer for: Performance Optimization Question 10: Small File Optimization

This file contains the reference implementation that passes all tests.
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure



def get_reference_answer() -> str:
    """Return the reference answer as C code."""
    return """
static int next_block = 1;  /* Simulated block allocator */

void inode_init(struct inode *inode, uint32_t inum) {
    inode->inum = inum;
    inode->size = 0;
    inode->flags = FLAG_INLINE;  /* Start with inline storage */
    inode->block_ptr = 0;
    memset(inode->inline_data, 0, INLINE_MAX);
}

int inode_write(struct inode *inode, const void *data, uint32_t size) {
    if (size <= INLINE_MAX) {
        /* Use inline storage */
        memcpy(inode->inline_data, data, size);
        inode->size = size;
        inode->flags |= FLAG_INLINE;
        inode->block_ptr = 0;
        return 0;
    } else {
        /* Promote to block storage */
        inode->flags &= ~FLAG_INLINE;
        inode->block_ptr = next_block++;
        inode->size = size;
        /* In real implementation, would write data to block */
        return inode->block_ptr;
    }
}

int inode_read(struct inode *inode, void *buf, uint32_t max_size) {
    if (inode->size == 0) return 0;

    uint32_t to_read = inode->size;
    if (to_read > max_size) to_read = max_size;

    if (inode->flags & FLAG_INLINE) {
        memcpy(buf, inode->inline_data, to_read);
    } else {
        /* In real implementation, would read from block */
        memset(buf, 0, to_read);
    }

    return to_read;
}

int inode_truncate(struct inode *inode, uint32_t new_size) {
    if (new_size <= INLINE_MAX) {
        /* Demote to inline storage */
        if (!(inode->flags & FLAG_INLINE) && inode->block_ptr > 0) {
            /* Free block - in real implementation */
            inode->block_ptr = 0;
        }
        inode->flags |= FLAG_INLINE;
        inode->size = new_size;
        /* Clear inline data beyond new size */
        if (new_size < INLINE_MAX) {
            memset(inode->inline_data + new_size, 0, INLINE_MAX - new_size);
        }
    } else {
        inode->size = new_size;
    }
    return 0;
}
"""



def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=get_reference_answer())

if __name__ == "__main__":
    print(get_reference_answer())
