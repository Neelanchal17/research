#!/usr/bin/env python3
"""
Reference answer for: # Task: Metadata-Only Journaling

Answer Derivation:
    Implements metadata-only journaling mode to reduce journal overhead.
    Only metadata blocks are journaled; data blocks bypass the journal for improved throughput.
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure


REFERENCE_IMPLEMENTATION = '''
void mj_init(MetadataJournal *mj, bool metadata_only) {
    memset(mj, 0, sizeof(MetadataJournal));
    mj->metadata_only = metadata_only;
    mj->entry_count = 0;
    mj->metadata_journaled = 0;
    mj->data_skipped = 0;
    mj->bytes_saved = 0;
}

bool mj_journal_write(MetadataJournal *mj, uint64_t block_id, BlockType type, const uint8_t *data) {
    // In metadata-only mode, skip data blocks
    if (mj->metadata_only && type == BLOCK_DATA) {
        mj->data_skipped++;
        mj->bytes_saved += BLOCK_SIZE;
        return true;  // "Success" - data goes directly to disk location
    }

    // Journal the block (metadata, or any block in full mode)
    if (mj->entry_count >= MAX_ENTRIES) {
        return false;  // Journal full
    }

    JournalEntry *entry = &mj->entries[mj->entry_count];
    entry->block_id = block_id;
    entry->type = type;
    memcpy(entry->data, data, BLOCK_SIZE);
    mj->entry_count++;

    if (type == BLOCK_METADATA) {
        mj->metadata_journaled++;
    }

    return true;
}

bool mj_commit(MetadataJournal *mj) {
    // In real implementation, would:
    // 1. Write commit record to journal
    // 2. Sync journal
    // 3. Write blocks to final locations
    // 4. Clear journal

    // For simulation, just clear entries
    mj->entry_count = 0;
    return true;
}

void mj_destroy(MetadataJournal *mj) {
    // Nothing dynamic to free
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
