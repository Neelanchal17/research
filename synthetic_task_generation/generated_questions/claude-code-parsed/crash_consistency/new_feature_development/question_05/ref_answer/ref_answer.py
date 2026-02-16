#!/usr/bin/env python3
"""
Reference answer for: Write-Ahead Log with Truncation
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_IMPLEMENTATION = '''
void wal_init(WriteAheadLog *wal) {
    memset(wal, 0, sizeof(WriteAheadLog));
}

uint64_t wal_append(WriteAheadLog *wal, int block_id, const uint8_t *data) {
    if (wal->entry_count >= MAX_ENTRIES) return 0;
    WALEntry *e = &wal->entries[wal->entry_count++];
    e->lsn = wal->next_lsn++;
    e->block_id = block_id;
    memcpy(e->data, data, BLOCK_SIZE);
    e->persistent = false;
    return e->lsn;
}

bool wal_flush(WriteAheadLog *wal, uint64_t up_to_lsn) {
    for (int i = 0; i < wal->entry_count; i++) {
        if (wal->entries[i].lsn <= up_to_lsn) {
            wal->entries[i].persistent = true;
        }
    }
    wal->flush_lsn = up_to_lsn;
    return true;
}

void wal_mark_safe(WriteAheadLog *wal, uint64_t lsn) {
    wal->truncate_lsn = lsn;
}

int wal_truncate(WriteAheadLog *wal) {
    int removed = 0;
    int new_count = 0;
    for (int i = 0; i < wal->entry_count; i++) {
        if (wal->entries[i].lsn > wal->truncate_lsn) {
            wal->entries[new_count++] = wal->entries[i];
        } else {
            removed++;
        }
    }
    wal->entry_count = new_count;
    wal->truncated_count += removed;
    return removed;
}

bool wal_replay(WriteAheadLog *wal, uint64_t from_lsn, void (*callback)(int, const uint8_t*)) {
    for (int i = 0; i < wal->entry_count; i++) {
        if (wal->entries[i].lsn >= from_lsn) {
            callback(wal->entries[i].block_id, wal->entries[i].data);
        }
    }
    return true;
}

void wal_get_stats(WriteAheadLog *wal, uint64_t *current_lsn, uint64_t *flush_lsn, int *active) {
    *current_lsn = wal->next_lsn;
    *flush_lsn = wal->flush_lsn;
    *active = wal->entry_count;
}
'''

def get_reference_answer() -> str:
    return REFERENCE_IMPLEMENTATION

def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=REFERENCE_IMPLEMENTATION)

if __name__ == "__main__":
    print(get_reference_answer())
