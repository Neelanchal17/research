#!/usr/bin/env python3
"""
Reference answer for: New Feature Development Question 2: Dynamic Large-File Threshold

Answer Derivation:
Dynamic threshold adapts to file size distribution. Hysteresis prevents oscillation, per-directory overrides enable specialization.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure


def get_reference_answer() -> str:
    """Return the reference answer."""
    return '''
void ext4_init_dynamic_threshold(struct ext4_dynamic_threshold *dt) {
    dt->current_threshold = EXT4_DEFAULT_LARGEFILE_THRESHOLD;
    dt->file_size_sum = 0;
    dt->file_count = 0;
    dt->last_adjustment_time = 0;
}

void ext4_sample_file_size(struct ext4_dynamic_threshold *dt, u64 size) {
    dt->file_size_sum += (u32)size;
    dt->file_count++;
}

u32 ext4_calculate_threshold(struct ext4_dynamic_threshold *dt) {
    if (dt->file_count == 0) {
        return dt->current_threshold;
    }

    u32 avg_size = dt->file_size_sum / dt->file_count;
    u32 old_threshold = dt->current_threshold;

    /* Apply hysteresis: only adjust if change exceeds 20% */
    int diff = (int)avg_size - (int)old_threshold;
    if (diff < 0) diff = -diff;

    if ((diff * 100) / old_threshold > EXT4_THRESHOLD_HYSTERESIS) {
        u32 new_threshold = avg_size;

        /* Clamp to bounds */
        if (new_threshold < EXT4_MIN_THRESHOLD) {
            new_threshold = EXT4_MIN_THRESHOLD;
        }
        if (new_threshold > EXT4_MAX_THRESHOLD) {
            new_threshold = EXT4_MAX_THRESHOLD;
        }

        dt->current_threshold = new_threshold;
    }

    return dt->current_threshold;
}

u32 ext4_get_threshold_for_inode(struct ext4_dynamic_threshold *dt,
                                  u32 parent_dir, struct ext4_dir_threshold *dir_overrides,
                                  int num_overrides) {
    /* Check for directory-specific override */
    for (int i = 0; i < num_overrides; i++) {
        if (dir_overrides[i].d_ino == parent_dir) {
            return dir_overrides[i].d_threshold;
        }
    }

    /* Return current dynamic threshold */
    return dt->current_threshold;
}

int ext4_should_spread_file(struct ext4_dynamic_threshold *dt,
                            u64 file_size, u32 parent_dir,
                            struct ext4_dir_threshold *dir_overrides,
                            int num_overrides) {
    u32 threshold = ext4_get_threshold_for_inode(dt, parent_dir, dir_overrides, num_overrides);

    if (file_size > threshold) {
        return 1;  /* Should spread across block groups */
    }
    return 0;  /* Keep in single block group */
}
'''


def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=get_reference_answer())


if __name__ == "__main__":
    print(get_reference_answer())
