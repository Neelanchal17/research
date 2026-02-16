#!/usr/bin/env python3
"""
Reference answer for: New Feature Development Question 12: Segment Defragmentation
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_IMPLEMENTATION = '''
void defrag_init(DefragContext *dc) {
    dc->num_files = 0;
    dc->next_block = 1000;  /* Start allocating from block 1000 */

    for (int i = 0; i < MAX_FILES; i++) {
        dc->files[i].block_count = 0;
        for (int j = 0; j < MAX_BLOCKS; j++) {
            dc->files[i].blocks[j] = -1;
        }
    }
}

bool defrag_add_file(DefragContext *dc, int file_id, int32_t *blocks, int count) {
    if (file_id < 0 || file_id >= MAX_FILES) {
        return false;
    }

    if (count > MAX_BLOCKS) {
        count = MAX_BLOCKS;
    }

    dc->files[file_id].block_count = count;
    for (int i = 0; i < count; i++) {
        dc->files[file_id].blocks[i] = blocks[i];
    }

    if (file_id >= dc->num_files) {
        dc->num_files = file_id + 1;
    }

    return true;
}

int defrag_get_fragmentation(DefragContext *dc, int file_id) {
    if (file_id < 0 || file_id >= dc->num_files) {
        return 0;
    }

    FileLayout *file = &dc->files[file_id];
    if (file->block_count <= 1) {
        return 0;
    }

    /* Count non-contiguous transitions */
    int gaps = 0;
    for (int i = 1; i < file->block_count; i++) {
        if (file->blocks[i] != file->blocks[i-1] + 1) {
            gaps++;
        }
    }

    /* Fragmentation score: 0 if contiguous, scale to 100 based on gaps */
    /* Max possible gaps = block_count - 1 */
    return (gaps * 100) / (file->block_count - 1);
}

bool defrag_is_contiguous(DefragContext *dc, int file_id) {
    if (file_id < 0 || file_id >= dc->num_files) {
        return true;
    }

    FileLayout *file = &dc->files[file_id];
    if (file->block_count <= 1) {
        return true;
    }

    for (int i = 1; i < file->block_count; i++) {
        if (file->blocks[i] != file->blocks[i-1] + 1) {
            return false;
        }
    }

    return true;
}

int32_t defrag_file(DefragContext *dc, int file_id) {
    if (file_id < 0 || file_id >= dc->num_files) {
        return -1;
    }

    FileLayout *file = &dc->files[file_id];
    if (file->block_count == 0) {
        return -1;
    }

    /* Allocate contiguous blocks */
    int32_t first_block = dc->next_block;
    for (int i = 0; i < file->block_count; i++) {
        file->blocks[i] = dc->next_block++;
    }

    return first_block;
}

int defrag_get_avg_fragmentation(DefragContext *dc) {
    if (dc->num_files == 0) {
        return 0;
    }

    int total = 0;
    for (int i = 0; i < dc->num_files; i++) {
        total += defrag_get_fragmentation(dc, i);
    }

    return total / dc->num_files;
}
'''

def get_reference_answer() -> str:
    return REFERENCE_IMPLEMENTATION

def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=REFERENCE_IMPLEMENTATION)

if __name__ == "__main__":
    print(get_reference_answer())
