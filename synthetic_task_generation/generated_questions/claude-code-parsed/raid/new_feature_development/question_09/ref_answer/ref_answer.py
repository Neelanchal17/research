#!/usr/bin/env python3
"""
Reference answer for: RAID Tiered Storage Support
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_IMPLEMENTATION = '''
void tier_init(TieredRAID *array) {
    memset(array, 0, sizeof(TieredRAID));
    array->ssd_used = 0;
    array->hdd_used = 0;
    array->current_time = 0;
    array->promotions = 0;
    array->demotions = 0;

    /* Mark all blocks as unused with negative access count */
    for (int i = 0; i < SSD_BLOCKS; i++) {
        array->ssd[i].access_count = -1;
    }
    for (int i = 0; i < HDD_BLOCKS; i++) {
        array->hdd[i].access_count = -1;
    }
}

static int find_in_ssd(TieredRAID *array, int block_id) {
    for (int i = 0; i < SSD_BLOCKS; i++) {
        if (array->ssd[i].access_count >= 0 && i == block_id % SSD_BLOCKS) {
            return i;
        }
    }
    return -1;
}

static int find_in_hdd(TieredRAID *array, int block_id) {
    if (block_id < HDD_BLOCKS && array->hdd[block_id].access_count >= 0) {
        return block_id;
    }
    return -1;
}

int tier_write(TieredRAID *array, int block_id, uint8_t *data) {
    if (block_id < 0 || block_id >= HDD_BLOCKS) {
        return -1;
    }

    /* New writes go to HDD */
    array->hdd[block_id].access_count = 0;
    array->hdd[block_id].last_access = array->current_time;
    memcpy(array->hdd[block_id].data, data, BLOCK_SIZE);
    array->hdd_used++;

    return 0;
}

int tier_read(TieredRAID *array, int block_id, uint8_t *output) {
    /* Check SSD first */
    int ssd_idx = find_in_ssd(array, block_id);
    if (ssd_idx >= 0) {
        array->ssd[ssd_idx].access_count++;
        array->ssd[ssd_idx].last_access = array->current_time;
        memcpy(output, array->ssd[ssd_idx].data, BLOCK_SIZE);
        return 0;
    }

    /* Check HDD */
    int hdd_idx = find_in_hdd(array, block_id);
    if (hdd_idx >= 0) {
        array->hdd[hdd_idx].access_count++;
        array->hdd[hdd_idx].last_access = array->current_time;
        memcpy(output, array->hdd[hdd_idx].data, BLOCK_SIZE);
        return 0;
    }

    return -1;  /* Not found */
}

bool tier_is_on_ssd(TieredRAID *array, int block_id) {
    return find_in_ssd(array, block_id) >= 0;
}

int tier_migrate(TieredRAID *array) {
    /* Find hot blocks on HDD to promote */
    for (int i = 0; i < HDD_BLOCKS; i++) {
        if (array->hdd[i].access_count >= HOT_THRESHOLD) {
            /* Find free SSD slot */
            int ssd_slot = i % SSD_BLOCKS;
            if (array->ssd[ssd_slot].access_count < 0 ||
                array->ssd[ssd_slot].access_count <= COLD_THRESHOLD) {

                /* Demote existing SSD block if needed */
                if (array->ssd[ssd_slot].access_count >= 0) {
                    /* Would need to move back to HDD */
                    array->demotions++;
                }

                /* Promote HDD block to SSD */
                memcpy(array->ssd[ssd_slot].data, array->hdd[i].data,
                       BLOCK_SIZE);
                array->ssd[ssd_slot].access_count = array->hdd[i].access_count;
                array->ssd[ssd_slot].last_access = array->hdd[i].last_access;
                array->hdd[i].access_count = -1;  /* Mark as moved */
                array->promotions++;
            }
        }
    }

    return array->promotions;
}

int tier_promotions(TieredRAID *array) {
    return array->promotions;
}

void tier_advance_time(TieredRAID *array) {
    array->current_time++;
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
