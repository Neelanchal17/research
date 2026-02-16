#!/usr/bin/env python3
"""
Reference answer for: RAID Stripe Locality Optimization
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure


REFERENCE_IMPLEMENTATION = '''
void locality_init(struct locality_optimizer *lo) {
    memset(lo, 0, sizeof(struct locality_optimizer));
    lo->queue_size = 0;
    lo->total_movement = 0;
    lo->ios_completed = 0;

    for (int i = 0; i < NUM_DISKS; i++) {
        lo->head_pos[i] = 0;
    }
}

int locality_submit(struct locality_optimizer *lo, int disk, int sector, bool is_write) {
    if (lo->queue_size >= MAX_REQUESTS) {
        return -1;
    }

    int idx = lo->queue_size++;
    lo->queue[idx].disk = disk;
    lo->queue[idx].sector = sector;
    lo->queue[idx].is_write = is_write;

    return 0;
}

static void sort_by_sector(struct locality_optimizer *lo) {
    /* Sort queue by (disk, sector) using bubble sort */
    for (int i = 0; i < lo->queue_size - 1; i++) {
        for (int j = 0; j < lo->queue_size - i - 1; j++) {
            bool swap = false;

            if (lo->queue[j].disk > lo->queue[j+1].disk) {
                swap = true;
            } else if (lo->queue[j].disk == lo->queue[j+1].disk &&
                       lo->queue[j].sector > lo->queue[j+1].sector) {
                swap = true;
            }

            if (swap) {
                struct io_request tmp = lo->queue[j];
                lo->queue[j] = lo->queue[j+1];
                lo->queue[j+1] = tmp;
            }
        }
    }
}

int locality_process_optimized(struct locality_optimizer *lo) {
    if (lo->queue_size == 0) return -1;

    /* Sort by sector to minimize seeks (SCAN algorithm) */
    sort_by_sector(lo);

    /* Find request closest to current head position */
    int best = 0;
    int min_dist = abs(lo->queue[0].sector - lo->head_pos[lo->queue[0].disk]);

    for (int i = 1; i < lo->queue_size; i++) {
        int disk = lo->queue[i].disk;
        int dist = abs(lo->queue[i].sector - lo->head_pos[disk]);

        if (dist < min_dist) {
            min_dist = dist;
            best = i;
        }
    }

    /* Process best request */
    int disk = lo->queue[best].disk;
    int sector = lo->queue[best].sector;

    lo->total_movement += abs(sector - lo->head_pos[disk]);
    lo->head_pos[disk] = sector;
    lo->ios_completed++;

    /* Remove from queue */
    for (int i = best; i < lo->queue_size - 1; i++) {
        lo->queue[i] = lo->queue[i+1];
    }
    lo->queue_size--;

    return 0;
}

uint64_t get_total_movement(struct locality_optimizer *lo) {
    return lo->total_movement;
}
'''

def get_reference_answer() -> str:
    """Return the reference implementation."""
    return REFERENCE_IMPLEMENTATION



def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=get_reference_answer())

if __name__ == "__main__":
    print(get_reference_answer())
