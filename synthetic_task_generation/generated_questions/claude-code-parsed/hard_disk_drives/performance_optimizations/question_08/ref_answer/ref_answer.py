#!/usr/bin/env python3
"""
Reference answer for: NCQ (Native Command Queuing) Optimizer
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure


REFERENCE_IMPLEMENTATION = '''
void ncq_init(struct ncq_optimizer *ncq, int queue_depth, int rpm) {
    memset(ncq, 0, sizeof(struct ncq_optimizer));
    ncq->queue_depth = queue_depth < NCQ_DEPTH ? queue_depth : NCQ_DEPTH;
    ncq->rpm = rpm;
    ncq->submission_counter = 0;
    ncq->commands_reordered = 0;
    ncq->total_seek_naive = 0;
    ncq->total_seek_optimized = 0;

    for (int i = 0; i < NCQ_DEPTH; i++) {
        ncq->queue[i].active = false;
    }
}

int ncq_enqueue(struct ncq_optimizer *ncq, int lba, int num_sectors, bool is_read) {
    /* Find free slot */
    for (int i = 0; i < ncq->queue_depth; i++) {
        if (!ncq->queue[i].active) {
            ncq->queue[i].lba = lba;
            ncq->queue[i].num_sectors = num_sectors;
            ncq->queue[i].is_read = is_read;
            ncq->queue[i].submission_order = ncq->submission_counter++;
            ncq->queue[i].active = true;
            return i;
        }
    }
    return -1;  /* Queue full */
}

int ncq_get_optimal_order(struct ncq_optimizer *ncq, int current_lba, int *out_tags, int max_tags) {
    /* Collect active commands */
    int active_tags[NCQ_DEPTH];
    int active_count = 0;

    for (int i = 0; i < ncq->queue_depth; i++) {
        if (ncq->queue[i].active) {
            active_tags[active_count++] = i;
        }
    }

    if (active_count == 0) return 0;

    /* Calculate naive seek distance (submission order) */
    int naive_seek = 0;
    int pos = current_lba;

    /* Sort by submission order for naive calculation */
    for (int i = 0; i < active_count - 1; i++) {
        for (int j = i + 1; j < active_count; j++) {
            if (ncq->queue[active_tags[i]].submission_order > ncq->queue[active_tags[j]].submission_order) {
                int tmp = active_tags[i];
                active_tags[i] = active_tags[j];
                active_tags[j] = tmp;
            }
        }
    }

    for (int i = 0; i < active_count; i++) {
        naive_seek += abs(ncq->queue[active_tags[i]].lba - pos);
        pos = ncq->queue[active_tags[i]].lba;
    }

    /* Sort by distance from current_lba (SSTF) for optimal order */
    int result_count = 0;
    bool used[NCQ_DEPTH] = {false};
    pos = current_lba;
    int optimized_seek = 0;

    while (result_count < active_count && result_count < max_tags) {
        int best_idx = -1;
        int best_dist = 0x7FFFFFFF;

        for (int i = 0; i < active_count; i++) {
            if (!used[i]) {
                int dist = abs(ncq->queue[active_tags[i]].lba - pos);
                if (dist < best_dist) {
                    best_dist = dist;
                    best_idx = i;
                }
            }
        }

        if (best_idx >= 0) {
            used[best_idx] = true;
            out_tags[result_count] = active_tags[best_idx];

            /* Check if reordered */
            if (result_count > 0) {
                int prev_order = ncq->queue[out_tags[result_count - 1]].submission_order;
                int curr_order = ncq->queue[out_tags[result_count]].submission_order;
                if (curr_order < prev_order) {
                    ncq->commands_reordered++;
                }
            }

            optimized_seek += best_dist;
            pos = ncq->queue[active_tags[best_idx]].lba;
            result_count++;
        }
    }

    ncq->total_seek_naive = naive_seek;
    ncq->total_seek_optimized = optimized_seek;

    return result_count;
}

void ncq_complete(struct ncq_optimizer *ncq, int tag) {
    if (tag >= 0 && tag < ncq->queue_depth) {
        ncq->queue[tag].active = false;
    }
}

int ncq_get_commands_reordered(struct ncq_optimizer *ncq) {
    return ncq->commands_reordered;
}

int ncq_get_seek_savings(struct ncq_optimizer *ncq) {
    return ncq->total_seek_naive - ncq->total_seek_optimized;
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
