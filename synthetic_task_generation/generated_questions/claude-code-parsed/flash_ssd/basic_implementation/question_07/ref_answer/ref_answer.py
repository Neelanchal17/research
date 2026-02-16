#!/usr/bin/env python3
"""
Reference answer for: Flash SSD Basic Implementation - Question 07
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_IMPLEMENTATION = '''
void block_ftl_init(BlockLevelFTL *ftl, int num_log_blocks, int num_phys_blocks, int pages_per_block) {
    ftl->num_logical_blocks = num_log_blocks;
    ftl->num_physical_blocks = num_phys_blocks;
    ftl->pages_per_block = pages_per_block;
    ftl->total_flash_writes = 0;
    ftl->host_writes = 0;

    ftl->block_data = (char ***)malloc(num_phys_blocks * sizeof(char **));
    ftl->page_written = (bool **)malloc(num_phys_blocks * sizeof(bool *));
    ftl->block_writes = (int *)malloc(num_phys_blocks * sizeof(int));

    for (int b = 0; b < num_phys_blocks; b++) {
        ftl->block_data[b] = (char **)malloc(pages_per_block * sizeof(char *));
        ftl->page_written[b] = (bool *)malloc(pages_per_block * sizeof(bool));
        ftl->block_writes[b] = 0;
        for (int p = 0; p < pages_per_block; p++) {
            ftl->block_data[b][p] = (char *)malloc(MAX_DATA_LEN);
            ftl->page_written[b][p] = false;
        }
    }
}

bool block_ftl_write_page(BlockLevelFTL *ftl, int logical_block, int page_offset, const char *data) {
    if (logical_block < 0 || logical_block >= ftl->num_logical_blocks ||
        page_offset < 0 || page_offset >= ftl->pages_per_block) {
        return false;
    }

    // Direct mapping: logical block = physical block
    int physical_block = logical_block;

    strncpy(ftl->block_data[physical_block][page_offset], data, MAX_DATA_LEN - 1);
    ftl->block_data[physical_block][page_offset][MAX_DATA_LEN - 1] = '\\0';
    ftl->page_written[physical_block][page_offset] = true;
    ftl->block_writes[physical_block]++;
    ftl->total_flash_writes++;
    ftl->host_writes++;

    return true;
}

char* block_ftl_read_page(BlockLevelFTL *ftl, int logical_block, int page_offset) {
    if (logical_block < 0 || logical_block >= ftl->num_logical_blocks ||
        page_offset < 0 || page_offset >= ftl->pages_per_block) {
        return NULL;
    }

    int physical_block = logical_block;
    if (!ftl->page_written[physical_block][page_offset]) {
        return NULL;
    }

    return ftl->block_data[physical_block][page_offset];
}

int block_ftl_get_block_writes(BlockLevelFTL *ftl, int physical_block) {
    if (physical_block < 0 || physical_block >= ftl->num_physical_blocks) {
        return 0;
    }
    return ftl->block_writes[physical_block];
}

int block_ftl_get_total_flash_writes(BlockLevelFTL *ftl) {
    return ftl->total_flash_writes;
}

double block_ftl_get_write_amplification(BlockLevelFTL *ftl) {
    if (ftl->host_writes == 0) {
        return 0.0;
    }
    return (double)ftl->total_flash_writes / (double)ftl->host_writes;
}

void block_ftl_destroy(BlockLevelFTL *ftl) {
    for (int b = 0; b < ftl->num_physical_blocks; b++) {
        for (int p = 0; p < ftl->pages_per_block; p++) {
            free(ftl->block_data[b][p]);
        }
        free(ftl->block_data[b]);
        free(ftl->page_written[b]);
    }
    free(ftl->block_data);
    free(ftl->page_written);
    free(ftl->block_writes);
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
