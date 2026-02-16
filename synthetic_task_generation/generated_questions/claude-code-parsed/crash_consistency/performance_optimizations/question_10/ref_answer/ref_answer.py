#!/usr/bin/env python3
"""
Reference answer for: # Task: Lazy Writeback Manager

Answer Derivation:
    Implements lazy writeback to delay syncing dirty blocks until necessary.
    Tracks dirty blocks with age information and writes back based on age or explicit sync.
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure


REFERENCE_IMPLEMENTATION = '''
void lw_init(LazyWriteback *lw, double max_age_ms, int max_blocks) {
    memset(lw, 0, sizeof(LazyWriteback));
    lw->max_dirty_age_ms = max_age_ms;
    lw->max_dirty_blocks = max_blocks > MAX_DIRTY ? MAX_DIRTY : max_blocks;
    lw->dirty_count = 0;
    lw->writebacks_performed = 0;
    lw->bytes_written = 0;
}

bool lw_mark_dirty(LazyWriteback *lw, uint64_t block_id, const uint8_t *data) {
    // Check if block already dirty - update it
    for (int i = 0; i < lw->dirty_count; i++) {
        if (lw->dirty[i].block_id == block_id) {
            memcpy(lw->dirty[i].data, data, BLOCK_SIZE);
            lw->dirty[i].dirty_time = time(NULL);
            lw->dirty[i].synced = false;
            return true;
        }
    }

    // Add new dirty block
    if (lw->dirty_count >= lw->max_dirty_blocks) {
        return false;  // Would need to flush first
    }

    lw->dirty[lw->dirty_count].block_id = block_id;
    memcpy(lw->dirty[lw->dirty_count].data, data, BLOCK_SIZE);
    lw->dirty[lw->dirty_count].dirty_time = time(NULL);
    lw->dirty[lw->dirty_count].synced = false;
    lw->dirty_count++;
    return true;
}

int lw_writeback_expired(LazyWriteback *lw) {
    time_t now = time(NULL);
    int written = 0;

    for (int i = 0; i < lw->dirty_count; i++) {
        double age_ms = difftime(now, lw->dirty[i].dirty_time) * 1000;
        if (age_ms >= lw->max_dirty_age_ms && !lw->dirty[i].synced) {
            // "Write" the block (in real impl would go to disk)
            lw->dirty[i].synced = true;
            lw->writebacks_performed++;
            lw->bytes_written += BLOCK_SIZE;
            written++;
        }
    }

    // Remove synced blocks
    int new_count = 0;
    for (int i = 0; i < lw->dirty_count; i++) {
        if (!lw->dirty[i].synced) {
            if (new_count != i) {
                lw->dirty[new_count] = lw->dirty[i];
            }
            new_count++;
        }
    }
    lw->dirty_count = new_count;

    return written;
}

int lw_writeback_all(LazyWriteback *lw) {
    int written = 0;

    for (int i = 0; i < lw->dirty_count; i++) {
        if (!lw->dirty[i].synced) {
            // "Write" the block
            lw->dirty[i].synced = true;
            lw->writebacks_performed++;
            lw->bytes_written += BLOCK_SIZE;
            written++;
        }
    }

    // Clear all
    lw->dirty_count = 0;
    return written;
}

bool lw_sync_block(LazyWriteback *lw, uint64_t block_id) {
    for (int i = 0; i < lw->dirty_count; i++) {
        if (lw->dirty[i].block_id == block_id && !lw->dirty[i].synced) {
            lw->dirty[i].synced = true;
            lw->writebacks_performed++;
            lw->bytes_written += BLOCK_SIZE;

            // Remove from dirty list
            for (int j = i; j < lw->dirty_count - 1; j++) {
                lw->dirty[j] = lw->dirty[j + 1];
            }
            lw->dirty_count--;
            return true;
        }
    }
    return false;
}

void lw_destroy(LazyWriteback *lw) {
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
