#!/usr/bin/env python3
"""
Reference answer for: Flash SSD Basic Implementation - Question 09
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_IMPLEMENTATION = '''
void hybrid_ftl_init(HybridFTL *ftl, int num_data_blocks, int num_log_blocks, int pages_per_block) {
    ftl->num_data_blocks = num_data_blocks;
    ftl->num_log_blocks = num_log_blocks;
    ftl->pages_per_block = pages_per_block;
    ftl->log_write_ptr = 0;
    ftl->total_log_pages = num_log_blocks * pages_per_block;

    // Allocate data blocks
    ftl->data_blocks = (char ***)malloc(num_data_blocks * sizeof(char **));
    for (int b = 0; b < num_data_blocks; b++) {
        ftl->data_blocks[b] = (char **)malloc(pages_per_block * sizeof(char *));
        for (int p = 0; p < pages_per_block; p++) {
            ftl->data_blocks[b][p] = NULL;
        }
    }

    // Allocate log blocks
    ftl->log_blocks = (char ***)malloc(num_log_blocks * sizeof(char **));
    for (int b = 0; b < num_log_blocks; b++) {
        ftl->log_blocks[b] = (char **)malloc(pages_per_block * sizeof(char *));
        for (int p = 0; p < pages_per_block; p++) {
            ftl->log_blocks[b][p] = (char *)malloc(MAX_DATA_LEN);
            ftl->log_blocks[b][p][0] = '\\0';
        }
    }

    // Log metadata
    ftl->log_lba = (int *)malloc(ftl->total_log_pages * sizeof(int));
    ftl->log_offset = (int *)malloc(ftl->total_log_pages * sizeof(int));
    for (int i = 0; i < ftl->total_log_pages; i++) {
        ftl->log_lba[i] = -1;
        ftl->log_offset[i] = -1;
    }
}

bool hybrid_ftl_write(HybridFTL *ftl, int logical_block, int page_offset, const char *data) {
    if (logical_block < 0 || logical_block >= ftl->num_data_blocks ||
        page_offset < 0 || page_offset >= ftl->pages_per_block) {
        return false;
    }

    if (ftl->log_write_ptr >= ftl->total_log_pages) {
        return false;  // Log full
    }

    // Write to log block
    int log_block = ftl->log_write_ptr / ftl->pages_per_block;
    int log_page = ftl->log_write_ptr % ftl->pages_per_block;

    strncpy(ftl->log_blocks[log_block][log_page], data, MAX_DATA_LEN - 1);
    ftl->log_blocks[log_block][log_page][MAX_DATA_LEN - 1] = '\\0';
    ftl->log_lba[ftl->log_write_ptr] = logical_block;
    ftl->log_offset[ftl->log_write_ptr] = page_offset;
    ftl->log_write_ptr++;

    return true;
}

char* hybrid_ftl_read(HybridFTL *ftl, int logical_block, int page_offset) {
    if (logical_block < 0 || logical_block >= ftl->num_data_blocks ||
        page_offset < 0 || page_offset >= ftl->pages_per_block) {
        return NULL;
    }

    // Search log blocks from newest to oldest
    for (int i = ftl->log_write_ptr - 1; i >= 0; i--) {
        if (ftl->log_lba[i] == logical_block && ftl->log_offset[i] == page_offset) {
            int log_block = i / ftl->pages_per_block;
            int log_page = i % ftl->pages_per_block;
            return ftl->log_blocks[log_block][log_page];
        }
    }

    // Check data block
    if (ftl->data_blocks[logical_block][page_offset] != NULL) {
        return ftl->data_blocks[logical_block][page_offset];
    }

    return NULL;
}

int hybrid_ftl_merge(HybridFTL *ftl, int logical_block) {
    // Simplified merge: just clear log entries for this block
    int merged = 0;
    for (int i = 0; i < ftl->log_write_ptr; i++) {
        if (ftl->log_lba[i] == logical_block) {
            merged++;
        }
    }
    return merged;
}

double hybrid_ftl_get_log_usage(HybridFTL *ftl) {
    return (double)ftl->log_write_ptr / (double)ftl->total_log_pages;
}

bool hybrid_ftl_needs_merge(HybridFTL *ftl) {
    return hybrid_ftl_get_log_usage(ftl) > 0.8;
}

void hybrid_ftl_destroy(HybridFTL *ftl) {
    for (int b = 0; b < ftl->num_data_blocks; b++) {
        for (int p = 0; p < ftl->pages_per_block; p++) {
            if (ftl->data_blocks[b][p]) free(ftl->data_blocks[b][p]);
        }
        free(ftl->data_blocks[b]);
    }
    free(ftl->data_blocks);

    for (int b = 0; b < ftl->num_log_blocks; b++) {
        for (int p = 0; p < ftl->pages_per_block; p++) {
            free(ftl->log_blocks[b][p]);
        }
        free(ftl->log_blocks[b]);
    }
    free(ftl->log_blocks);

    free(ftl->log_lba);
    free(ftl->log_offset);
}
'''

def get_reference_answer() -> str:
    """Return the reference implementation."""
    return REFERENCE_IMPLEMENTATION


def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=REFERENCE_IMPLEMENTATION)

if __name__ == "__main__":
    print(get_reference_answer())
