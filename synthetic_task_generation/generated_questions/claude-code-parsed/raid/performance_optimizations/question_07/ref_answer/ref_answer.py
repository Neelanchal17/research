#!/usr/bin/env python3
"""
Reference answer for: RAID Request Coalescing
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure


REFERENCE_IMPLEMENTATION = '''
void coalesce_init(struct coalescer *c) {
    memset(c, 0, sizeof(struct coalescer));
    c->pending_count = 0;
    c->disk_ops = 0;
    c->total_bytes = 0;
}

static void sort_pending(struct coalescer *c) {
    /* Simple bubble sort by (stripe, disk, offset) */
    for (int i = 0; i < c->pending_count - 1; i++) {
        for (int j = 0; j < c->pending_count - i - 1; j++) {
            struct io_request *a = &c->pending[j];
            struct io_request *b = &c->pending[j + 1];

            bool swap = false;
            if (a->stripe > b->stripe) swap = true;
            else if (a->stripe == b->stripe && a->disk > b->disk) swap = true;
            else if (a->stripe == b->stripe && a->disk == b->disk &&
                     a->offset > b->offset) swap = true;

            if (swap) {
                struct io_request tmp = *a;
                *a = *b;
                *b = tmp;
            }
        }
    }
}

int coalesce_submit(struct coalescer *c, int stripe, int disk,
                    int offset, int length, bool is_write) {
    if (c->pending_count >= MAX_PENDING) {
        coalesce_flush(c);
    }

    int idx = c->pending_count++;
    c->pending[idx].stripe = stripe;
    c->pending[idx].disk = disk;
    c->pending[idx].offset = offset;
    c->pending[idx].length = length;
    c->pending[idx].is_write = is_write;

    return 0;
}

int coalesce_flush(struct coalescer *c) {
    if (c->pending_count == 0) return 0;

    /* Sort by location */
    sort_pending(c);

    /* Merge adjacent requests */
    int merged_ops = 0;
    int i = 0;

    while (i < c->pending_count) {
        int stripe = c->pending[i].stripe;
        int disk = c->pending[i].disk;
        int start = c->pending[i].offset;
        int end = start + c->pending[i].length;
        bool is_write = c->pending[i].is_write;

        /* Try to merge with subsequent requests */
        int j = i + 1;
        while (j < c->pending_count &&
               c->pending[j].stripe == stripe &&
               c->pending[j].disk == disk &&
               c->pending[j].is_write == is_write &&
               c->pending[j].offset <= end) {
            int new_end = c->pending[j].offset + c->pending[j].length;
            if (new_end > end) end = new_end;
            j++;
        }

        /* Issue merged I/O */
        c->disk_ops++;
        c->total_bytes += (end - start);

        merged_ops++;
        i = j;
    }

    c->pending_count = 0;
    return merged_ops;
}

double get_avg_io_size(struct coalescer *c) {
    if (c->disk_ops == 0) return 0.0;
    return (double)c->total_bytes / c->disk_ops;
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
