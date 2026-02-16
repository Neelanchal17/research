#!/usr/bin/env python3
"""
Reference answer for: Journal Compaction
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure


REFERENCE_IMPLEMENTATION = '''
void cj_init(CompactingJournal *cj) {
    memset(cj, 0, sizeof(CompactingJournal));
}

uint64_t cj_append(CompactingJournal *cj, uint64_t block_id, const uint8_t *data) {
    if (cj->entry_count >= MAX_ENTRIES) return 0;
    JournalEntry *e = &cj->entries[cj->entry_count++];
    e->lsn = cj->next_lsn++;
    e->block_id = block_id;
    memcpy(e->data, data, BLOCK_SIZE);
    e->obsolete = false;
    cj->space_used += BLOCK_SIZE;
    return e->lsn;
}

void cj_mark_obsolete(CompactingJournal *cj, uint64_t block_id) {
    // Mark all entries for this block as obsolete except the newest
    for (int i = 0; i < cj->entry_count; i++) {
        if (cj->entries[i].block_id == block_id && !cj->entries[i].obsolete) {
            cj->entries[i].obsolete = true;
        }
    }
}

int cj_compact(CompactingJournal *cj) {
    int removed = 0;
    int new_count = 0;

    for (int i = 0; i < cj->entry_count; i++) {
        if (!cj->entries[i].obsolete) {
            if (new_count != i) {
                cj->entries[new_count] = cj->entries[i];
            }
            new_count++;
        } else {
            removed++;
            cj->space_reclaimed += BLOCK_SIZE;
        }
    }

    cj->entry_count = new_count;
    return removed;
}

void cj_destroy(CompactingJournal *cj) {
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
