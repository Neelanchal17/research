#!/usr/bin/env python3
"""
Reference answer for: RAID Read Load Balancing
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_IMPLEMENTATION = '''
void lb_init(LoadBalancedRAID *array, int policy) {
    memset(array, 0, sizeof(LoadBalancedRAID));
    array->balance_policy = policy;
    array->last_selected = -1;

    for (int i = 0; i < NUM_MIRRORS; i++) {
        array->stats[i].online = true;
        array->stats[i].queue_depth = 0;
        array->stats[i].total_reads = 0;
        array->stats[i].total_latency = 0;
    }
}

int lb_select_mirror(LoadBalancedRAID *array, int block) {
    (void)block;  /* Could be used for block-based affinity */

    if (array->balance_policy == 0) {
        /* Round-robin */
        int start = (array->last_selected + 1) % NUM_MIRRORS;
        for (int i = 0; i < NUM_MIRRORS; i++) {
            int disk = (start + i) % NUM_MIRRORS;
            if (array->stats[disk].online) {
                array->last_selected = disk;
                return disk;
            }
        }
    } else if (array->balance_policy == 1) {
        /* Least queue depth */
        int best = -1;
        int min_depth = 999999;
        for (int i = 0; i < NUM_MIRRORS; i++) {
            if (array->stats[i].online &&
                array->stats[i].queue_depth < min_depth) {
                min_depth = array->stats[i].queue_depth;
                best = i;
            }
        }
        if (best >= 0) {
            array->last_selected = best;
            return best;
        }
    } else if (array->balance_policy == 2) {
        /* Least average latency */
        int best = -1;
        int min_avg = 999999;
        for (int i = 0; i < NUM_MIRRORS; i++) {
            if (array->stats[i].online) {
                int avg = 0;
                if (array->stats[i].total_reads > 0) {
                    avg = array->stats[i].total_latency /
                          array->stats[i].total_reads;
                }
                if (avg < min_avg) {
                    min_avg = avg;
                    best = i;
                }
            }
        }
        if (best >= 0) {
            array->last_selected = best;
            return best;
        }
    }

    return -1;  /* No online disk found */
}

void lb_read_start(LoadBalancedRAID *array, int disk) {
    if (disk >= 0 && disk < NUM_MIRRORS) {
        array->stats[disk].queue_depth++;
    }
}

void lb_read_complete(LoadBalancedRAID *array, int disk, int latency) {
    if (disk >= 0 && disk < NUM_MIRRORS) {
        array->stats[disk].queue_depth--;
        if (array->stats[disk].queue_depth < 0) {
            array->stats[disk].queue_depth = 0;
        }
        array->stats[disk].total_reads++;
        array->stats[disk].total_latency += latency;
    }
}

void lb_fail_disk(LoadBalancedRAID *array, int disk) {
    if (disk >= 0 && disk < NUM_MIRRORS) {
        array->stats[disk].online = false;
    }
}

DiskStats lb_get_stats(LoadBalancedRAID *array, int disk) {
    if (disk >= 0 && disk < NUM_MIRRORS) {
        return array->stats[disk];
    }
    DiskStats empty = {0};
    return empty;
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
