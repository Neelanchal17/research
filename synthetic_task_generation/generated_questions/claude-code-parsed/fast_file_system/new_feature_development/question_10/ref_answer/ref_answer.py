#!/usr/bin/env python3
"""
Reference answer for: New Feature Development Question 10: Extent-Based Allocation (ext4 extents)

Answer Derivation:
Extent-based allocation reduces metadata overhead for large files by mapping contiguous
ranges of logical blocks to contiguous physical blocks. This implementation provides:
- ext4_ext_init_tree: Initialize extent tree header with magic number
- ext4_ext_map_blocks: Look up physical block from logical block
- ext4_ext_insert_extent: Add new extent to the tree
- ext4_ext_try_to_merge: Merge adjacent extents if contiguous
- ext4_convert_to_extents: Convert block pointers to extent representation
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure


def get_reference_answer() -> str:
    """Return the reference answer."""
    return '''
/* Helper to get extent array for an inode */
static struct ext4_extent *get_inode_extents(struct ext4_extent_alloc *ea, u32 inode) {
    return &ea->extents[inode * MAX_EXTENTS_PER_INODE];
}

/* Initialize extent tree for an inode */
void ext4_ext_init_tree(struct ext4_extent_alloc *ea, u32 inode) {
    if (inode >= ea->max_inodes) return;

    struct ext4_extent_header *hdr = &ea->trees[inode];
    hdr->eh_magic = EXT4_EXTENT_MAGIC;
    hdr->eh_entries = 0;
    hdr->eh_max = MAX_EXTENTS_PER_INODE;
    hdr->eh_depth = 0;  /* Leaf level */
    hdr->eh_generation = 0;
}

/* Map logical block to physical block */
int ext4_ext_map_blocks(struct ext4_extent_alloc *ea, u32 inode,
                        u32 logical_block, u32 *physical_block) {
    if (inode >= ea->max_inodes || !physical_block) return -EINVAL;

    struct ext4_extent_header *hdr = &ea->trees[inode];
    if (hdr->eh_magic != EXT4_EXTENT_MAGIC) return -EINVAL;

    struct ext4_extent *extents = get_inode_extents(ea, inode);

    /* Search through all extents for this inode */
    for (u16 i = 0; i < hdr->eh_entries; i++) {
        struct ext4_extent *ext = &extents[i];
        u32 start = ext->ee_block;
        u32 end = start + ext->ee_len;

        if (logical_block >= start && logical_block < end) {
            /* Found the extent containing this logical block */
            u32 offset = logical_block - start;
            *physical_block = ext->ee_start_lo + offset;
            return 0;
        }
    }

    /* Block not found in any extent */
    return -ENOENT;
}

/* Insert a new extent */
int ext4_ext_insert_extent(struct ext4_extent_alloc *ea, u32 inode,
                           struct ext4_extent *extent) {
    if (inode >= ea->max_inodes || !extent) return -EINVAL;

    struct ext4_extent_header *hdr = &ea->trees[inode];
    if (hdr->eh_magic != EXT4_EXTENT_MAGIC) return -EINVAL;
    if (hdr->eh_entries >= hdr->eh_max) return -ENOSPC;

    struct ext4_extent *extents = get_inode_extents(ea, inode);

    /* Find insertion position to keep extents sorted by logical block */
    u16 pos = hdr->eh_entries;
    for (u16 i = 0; i < hdr->eh_entries; i++) {
        if (extent->ee_block < extents[i].ee_block) {
            pos = i;
            break;
        }
    }

    /* Shift extents to make room */
    for (u16 i = hdr->eh_entries; i > pos; i--) {
        extents[i] = extents[i - 1];
    }

    /* Insert the new extent */
    extents[pos] = *extent;
    hdr->eh_entries++;

    return 0;
}

/* Try to merge extent with existing adjacent extent */
int ext4_ext_try_to_merge(struct ext4_extent_alloc *ea, u32 inode,
                          struct ext4_extent *extent) {
    if (inode >= ea->max_inodes || !extent) return -EINVAL;

    struct ext4_extent_header *hdr = &ea->trees[inode];
    if (hdr->eh_magic != EXT4_EXTENT_MAGIC) return -EINVAL;

    struct ext4_extent *extents = get_inode_extents(ea, inode);

    /* Try to find an adjacent extent to merge with */
    for (u16 i = 0; i < hdr->eh_entries; i++) {
        struct ext4_extent *existing = &extents[i];

        /* Check if new extent is contiguous after existing */
        u32 existing_end_logical = existing->ee_block + existing->ee_len;
        u32 existing_end_physical = existing->ee_start_lo + existing->ee_len;

        if (extent->ee_block == existing_end_logical &&
            extent->ee_start_lo == existing_end_physical) {
            /* Merge: extend the existing extent */
            u32 new_len = existing->ee_len + extent->ee_len;
            if (new_len <= EXT4_EXT_MAX_LEN) {
                existing->ee_len = new_len;
                return 0;
            }
        }

        /* Check if new extent is contiguous before existing */
        u32 new_end_logical = extent->ee_block + extent->ee_len;
        u32 new_end_physical = extent->ee_start_lo + extent->ee_len;

        if (new_end_logical == existing->ee_block &&
            new_end_physical == existing->ee_start_lo) {
            /* Merge: prepend to existing extent */
            u32 new_len = existing->ee_len + extent->ee_len;
            if (new_len <= EXT4_EXT_MAX_LEN) {
                existing->ee_block = extent->ee_block;
                existing->ee_start_lo = extent->ee_start_lo;
                existing->ee_len = new_len;
                return 0;
            }
        }
    }

    /* Cannot merge, insert as new extent */
    return ext4_ext_insert_extent(ea, inode, extent);
}

/* Convert traditional block pointers to extent format */
int ext4_convert_to_extents(struct ext4_extent_alloc *ea, u32 inode,
                            u32 *block_pointers, u32 count) {
    if (inode >= ea->max_inodes) return -EINVAL;
    if (block_pointers == NULL || count == 0) return 0;  /* Empty list is valid */

    struct ext4_extent_header *hdr = &ea->trees[inode];
    if (hdr->eh_magic != EXT4_EXTENT_MAGIC) return -EINVAL;

    /* Clear existing extents */
    hdr->eh_entries = 0;

    /* Group contiguous blocks into extents */
    u32 extent_start_logical = 0;
    u32 extent_start_physical = block_pointers[0];
    u32 extent_len = 1;

    for (u32 i = 1; i < count; i++) {
        /* Check if this block is contiguous with current extent */
        if (block_pointers[i] == extent_start_physical + extent_len &&
            extent_len < EXT4_EXT_MAX_LEN) {
            extent_len++;
        } else {
            /* Save current extent and start a new one */
            struct ext4_extent ext;
            ext.ee_block = extent_start_logical;
            ext.ee_len = extent_len;
            ext.ee_start_hi = 0;
            ext.ee_start_lo = extent_start_physical;

            int ret = ext4_ext_insert_extent(ea, inode, &ext);
            if (ret != 0) return ret;

            /* Start new extent */
            extent_start_logical = i;
            extent_start_physical = block_pointers[i];
            extent_len = 1;
        }
    }

    /* Insert the final extent */
    struct ext4_extent ext;
    ext.ee_block = extent_start_logical;
    ext.ee_len = extent_len;
    ext.ee_start_hi = 0;
    ext.ee_start_lo = extent_start_physical;

    return ext4_ext_insert_extent(ea, inode, &ext);
}
'''


def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=get_reference_answer())


if __name__ == "__main__":
    print(get_reference_answer())
