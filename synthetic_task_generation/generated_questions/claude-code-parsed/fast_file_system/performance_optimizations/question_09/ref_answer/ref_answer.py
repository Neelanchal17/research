#!/usr/bin/env python3
"""
Reference answer for: Performance Optimization Question 9: Superblock Caching

This file contains the reference implementation that passes all tests.
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure



def get_reference_answer() -> str:
    """Return the reference answer as C code."""
    return """
void sbc_init(struct sb_cache *sbc) {
    memset(&sbc->sb, 0, sizeof(sbc->sb));
    sbc->loaded = 0;
    sbc->dirty = 0;
    sbc->disk_reads = 0;
    sbc->disk_writes = 0;
}

int sbc_read(struct sb_cache *sbc, struct superblock *sb) {
    if (!sbc->loaded) {
        /* Simulate reading from disk */
        sbc->sb.magic = 0x12345678;
        sbc->sb.block_size = 4096;
        sbc->sb.total_blocks = 1000000;
        sbc->sb.free_blocks = 500000;
        sbc->loaded = 1;
        sbc->disk_reads++;
    }

    /* Return cached copy */
    memcpy(sb, &sbc->sb, sizeof(*sb));
    return 0;
}

int sbc_update(struct sb_cache *sbc, int block_delta) {
    if (!sbc->loaded) {
        struct superblock temp;
        sbc_read(sbc, &temp);
    }

    sbc->sb.free_blocks += block_delta;
    sbc->dirty = 1;

    return 0;
}

int sbc_sync(struct sb_cache *sbc) {
    if (sbc->dirty) {
        /* Write to disk */
        sbc->disk_writes++;
        sbc->dirty = 0;
    }
    return 0;
}
"""



def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=get_reference_answer())

if __name__ == "__main__":
    print(get_reference_answer())
