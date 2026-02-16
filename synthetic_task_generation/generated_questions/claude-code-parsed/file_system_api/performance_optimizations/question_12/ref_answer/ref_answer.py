#!/usr/bin/env python3
"""
Reference answer for: Performance Optimizations Question 12: Write Coalescing for Metadata

This file contains the reference implementation that passes all tests.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

def get_reference_answer() -> str:
    """Return the reference answer as C code."""
    return """
void mb_init(struct metadata_batcher *mb) {
    mb->count = 0;
    mb->flush_count = 0;
    mb->update_count = 0;
    for (int i = 0; i < MAX_PENDING; i++) {
        mb->updates[i].pending = 0;
    }
}

/* Find existing entry for path */
static int mb_find(struct metadata_batcher *mb, const char *path) {
    for (int i = 0; i < mb->count; i++) {
        if (mb->updates[i].pending && strcmp(mb->updates[i].path, path) == 0) {
            return i;
        }
    }
    return -1;
}

int mb_flush(struct metadata_batcher *mb) {
    int flushed = 0;
    for (int i = 0; i < mb->count; i++) {
        if (mb->updates[i].pending) {
            mock_utimes(mb->updates[i].path, mb->updates[i].mtime);
            mb->updates[i].pending = 0;
            flushed++;
        }
    }
    mb->count = 0;
    if (flushed > 0) {
        mb->flush_count++;
    }
    return flushed;
}

int mb_update_time(struct metadata_batcher *mb, const char *path, uint64_t mtime) {
    mb->update_count++;

    /* Check if we already have an entry for this path */
    int idx = mb_find(mb, path);
    if (idx >= 0) {
        /* Coalesce: update existing entry with new time */
        mb->updates[idx].mtime = mtime;
        return 0;
    }

    /* Auto-flush if at capacity */
    if (mb->count >= MAX_PENDING) {
        mb_flush(mb);
    }

    /* Add new entry */
    idx = mb->count++;
    strncpy(mb->updates[idx].path, path, 255);
    mb->updates[idx].path[255] = '\\0';
    mb->updates[idx].mtime = mtime;
    mb->updates[idx].atime = 0;
    mb->updates[idx].mode = 0;
    mb->updates[idx].pending = 1;

    return 0;
}

int mb_update_mode(struct metadata_batcher *mb, const char *path, int mode) {
    mb->update_count++;

    /* Check if we already have an entry for this path */
    int idx = mb_find(mb, path);
    if (idx >= 0) {
        /* Coalesce: update existing entry with new mode */
        mb->updates[idx].mode = mode;
        return 0;
    }

    /* Auto-flush if at capacity */
    if (mb->count >= MAX_PENDING) {
        mb_flush(mb);
    }

    /* Add new entry */
    idx = mb->count++;
    strncpy(mb->updates[idx].path, path, 255);
    mb->updates[idx].path[255] = '\\0';
    mb->updates[idx].mtime = 0;
    mb->updates[idx].atime = 0;
    mb->updates[idx].mode = mode;
    mb->updates[idx].pending = 1;

    return 0;
}

int mb_get_pending(struct metadata_batcher *mb) {
    int count = 0;
    for (int i = 0; i < mb->count; i++) {
        if (mb->updates[i].pending) {
            count++;
        }
    }
    return count;
}

int mb_get_flush_count(struct metadata_batcher *mb) {
    return mb->flush_count;
}
"""



def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=get_reference_answer())

if __name__ == "__main__":
    print(get_reference_answer())
