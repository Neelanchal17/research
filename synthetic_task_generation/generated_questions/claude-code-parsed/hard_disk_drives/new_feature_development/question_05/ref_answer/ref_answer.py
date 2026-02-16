#!/usr/bin/env python3
"""
Reference answer for: Add Bad Sector Management
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_IMPLEMENTATION = '''
static int find_bad_entry(BadSectorManager *mgr, int sector) {
    for (int i = 0; i < mgr->bad_count; i++) {
        if (mgr->bad_list[i].sector == sector) {
            return i;
        }
    }
    return -1;
}

void badsector_init(BadSectorManager *mgr, int total_sectors, int spare_sectors) {
    mgr->total_sectors = total_sectors;
    mgr->spare_sectors = spare_sectors;
    mgr->spare_start = total_sectors;  /* Spares start after regular sectors */
    mgr->next_spare = 0;
    mgr->bad_count = 0;
    mgr->remap_count = 0;
}

void badsector_report_error(BadSectorManager *mgr, int sector, const char *error_type) {
    /* Skip ECC-corrected errors (they don't indicate sector failure) */
    if (strcmp(error_type, "ecc_corrected") == 0) {
        return;
    }

    int idx = find_bad_entry(mgr, sector);

    if (idx < 0) {
        /* New sector with error */
        if (mgr->bad_count < MAX_BAD_SECTORS) {
            idx = mgr->bad_count++;
            mgr->bad_list[idx].sector = sector;
            mgr->bad_list[idx].error_count = 0;
            mgr->bad_list[idx].spare_sector = -1;
        } else {
            return;  /* No room for more entries */
        }
    }

    mgr->bad_list[idx].error_count++;
}

bool badsector_is_bad(BadSectorManager *mgr, int sector) {
    int idx = find_bad_entry(mgr, sector);
    if (idx < 0) {
        return false;
    }
    return mgr->bad_list[idx].error_count >= BAD_THRESHOLD;
}

int badsector_remap_sector(BadSectorManager *mgr, int sector) {
    if (mgr->next_spare >= mgr->spare_sectors) {
        return -1;  /* No spares available */
    }

    int idx = find_bad_entry(mgr, sector);
    if (idx < 0) {
        return -1;  /* Sector not in bad list */
    }

    /* Already remapped? */
    if (mgr->bad_list[idx].spare_sector >= 0) {
        return mgr->bad_list[idx].spare_sector;
    }

    int spare_sector = mgr->spare_start + mgr->next_spare;
    mgr->next_spare++;

    mgr->bad_list[idx].spare_sector = spare_sector;

    /* Add to remap table */
    if (mgr->remap_count < MAX_BAD_SECTORS) {
        mgr->remap_table[mgr->remap_count++] = sector;
    }

    return spare_sector;
}

int badsector_translate_sector(BadSectorManager *mgr, int sector) {
    int idx = find_bad_entry(mgr, sector);
    if (idx >= 0 && mgr->bad_list[idx].spare_sector >= 0) {
        return mgr->bad_list[idx].spare_sector;
    }

    /* Check if sector is bad but not remapped */
    if (idx >= 0 && mgr->bad_list[idx].error_count >= BAD_THRESHOLD) {
        return -1;  /* Bad sector, not remapped */
    }

    return sector;  /* Not bad, return original */
}

HealthStats badsector_get_health_stats(BadSectorManager *mgr) {
    HealthStats stats = {0};

    int remapped = 0;
    for (int i = 0; i < mgr->bad_count; i++) {
        if (mgr->bad_list[i].spare_sector >= 0) {
            remapped++;
        }
    }

    stats.bad_sectors = mgr->bad_count;
    stats.remapped_sectors = remapped;
    stats.spare_remaining = mgr->spare_sectors - mgr->next_spare;
    stats.pending_sectors = mgr->bad_count - remapped;

    /* Calculate health score: 100% = no bad sectors, decreases with bad sector ratio */
    float bad_ratio = (float)mgr->bad_count / mgr->total_sectors;
    stats.health_score = 100.0f - (bad_ratio * 10000.0f);
    if (stats.health_score < 0) stats.health_score = 0;
    if (stats.health_score > 100) stats.health_score = 100;

    return stats;
}

int badsector_get_bad_sector_count(BadSectorManager *mgr) {
    int count = 0;
    for (int i = 0; i < mgr->bad_count; i++) {
        if (mgr->bad_list[i].error_count >= BAD_THRESHOLD) {
            count++;
        }
    }
    return count;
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
