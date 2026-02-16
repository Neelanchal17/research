#!/usr/bin/env python3
"""
Reference answer for: Request Batching Optimizer
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure


REFERENCE_IMPLEMENTATION = '''
void batcher_init(struct request_batcher *batcher, int max_batch_sectors, double max_wait_ms, int min_gap) {
    memset(batcher, 0, sizeof(struct request_batcher));
    batcher->pending_count = 0;
    batcher->max_batch_sectors = max_batch_sectors;
    batcher->max_wait_ms = max_wait_ms;
    batcher->min_gap = min_gap;
    batcher->batches_created = 0;
    batcher->requests_merged = 0;
    batcher->total_requests = 0;
}

bool batcher_add_request(struct request_batcher *batcher, int start_sector, int num_sectors) {
    batcher->total_requests++;

    /* Try to merge with existing request */
    for (int i = 0; i < batcher->pending_count; i++) {
        int existing_start = batcher->pending[i].start_sector;
        int existing_end = existing_start + batcher->pending[i].num_sectors;
        int new_end = start_sector + num_sectors;

        /* Check if adjacent or overlapping */
        if (start_sector >= existing_start && start_sector <= existing_end + batcher->min_gap) {
            /* Extend existing */
            if (new_end > existing_end) {
                batcher->pending[i].num_sectors = new_end - existing_start;
            }
            batcher->requests_merged++;
            return true;
        }

        /* Check if new comes before existing */
        if (existing_start >= start_sector && existing_start <= new_end + batcher->min_gap) {
            int merged_end = existing_end > new_end ? existing_end : new_end;
            batcher->pending[i].start_sector = start_sector;
            batcher->pending[i].num_sectors = merged_end - start_sector;
            batcher->requests_merged++;
            return true;
        }
    }

    /* No merge, add as new */
    if (batcher->pending_count < MAX_BATCH_REQUESTS) {
        batcher->pending[batcher->pending_count].start_sector = start_sector;
        batcher->pending[batcher->pending_count].num_sectors = num_sectors;
        batcher->pending_count++;
    }

    return false;
}

int batcher_force_flush(struct request_batcher *batcher, struct batch_request *out_batches, int max_batches) {
    if (batcher->pending_count == 0) return 0;

    /* Sort by start sector */
    for (int i = 0; i < batcher->pending_count - 1; i++) {
        for (int j = i + 1; j < batcher->pending_count; j++) {
            if (batcher->pending[i].start_sector > batcher->pending[j].start_sector) {
                struct batch_request tmp = batcher->pending[i];
                batcher->pending[i] = batcher->pending[j];
                batcher->pending[j] = tmp;
            }
        }
    }

    /* Merge adjacent requests */
    int result_count = 0;
    int current_start = batcher->pending[0].start_sector;
    int current_num = batcher->pending[0].num_sectors;

    for (int i = 1; i < batcher->pending_count; i++) {
        int start = batcher->pending[i].start_sector;
        int num = batcher->pending[i].num_sectors;
        int current_end = current_start + current_num;

        if (start <= current_end + batcher->min_gap) {
            /* Merge */
            int new_end = start + num;
            if (new_end > current_end) {
                current_num = new_end - current_start;
            }
        } else {
            /* Emit current batch */
            if (result_count < max_batches) {
                out_batches[result_count].start_sector = current_start;
                out_batches[result_count].num_sectors = current_num;
                result_count++;
                batcher->batches_created++;
            }
            current_start = start;
            current_num = num;
        }
    }

    /* Emit last batch */
    if (result_count < max_batches) {
        out_batches[result_count].start_sector = current_start;
        out_batches[result_count].num_sectors = current_num;
        result_count++;
        batcher->batches_created++;
    }

    batcher->pending_count = 0;
    return result_count;
}

int batcher_get_batches_created(struct request_batcher *batcher) {
    return batcher->batches_created;
}

double batcher_get_avg_batch_size(struct request_batcher *batcher) {
    if (batcher->batches_created == 0) return 0.0;
    return (double)batcher->total_requests / batcher->batches_created;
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
