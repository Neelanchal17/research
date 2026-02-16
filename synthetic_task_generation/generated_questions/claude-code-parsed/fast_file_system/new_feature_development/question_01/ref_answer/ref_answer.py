#!/usr/bin/env python3
"""
Reference answer for: Adaptive Block Group Sizing (ext4 flex_bg)
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_IMPLEMENTATION = '''
void ext4_flex_bg_init(struct ext4_adaptive_bg *abg, u32 total_groups) {
    abg->s_log_groups_per_flex = 3;  /* Default 8 groups per flex */
    u32 groups_per_flex = 1 << abg->s_log_groups_per_flex;
    abg->s_flex_groups_count = (total_groups + groups_per_flex - 1) / groups_per_flex;
    abg->flex_groups = calloc(abg->s_flex_groups_count, sizeof(struct ext4_flex_group));
    abg->s_blocks_per_group = 32768;
    for (u32 i = 0; i < abg->s_flex_groups_count; i++) {
        abg->flex_groups[i].free_clusters = 8000;
        abg->flex_groups[i].free_inodes = 2048;
        abg->flex_groups[i].used_dirs = 0;
    }
}

u32 ext4_calculate_optimal_flex_size(u64 device_sectors) {
    if (device_sectors < 2000000) return EXT4_FLEX_SIZE_SMALL;
    if (device_sectors < 50000000) return EXT4_FLEX_SIZE_MEDIUM;
    return EXT4_FLEX_SIZE_LARGE;
}

int ext4_alloc_in_flex_group(struct ext4_adaptive_bg *abg, u32 flex_group, u32 count) {
    if (abg->flex_groups == NULL || abg->s_flex_groups_count == 0) return -1;
    if (flex_group >= abg->s_flex_groups_count) return -1;
    struct ext4_flex_group *fg = &abg->flex_groups[flex_group];
    if (fg->free_clusters < (int64_t)count) return -1;
    fg->free_clusters -= count;
    return count;
}

void ext4_adapt_flex_size(struct ext4_adaptive_bg *abg, u32 new_log_size) {
    if (new_log_size > 5) new_log_size = 5;
    abg->s_log_groups_per_flex = new_log_size;
}
'''

def get_reference_answer() -> str:
    return REFERENCE_IMPLEMENTATION

def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=REFERENCE_IMPLEMENTATION)

if __name__ == "__main__":
    print(get_reference_answer())
