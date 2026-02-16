#!/usr/bin/env python3
"""
Reference answer for: Flash SSD New Feature - Question 03
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_IMPLEMENTATION = '''
static int pages_per_block_global = 256;

void smart_init(SMARTMonitor *sm, int total_blocks, int pages_per_block, int pe_limit) {
    sm->num_blocks = total_blocks;
    sm->pe_limit = pe_limit;
    pages_per_block_global = pages_per_block;
    sm->total_reads = 0;
    sm->total_writes = 0;
    sm->total_erases = 0;
    sm->read_errors = 0;
    sm->write_errors = 0;
    sm->erase_errors = 0;
    sm->block_erases = (uint32_t *)calloc(total_blocks, sizeof(uint32_t));
}

void smart_record_read(SMARTMonitor *sm, int block) {
    sm->total_reads++;
}

void smart_record_write(SMARTMonitor *sm, int block) {
    sm->total_writes++;
}

void smart_record_erase(SMARTMonitor *sm, int block) {
    if (block >= 0 && block < sm->num_blocks) {
        sm->block_erases[block]++;
        sm->total_erases++;
    }
}

void smart_record_error(SMARTMonitor *sm, const char *error_type, int block) {
    if (strcmp(error_type, "read_error") == 0) {
        sm->read_errors++;
    } else if (strcmp(error_type, "write_error") == 0) {
        sm->write_errors++;
    } else if (strcmp(error_type, "erase_error") == 0) {
        sm->erase_errors++;
    }
}

double smart_get_health_pct(SMARTMonitor *sm) {
    uint32_t max_erase = 0;
    for (int i = 0; i < sm->num_blocks; i++) {
        if (sm->block_erases[i] > max_erase) {
            max_erase = sm->block_erases[i];
        }
    }
    double used_pct = (double)max_erase / sm->pe_limit * 100.0;
    return 100.0 - used_pct;
}

int smart_get_remaining_life_days(SMARTMonitor *sm, double daily_writes_gb) {
    double health = smart_get_health_pct(sm);
    if (health <= 0 || daily_writes_gb <= 0) return 0;
    // Estimate based on remaining erase cycles
    uint32_t max_erase = 0;
    for (int i = 0; i < sm->num_blocks; i++) {
        if (sm->block_erases[i] > max_erase) {
            max_erase = sm->block_erases[i];
        }
    }
    int remaining_erases = sm->pe_limit - max_erase;
    // Assume 4KB pages
    double capacity_gb = (double)sm->num_blocks * pages_per_block_global * 4096 / (1024*1024*1024);
    double writes_per_day = daily_writes_gb / capacity_gb;
    if (writes_per_day <= 0) return 365 * 10; // 10 years if very low usage
    return (int)(remaining_erases / writes_per_day);
}

bool smart_is_failing(SMARTMonitor *sm) {
    double health = smart_get_health_pct(sm);
    int total_errors = sm->read_errors + sm->write_errors + sm->erase_errors;
    return health < 10.0 || total_errors > 100;
}

void smart_destroy(SMARTMonitor *sm) {
    if (sm->block_erases) {
        free(sm->block_erases);
        sm->block_erases = NULL;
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
