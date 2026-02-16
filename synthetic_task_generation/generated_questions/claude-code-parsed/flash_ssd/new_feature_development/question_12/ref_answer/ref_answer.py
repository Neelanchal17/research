#!/usr/bin/env python3
"""
Reference answer for: Flash SSD New Feature - Question 12
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_IMPLEMENTATION = '''
void plp_init(PowerLossProtection *plp, int cache_size, int num_pages) {
    plp->cache_size = cache_size;
    plp->num_pages = num_pages;
    plp->cache_used = 0;
    plp->power_loss_detected = false;
    plp->cache_data = (char **)calloc(cache_size, sizeof(char *));
    plp->cache_lba = (int *)calloc(cache_size, sizeof(int));
    plp->cache_dirty = (bool *)calloc(cache_size, sizeof(bool));
    plp->persisted_data = (char **)calloc(num_pages, sizeof(char *));
    for (int i = 0; i < cache_size; i++) {
        plp->cache_lba[i] = -1;
    }
}

static int find_cache_slot(PowerLossProtection *plp, int lba) {
    for (int i = 0; i < plp->cache_used; i++) {
        if (plp->cache_lba[i] == lba) return i;
    }
    return -1;
}

int plp_flush(PowerLossProtection *plp) {
    int flushed = 0;
    for (int i = 0; i < plp->cache_used; i++) {
        if (plp->cache_dirty[i]) {
            int lba = plp->cache_lba[i];
            if (plp->persisted_data[lba]) free(plp->persisted_data[lba]);
            plp->persisted_data[lba] = strdup(plp->cache_data[i]);
            plp->cache_dirty[i] = false;
            flushed++;
        }
    }
    return flushed;
}

bool plp_write(PowerLossProtection *plp, int lba, const char *data) {
    if (lba < 0 || lba >= plp->num_pages) return false;
    int slot = find_cache_slot(plp, lba);
    if (slot < 0) {
        if (plp->cache_used >= plp->cache_size) {
            plp_flush(plp);
            // Clear cache after flush to make room
            for (int i = 0; i < plp->cache_used; i++) {
                if (plp->cache_data[i]) {
                    free(plp->cache_data[i]);
                    plp->cache_data[i] = NULL;
                }
                plp->cache_lba[i] = -1;
                plp->cache_dirty[i] = false;
            }
            plp->cache_used = 0;
        }
        slot = plp->cache_used++;
        plp->cache_lba[slot] = lba;
    }
    if (plp->cache_data[slot]) free(plp->cache_data[slot]);
    plp->cache_data[slot] = strdup(data);
    plp->cache_dirty[slot] = true;
    return true;
}

char* plp_read(PowerLossProtection *plp, int lba) {
    if (lba < 0 || lba >= plp->num_pages) return NULL;
    int slot = find_cache_slot(plp, lba);
    if (slot >= 0) return plp->cache_data[slot];
    return plp->persisted_data[lba];
}

void plp_simulate_power_loss(PowerLossProtection *plp) {
    plp->power_loss_detected = true;
}

int plp_emergency_flush(PowerLossProtection *plp) {
    return plp_flush(plp);
}

int plp_recover(PowerLossProtection *plp) {
    plp->power_loss_detected = false;
    return 0;
}

int plp_get_dirty_count(PowerLossProtection *plp) {
    int count = 0;
    for (int i = 0; i < plp->cache_used; i++) {
        if (plp->cache_dirty[i]) count++;
    }
    return count;
}

void plp_destroy(PowerLossProtection *plp) {
    if (plp->cache_data) {
        for (int i = 0; i < plp->cache_size; i++) {
            if (plp->cache_data[i]) free(plp->cache_data[i]);
        }
        free(plp->cache_data);
    }
    if (plp->cache_lba) free(plp->cache_lba);
    if (plp->cache_dirty) free(plp->cache_dirty);
    if (plp->persisted_data) {
        for (int i = 0; i < plp->num_pages; i++) {
            if (plp->persisted_data[i]) free(plp->persisted_data[i]);
        }
        free(plp->persisted_data);
    }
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
