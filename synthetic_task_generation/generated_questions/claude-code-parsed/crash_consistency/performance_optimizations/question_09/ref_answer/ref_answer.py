#!/usr/bin/env python3
"""
Reference answer for: # Task: Delta Journaling

Answer Derivation:
    Implements delta journaling to reduce journal write overhead.
    Only stores the differences (deltas) between old and new block versions.
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure


REFERENCE_IMPLEMENTATION = '''
void dj_init(DeltaJournal *dj, int max_entries) {
    memset(dj, 0, sizeof(DeltaJournal));
    dj->entries = (DeltaEntry *)calloc(max_entries, sizeof(DeltaEntry));
    dj->max_entries = max_entries;
    dj->entry_count = 0;
    dj->full_blocks_saved = 0;
    dj->bytes_saved = 0;
}

bool dj_compute_delta(const uint8_t *old_block, const uint8_t *new_block, DeltaEntry *out) {
    memset(out, 0, sizeof(DeltaEntry));
    out->delta_count = 0;
    out->total_delta_size = 0;

    int i = 0;
    while (i < BLOCK_SIZE && out->delta_count < MAX_DELTAS) {
        // Skip matching bytes
        while (i < BLOCK_SIZE && old_block[i] == new_block[i]) {
            i++;
        }

        if (i >= BLOCK_SIZE) break;

        // Found difference - find extent
        int start = i;
        while (i < BLOCK_SIZE && old_block[i] != new_block[i]) {
            i++;
            // Limit delta length to avoid fragmentation
            if (i - start >= 256) break;
        }

        int length = i - start;
        Delta *d = &out->deltas[out->delta_count];
        d->offset = start;
        d->length = length;
        d->data = (uint8_t *)malloc(length);
        memcpy(d->data, new_block + start, length);
        out->total_delta_size += length + 4;  // data + offset/length overhead
        out->delta_count++;
    }

    return out->delta_count > 0 || memcmp(old_block, new_block, BLOCK_SIZE) == 0;
}

bool dj_append(DeltaJournal *dj, uint64_t block_id, const uint8_t *old_block, const uint8_t *new_block) {
    if (dj->entry_count >= dj->max_entries) return false;

    DeltaEntry *entry = &dj->entries[dj->entry_count];
    if (!dj_compute_delta(old_block, new_block, entry)) {
        return false;
    }

    entry->block_id = block_id;

    // Calculate savings
    if (entry->total_delta_size < BLOCK_SIZE) {
        dj->bytes_saved += BLOCK_SIZE - entry->total_delta_size;
        dj->full_blocks_saved++;
    }

    dj->entry_count++;
    return true;
}

bool dj_apply_delta(const uint8_t *base_block, const DeltaEntry *delta, uint8_t *out_block) {
    // Start with base block
    memcpy(out_block, base_block, BLOCK_SIZE);

    // Apply each delta
    for (int i = 0; i < delta->delta_count; i++) {
        const Delta *d = &delta->deltas[i];
        if (d->offset + d->length > BLOCK_SIZE) return false;
        memcpy(out_block + d->offset, d->data, d->length);
    }

    return true;
}

void dj_destroy(DeltaJournal *dj) {
    if (dj->entries) {
        for (int i = 0; i < dj->entry_count; i++) {
            for (int j = 0; j < dj->entries[i].delta_count; j++) {
                free(dj->entries[i].deltas[j].data);
            }
        }
        free(dj->entries);
        dj->entries = NULL;
    }
}
'''

def get_reference_answer() -> str:
    """Return the reference answer."""
    return REFERENCE_IMPLEMENTATION



def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=get_reference_answer())

if __name__ == "__main__":
    print(get_reference_answer())
