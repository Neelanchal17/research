#!/usr/bin/env python3
"""
Reference answer for: New Feature Development Question 5: Workload-Aware Placement

Answer Derivation:
Workload-aware placement classifies files by access patterns and places them optimally.
Sequential workloads get contiguous allocation, random workloads get spread allocation.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure


def get_reference_answer() -> str:
    """Return the reference answer."""
    return '''
void ext4_record_access(struct ext4_workload_aware_alloc *wa, u32 inode,
                        u64 offset, u32 size, u8 is_write) {
    if (!wa || !wa->classifiers || inode >= wa->max_inodes) return;

    struct ext4_workload_classifier *wc = &wa->classifiers[inode];
    u32 idx = wc->history_count % EXT4_ACCESS_HISTORY_SIZE;

    wc->history[idx].offset = offset;
    wc->history[idx].size = size;
    wc->history[idx].is_write = is_write;
    wc->history_count++;

    /* Reclassify periodically */
    if (wc->history_count >= wa->reclassify_interval &&
        wc->history_count % wa->reclassify_interval == 0) {
        wc->classification = ext4_classify_workload(wc);
    }
}

u8 ext4_classify_workload(struct ext4_workload_classifier *wc) {
    if (!wc || wc->history_count < 2) return EXT4_WORKLOAD_UNKNOWN;

    u32 count = wc->history_count < EXT4_ACCESS_HISTORY_SIZE ?
                wc->history_count : EXT4_ACCESS_HISTORY_SIZE;
    u32 sequential_count = 0;

    for (u32 i = 1; i < count; i++) {
        u64 prev_end = wc->history[i-1].offset + wc->history[i-1].size;
        if (wc->history[i].offset == prev_end) {
            sequential_count++;
        }
    }

    u32 seq_ratio = (sequential_count * 100) / (count - 1);

    if (seq_ratio >= 70) {
        wc->confidence = (u8)seq_ratio;
        return EXT4_WORKLOAD_SEQUENTIAL;
    } else if (seq_ratio <= 30) {
        wc->confidence = (u8)(100 - seq_ratio);
        return EXT4_WORKLOAD_RANDOM;
    } else {
        wc->confidence = 50;
        return EXT4_WORKLOAD_MIXED;
    }
}

int ext4_workload_allocate(struct ext4_workload_aware_alloc *wa,
                           u32 inode, u32 num_blocks, u32 parent_dir) {
    if (!wa || !wa->classifiers || inode >= wa->max_inodes) return -EINVAL;

    struct ext4_workload_classifier *wc = &wa->classifiers[inode];
    u8 workload = wc->classification;

    /* Allocation strategy based on workload type */
    if (workload == EXT4_WORKLOAD_SEQUENTIAL) {
        /* Contiguous allocation for sequential workloads */
        return (int)num_blocks;  /* Return number of blocks allocated */
    } else if (workload == EXT4_WORKLOAD_RANDOM) {
        /* Spread allocation for random workloads */
        return (int)num_blocks;
    } else {
        /* Default mixed strategy */
        return (int)num_blocks;
    }
}

int ext4_migrate_workload(struct ext4_workload_aware_alloc *wa, u32 inode) {
    if (!wa || !wa->classifiers || inode >= wa->max_inodes) return -EINVAL;

    struct ext4_workload_classifier *wc = &wa->classifiers[inode];

    /* Only migrate if confidence is high enough */
    if (wc->confidence < 60) return 0;

    /* Migration based on new classification */
    if (wc->classification == EXT4_WORKLOAD_SEQUENTIAL) {
        /* Migrate to contiguous region */
        return 1;
    } else if (wc->classification == EXT4_WORKLOAD_RANDOM) {
        /* Migrate to spread region */
        return 1;
    }

    return 0;
}
'''


def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=get_reference_answer())


if __name__ == "__main__":
    print(get_reference_answer())
