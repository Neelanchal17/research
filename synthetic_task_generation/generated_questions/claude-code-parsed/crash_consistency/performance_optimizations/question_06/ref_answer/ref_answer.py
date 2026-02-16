#!/usr/bin/env python3
"""
Reference answer for: Ordered Write Batching
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure


REFERENCE_IMPLEMENTATION = '''
void ob_init(OrderedBatcher *ob) {
    memset(ob, 0, sizeof(OrderedBatcher));
}

void ob_add_write(OrderedBatcher *ob, uint64_t block_id, const uint8_t *data, bool needs_barrier) {
    if (ob->batch_size >= MAX_BATCH) return;

    if (needs_barrier && ob->batch_size > 0) {
        ob->current_group++;
    }

    OrderedWrite *w = &ob->batch[ob->batch_size++];
    w->block_id = block_id;
    memcpy(w->data, data, BLOCK_SIZE);
    w->order_group = ob->current_group;
}

int ob_flush(OrderedBatcher *ob) {
    if (ob->batch_size == 0) return 0;

    // Count distinct groups
    int max_group = 0;
    for (int i = 0; i < ob->batch_size; i++) {
        if (ob->batch[i].order_group > max_group) {
            max_group = ob->batch[i].order_group;
        }
    }

    int barriers = max_group;  // Barriers between groups
    ob->barriers_issued += barriers;
    ob->barriers_saved += ob->batch_size - barriers - 1;  // Naive would issue per-write barrier

    ob->batch_size = 0;
    ob->current_group = 0;

    return barriers;
}

void ob_destroy(OrderedBatcher *ob) {
    // Nothing to free
}
'''

def get_reference_answer() -> str:
    return REFERENCE_IMPLEMENTATION


def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=get_reference_answer())

if __name__ == "__main__":
    print(get_reference_answer())
