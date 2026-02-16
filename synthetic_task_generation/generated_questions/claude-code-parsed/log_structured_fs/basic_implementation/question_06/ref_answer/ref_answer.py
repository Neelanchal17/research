#!/usr/bin/env python3
"""
Reference answer for: Basic Implementation Question 6: Segment Summary Block
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_IMPLEMENTATION = '''
void summary_init(SegmentSummary *ss, SummaryEntry *storage, size_t capacity, int seg_num) {
    ss->entries = storage;
    ss->capacity = capacity;
    ss->count = 0;
    ss->segment_num = seg_num;
}

bool summary_add(SegmentSummary *ss, int32_t inode, int32_t offset, uint8_t type) {
    if (ss->count >= ss->capacity) {
        return false;
    }

    ss->entries[ss->count].inode_num = inode;
    ss->entries[ss->count].block_offset = offset;
    ss->entries[ss->count].block_type = type;
    ss->count++;

    return true;
}

SummaryEntry* summary_get(SegmentSummary *ss, int block_offset) {
    if (block_offset < 0 || (size_t)block_offset >= ss->count) {
        return NULL;
    }
    return &ss->entries[block_offset];
}

int summary_get_inode_blocks(SegmentSummary *ss, int32_t inode, int *block_offsets, int max_results) {
    int found = 0;

    for (size_t i = 0; i < ss->count && found < max_results; i++) {
        if (ss->entries[i].inode_num == inode) {
            block_offsets[found] = (int)i;
            found++;
        }
    }

    return found;
}

size_t summary_count(SegmentSummary *ss) {
    return ss->count;
}
'''

def get_reference_answer() -> str:
    return REFERENCE_IMPLEMENTATION

def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=REFERENCE_IMPLEMENTATION)

if __name__ == "__main__":
    print(get_reference_answer())
