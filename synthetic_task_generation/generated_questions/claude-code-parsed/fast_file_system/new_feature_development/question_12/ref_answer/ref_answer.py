#!/usr/bin/env python3
"""
Reference answer for: New Feature Development Question 12: Inline Data for Small Files

Answer Derivation:
Inline data stores small files within the inode, reusing block pointer space. Automatic promotion occurs when files grow. Truncation can optionally demote files back to inline storage.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure


def get_reference_answer() -> str:
    """Return the reference answer."""
    return """
/* Helper function to find inline data entry by inode */
static struct ext4_inline_data* find_inline_entry(struct ext4_inline_manager *im, u32 inode) {
    for (u32 i = 0; i < im->file_count; i++) {
        if (im->inline_files[i].inode == inode) {
            return &im->inline_files[i];
        }
    }
    return NULL;
}

/*
 * ext4_inline_is_candidate - Check if inode can use inline data
 * @im: Inline data manager
 * @inode: Inode number to check
 *
 * Returns 1 if the inode is a candidate for inline data, 0 otherwise.
 * An inode is a candidate if it doesn't already exist or if it exists
 * and is still using inline storage.
 */
int ext4_inline_is_candidate(struct ext4_inline_manager *im, u32 inode) {
    if (!im) return 0;

    struct ext4_inline_data *entry = find_inline_entry(im, inode);
    if (entry == NULL) {
        /* New inode - it's a candidate */
        return 1;
    }
    /* Existing entry - candidate only if still inline */
    return entry->is_inline ? 1 : 0;
}

/*
 * ext4_inline_create - Create a new file with inline data
 * @im: Inline data manager
 * @inode: Inode number for the new file
 * @data: Initial data to store
 * @size: Size of initial data
 *
 * Returns 0 on success, -EINVAL for invalid params, -ENOSPC if no space.
 */
int ext4_inline_create(struct ext4_inline_manager *im, u32 inode,
                       const u8 *data, u32 size) {
    if (!im || !data) return -EINVAL;
    if (size > im->max_inline_size) return -EINVAL;
    if (im->file_count >= MAX_INLINE_FILES) return -ENOSPC;

    /* Check if inode already exists */
    if (find_inline_entry(im, inode) != NULL) {
        return -EINVAL;
    }

    /* Create new entry */
    struct ext4_inline_data *entry = &im->inline_files[im->file_count];
    entry->inode = inode;
    entry->size = (u16)size;
    entry->is_inline = 1;
    memset(entry->data, 0, EXT4_MAX_INLINE_DATA_64);
    memcpy(entry->data, data, size);

    im->file_count++;
    return 0;
}

/*
 * ext4_inline_read - Read data from inline file
 * @im: Inline data manager
 * @inode: Inode number to read from
 * @offset: Offset within file to start reading
 * @buf: Buffer to store read data
 * @size: Number of bytes to read
 *
 * Returns number of bytes read on success, -ENOENT if not found,
 * -EINVAL for invalid params.
 */
int ext4_inline_read(struct ext4_inline_manager *im, u32 inode,
                     u32 offset, u8 *buf, u32 size) {
    if (!im || !buf) return -EINVAL;

    struct ext4_inline_data *entry = find_inline_entry(im, inode);
    if (entry == NULL) {
        return -ENOENT;
    }

    /* Check if file is still inline */
    if (!entry->is_inline) {
        /* Would need to read from regular blocks - not implemented here */
        return -EINVAL;
    }

    /* Handle offset beyond file size */
    if (offset >= entry->size) {
        return 0;
    }

    /* Calculate actual bytes to read */
    u32 available = entry->size - offset;
    u32 to_read = (size < available) ? size : available;

    memcpy(buf, entry->data + offset, to_read);
    return (int)to_read;
}

/*
 * ext4_inline_write - Write data to inline file
 * @im: Inline data manager
 * @inode: Inode number to write to
 * @offset: Offset within file to start writing
 * @data: Data to write
 * @size: Number of bytes to write
 *
 * Returns number of bytes written on success. If the write would exceed
 * max inline size, promotes to regular blocks and returns -EFBIG.
 */
int ext4_inline_write(struct ext4_inline_manager *im, u32 inode,
                      u32 offset, const u8 *data, u32 size) {
    if (!im || !data) return -EINVAL;

    struct ext4_inline_data *entry = find_inline_entry(im, inode);
    if (entry == NULL) {
        return -ENOENT;
    }

    if (!entry->is_inline) {
        /* File has been promoted - would write to regular blocks */
        return -EINVAL;
    }

    /* Check if write would exceed max inline size */
    u32 new_size = offset + size;
    if (new_size > im->max_inline_size) {
        /* Need to promote to regular blocks */
        ext4_inline_promote(im, inode);
        return -EFBIG;
    }

    /* Perform the write */
    memcpy(entry->data + offset, data, size);

    /* Update size if we extended the file */
    if (new_size > entry->size) {
        entry->size = (u16)new_size;
    }

    return (int)size;
}

/*
 * ext4_inline_promote - Convert inline file to regular block storage
 * @im: Inline data manager
 * @inode: Inode number to promote
 *
 * Returns 0 on success, -ENOENT if not found.
 * After promotion, the file's is_inline flag is set to 0.
 */
int ext4_inline_promote(struct ext4_inline_manager *im, u32 inode) {
    if (!im) return -EINVAL;

    struct ext4_inline_data *entry = find_inline_entry(im, inode);
    if (entry == NULL) {
        return -ENOENT;
    }

    if (!entry->is_inline) {
        /* Already promoted */
        return 0;
    }

    /*
     * In a real implementation, this would:
     * 1. Allocate data blocks for the file
     * 2. Copy inline data to the new blocks
     * 3. Update inode block pointers
     * 4. Clear the inline flag
     *
     * For this simulation, we just clear the inline flag.
     * The data remains in our structure but would be in blocks.
     */
    entry->is_inline = 0;

    return 0;
}
"""


def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=get_reference_answer())


if __name__ == "__main__":
    print(get_reference_answer())
