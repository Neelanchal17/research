#!/usr/bin/env python3
"""
Reference answer for: Ordered Journal Writer
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_IMPLEMENTATION = '''
void ojw_init(OrderedJournalWriter *ojw) {
    memset(ojw, 0, sizeof(OrderedJournalWriter));
}

int ojw_add_entry(OrderedJournalWriter *ojw, int block_id, const uint8_t *data, int depends_on) {
    if (ojw->entry_count >= MAX_ENTRIES) return -1;
    JournalEntry *e = &ojw->entries[ojw->entry_count++];
    e->entry_id = ojw->next_entry_id++;
    e->block_id = block_id;
    memcpy(e->data, data, BLOCK_SIZE);
    e->depends_on = depends_on;
    e->written = false;
    e->order_group = ojw->current_group;
    return e->entry_id;
}

void ojw_insert_barrier(OrderedJournalWriter *ojw) {
    ojw->current_group++;
}

int ojw_flush(OrderedJournalWriter *ojw) {
    int written = 0;
    bool progress = true;
    while (progress) {
        progress = false;
        for (int i = 0; i < ojw->entry_count; i++) {
            if (ojw->entries[i].written) continue;
            bool can_write = true;
            if (ojw->entries[i].depends_on >= 0) {
                for (int j = 0; j < ojw->entry_count; j++) {
                    if (ojw->entries[j].entry_id == ojw->entries[i].depends_on) {
                        if (!ojw->entries[j].written) can_write = false;
                        break;
                    }
                }
            }
            if (can_write) {
                ojw->entries[i].written = true;
                ojw->writes_performed++;
                written++;
                progress = true;
            }
        }
    }
    ojw->flushes_performed++;
    return written;
}

bool ojw_is_written(OrderedJournalWriter *ojw, int entry_id) {
    for (int i = 0; i < ojw->entry_count; i++) {
        if (ojw->entries[i].entry_id == entry_id)
            return ojw->entries[i].written;
    }
    return false;
}

void ojw_get_stats(OrderedJournalWriter *ojw, int *entries, int *writes, int *flushes) {
    *entries = ojw->entry_count;
    *writes = ojw->writes_performed;
    *flushes = ojw->flushes_performed;
}
'''

def get_reference_answer() -> str:
    return REFERENCE_IMPLEMENTATION

def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=REFERENCE_IMPLEMENTATION)

if __name__ == "__main__":
    print(get_reference_answer())
