#!/usr/bin/env python3
"""
Reference answer for: Flash SSD Basic Implementation - Question 01
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_IMPLEMENTATION = '''
void ftl_init(PageLevelFTL *ftl, int num_logical_pages, int num_physical_pages, int pages_per_block) {
    ftl->num_logical_pages = num_logical_pages;
    ftl->num_physical_pages = num_physical_pages;
    ftl->pages_per_block = pages_per_block;
    ftl->next_free_page = 0;

    ftl->l2p_map = (int32_t *)malloc(num_logical_pages * sizeof(int32_t));
    ftl->p2l_map = (int32_t *)malloc(num_physical_pages * sizeof(int32_t));
    ftl->page_data = (char **)malloc(num_physical_pages * sizeof(char *));
    ftl->page_valid = (bool *)malloc(num_physical_pages * sizeof(bool));

    for (int i = 0; i < num_logical_pages; i++) {
        ftl->l2p_map[i] = INVALID_PPA;
    }
    for (int i = 0; i < num_physical_pages; i++) {
        ftl->p2l_map[i] = INVALID_PPA;
        ftl->page_data[i] = (char *)malloc(MAX_DATA_LEN);
        ftl->page_valid[i] = false;
    }
}

int ftl_write(PageLevelFTL *ftl, int logical_page, const char *data) {
    if (logical_page < 0 || logical_page >= ftl->num_logical_pages) {
        return -1;
    }
    if (ftl->next_free_page >= ftl->num_physical_pages) {
        return -1;  // No free pages
    }

    // Invalidate old mapping if exists
    int old_ppa = ftl->l2p_map[logical_page];
    if (old_ppa != INVALID_PPA) {
        ftl->page_valid[old_ppa] = false;
    }

    // Allocate new physical page
    int new_ppa = ftl->next_free_page++;

    // Update mappings
    ftl->l2p_map[logical_page] = new_ppa;
    ftl->p2l_map[new_ppa] = logical_page;
    ftl->page_valid[new_ppa] = true;

    // Copy data
    strncpy(ftl->page_data[new_ppa], data, MAX_DATA_LEN - 1);
    ftl->page_data[new_ppa][MAX_DATA_LEN - 1] = '\\0';

    return new_ppa;
}

char* ftl_read(PageLevelFTL *ftl, int logical_page) {
    if (logical_page < 0 || logical_page >= ftl->num_logical_pages) {
        return NULL;
    }

    int ppa = ftl->l2p_map[logical_page];
    if (ppa == INVALID_PPA || !ftl->page_valid[ppa]) {
        return NULL;
    }

    return ftl->page_data[ppa];
}

int ftl_get_valid_page_count(PageLevelFTL *ftl, int block_num) {
    int start_page = block_num * ftl->pages_per_block;
    int end_page = start_page + ftl->pages_per_block;

    if (end_page > ftl->num_physical_pages) {
        end_page = ftl->num_physical_pages;
    }

    int count = 0;
    for (int i = start_page; i < end_page; i++) {
        if (ftl->page_valid[i]) {
            count++;
        }
    }
    return count;
}

int ftl_get_free_page_count(PageLevelFTL *ftl) {
    return ftl->num_physical_pages - ftl->next_free_page;
}

void ftl_destroy(PageLevelFTL *ftl) {
    if (ftl->l2p_map) free(ftl->l2p_map);
    if (ftl->p2l_map) free(ftl->p2l_map);
    if (ftl->page_data) {
        for (int i = 0; i < ftl->num_physical_pages; i++) {
            if (ftl->page_data[i]) free(ftl->page_data[i]);
        }
        free(ftl->page_data);
    }
    if (ftl->page_valid) free(ftl->page_valid);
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
