#!/usr/bin/env python3
"""
Reference answer for: New Feature Development Question 3: Multi-Level Locality Hints

Answer Derivation:
Multi-level hints enable fine-grained placement control with clear precedence (file > directory > filesystem).
Multiple hint types cover common access patterns with graceful fallback.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure


def get_reference_answer() -> str:
    """Return the reference answer."""
    return '''
void ext4_init_multi_level_hints(struct ext4_multi_level_hints *mlh) {
    memset(mlh, 0, sizeof(struct ext4_multi_level_hints));
}

void ext4_set_file_hint(struct ext4_multi_level_hints *mlh, u32 inode,
                        struct ext4_locality_hint *hint) {
    if (mlh->file_hint_count >= MAX_FILE_HINTS) return;
    /* Check if hint for this inode already exists */
    for (u32 i = 0; i < mlh->file_hint_count; i++) {
        if (mlh->file_hint_inodes[i] == inode) {
            mlh->file_hints[i] = *hint;
            return;
        }
    }
    /* Add new hint */
    mlh->file_hint_inodes[mlh->file_hint_count] = inode;
    mlh->file_hints[mlh->file_hint_count] = *hint;
    mlh->file_hint_count++;
}

void ext4_set_dir_hint(struct ext4_multi_level_hints *mlh, u32 dir_inode,
                       struct ext4_locality_hint *hint) {
    if (mlh->dir_hint_count >= MAX_DIR_HINTS) return;
    /* Check if hint for this directory already exists */
    for (u32 i = 0; i < mlh->dir_hint_count; i++) {
        if (mlh->dir_hint_inodes[i] == dir_inode) {
            mlh->dir_hints[i] = *hint;
            return;
        }
    }
    /* Add new hint */
    mlh->dir_hint_inodes[mlh->dir_hint_count] = dir_inode;
    mlh->dir_hints[mlh->dir_hint_count] = *hint;
    mlh->dir_hint_count++;
}

struct ext4_locality_hint *ext4_get_effective_hint(
    struct ext4_multi_level_hints *mlh, u32 inode, u32 parent_dir) {
    /* Precedence: FILE > DIRECTORY > FILESYSTEM */
    for (u32 i = 0; i < mlh->file_hint_count; i++) {
        if (mlh->file_hint_inodes[i] == inode) {
            return &mlh->file_hints[i];
        }
    }
    for (u32 i = 0; i < mlh->dir_hint_count; i++) {
        if (mlh->dir_hint_inodes[i] == parent_dir) {
            return &mlh->dir_hints[i];
        }
    }
    return &mlh->fs_hint;
}

u32 ext4_resolve_allocation_target(struct ext4_multi_level_hints *mlh,
                                   u32 inode, u32 parent_dir, u32 blocks_needed) {
    struct ext4_locality_hint *hint = ext4_get_effective_hint(mlh, inode, parent_dir);
    if (!hint) return 0;

    switch (hint->hint_type) {
        case EXT4_HINT_COLOCATE:
            /* Try to allocate near target inode's group */
            return hint->preferred_group;
        case EXT4_HINT_SEQUENTIAL:
            /* Prefer specified group for contiguous allocation */
            return hint->preferred_group;
        case EXT4_HINT_RANDOM:
            /* Spread allocations - use preferred group as starting point */
            return hint->preferred_group;
        case EXT4_HINT_ISOLATE:
            /* Find isolated group - use preferred or fallback */
            return hint->preferred_group;
        default:
            return 0;
    }
}
'''


def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=get_reference_answer())


if __name__ == "__main__":
    print(get_reference_answer())
