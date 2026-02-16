#!/usr/bin/env python3
"""
Reference answer for: FSCK Bitmap Checker Implementation
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_IMPLEMENTATION = '''
void bitmap_checker_init(BitmapChecker *bc, int total_blocks) {
    bc->total_blocks = total_blocks;
    memset(bc->bitmap, 0, sizeof(bc->bitmap));
    memset(bc->block_usage, 0, sizeof(bc->block_usage));
    bc->leak_count = 0;
    bc->orphan_count = 0;
    bc->dup_count = 0;
}

void bitmap_checker_set_bitmap(BitmapChecker *bc, int block_id, bool allocated) {
    if (block_id >= 0 && block_id < bc->total_blocks) {
        bc->bitmap[block_id] = allocated;
    }
}

void bitmap_checker_mark_in_use(BitmapChecker *bc, int block_id, int inode_id) {
    if (block_id >= 0 && block_id < bc->total_blocks) {
        bc->block_usage[block_id]++;
    }
}

bool bitmap_checker_check(BitmapChecker *bc) {
    bc->leak_count = 0;
    bc->orphan_count = 0;
    bc->dup_count = 0;

    for (int i = 0; i < bc->total_blocks; i++) {
        bool in_bitmap = bc->bitmap[i];
        int usage = bc->block_usage[i];

        if (!in_bitmap && usage > 0) {
            bc->leak_count++;  // Block used but not marked allocated
        }
        if (in_bitmap && usage == 0) {
            bc->orphan_count++;  // Block allocated but not used
        }
        if (usage > 1) {
            bc->dup_count++;  // Block referenced by multiple inodes
        }
    }

    return (bc->leak_count == 0 && bc->orphan_count == 0 && bc->dup_count == 0);
}

int bitmap_checker_fix(BitmapChecker *bc) {
    int fixed = 0;
    for (int i = 0; i < bc->total_blocks; i++) {
        if (!bc->bitmap[i] && bc->block_usage[i] > 0) {
            bc->bitmap[i] = true;
            fixed++;
        }
        if (bc->bitmap[i] && bc->block_usage[i] == 0) {
            bc->bitmap[i] = false;
            fixed++;
        }
    }
    return fixed;
}
'''

def get_reference_answer() -> str:
    return REFERENCE_IMPLEMENTATION

def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=REFERENCE_IMPLEMENTATION)

if __name__ == "__main__":
    print(get_reference_answer())
