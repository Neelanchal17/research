#!/usr/bin/env python3
"""
Reference answer for: Flash SSD New Feature - Question 01
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_IMPLEMENTATION = '''
void psftl_init(PowerSafeFTL *ftl, int num_pages, int checkpoint_interval) {
    ftl->num_pages = num_pages;
    ftl->checkpoint_interval = checkpoint_interval;
    ftl->l2p_map = (int64_t *)malloc(num_pages * sizeof(int64_t));
    ftl->log_entries = (int64_t *)malloc(num_pages * 2 * sizeof(int64_t));
    ftl->log_count = 0;
    ftl->writes_since_checkpoint = 0;
    ftl->power_lost = false;
    for (int i = 0; i < num_pages; i++) {
        ftl->l2p_map[i] = -1;
    }
}

int psftl_write(PowerSafeFTL *ftl, int logical_page, int physical_page) {
    if (logical_page < 0 || logical_page >= ftl->num_pages) return -1;
    ftl->l2p_map[logical_page] = physical_page;
    ftl->log_entries[ftl->log_count * 2] = logical_page;
    ftl->log_entries[ftl->log_count * 2 + 1] = physical_page;
    ftl->log_count++;
    ftl->writes_since_checkpoint++;
    if (ftl->writes_since_checkpoint >= ftl->checkpoint_interval) {
        psftl_checkpoint(ftl);
    }
    return 0;
}

int psftl_checkpoint(PowerSafeFTL *ftl) {
    ftl->writes_since_checkpoint = 0;
    return 0;
}

void psftl_simulate_power_loss(PowerSafeFTL *ftl) {
    ftl->power_lost = true;
}

int psftl_recover(PowerSafeFTL *ftl) {
    if (!ftl->power_lost) return 0;
    for (int i = 0; i < ftl->log_count; i++) {
        int logical_page = ftl->log_entries[i * 2];
        int physical_page = ftl->log_entries[i * 2 + 1];
        ftl->l2p_map[logical_page] = physical_page;
    }
    ftl->power_lost = false;
    return 0;
}

int psftl_get_mapping(PowerSafeFTL *ftl, int logical_page) {
    if (logical_page < 0 || logical_page >= ftl->num_pages) return -1;
    return ftl->l2p_map[logical_page];
}

void psftl_destroy(PowerSafeFTL *ftl) {
    if (ftl->l2p_map) free(ftl->l2p_map);
    if (ftl->log_entries) free(ftl->log_entries);
    ftl->l2p_map = NULL;
    ftl->log_entries = NULL;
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
