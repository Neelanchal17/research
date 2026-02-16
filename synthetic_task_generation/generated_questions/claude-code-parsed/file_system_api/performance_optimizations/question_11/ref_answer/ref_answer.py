#!/usr/bin/env python3
"""
Reference answer for: Performance Optimizations Question 11: Memory-Mapped File Region Management

This file contains the reference implementation that passes all tests.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

def get_reference_answer() -> str:
    """Return the reference answer as C code."""
    return """
static int total_accesses = 0;

void mm_init(struct mmap_manager *mm, int fd, uint64_t file_size) {
    mm->fd = fd;
    mm->file_size = file_size;
    mm->region_count = 0;
    mm->map_calls = 0;
    mm->unmap_calls = 0;
    mm->hits = 0;
    total_accesses = 0;
    for (int i = 0; i < MAX_REGIONS; i++) {
        mm->regions[i].valid = 0;
        mm->regions[i].access_count = 0;
    }
}

/* Find region containing the offset */
static int mm_find_region(struct mmap_manager *mm, uint64_t region_offset) {
    for (int i = 0; i < mm->region_count; i++) {
        if (mm->regions[i].valid && mm->regions[i].file_offset == region_offset) {
            return i;
        }
    }
    return -1;
}

/* Find LRU region to evict */
static int mm_find_lru(struct mmap_manager *mm) {
    int min_idx = 0;
    int min_access = mm->regions[0].access_count;
    for (int i = 1; i < mm->region_count; i++) {
        if (mm->regions[i].access_count < min_access) {
            min_access = mm->regions[i].access_count;
            min_idx = i;
        }
    }
    return min_idx;
}

void* mm_access(struct mmap_manager *mm, uint64_t offset, size_t size) {
    /* Calculate region-aligned offset */
    uint64_t region_offset = (offset / REGION_SIZE) * REGION_SIZE;

    total_accesses++;

    /* Check if region is already mapped */
    int idx = mm_find_region(mm, region_offset);
    if (idx >= 0) {
        mm->hits++;
        mm->regions[idx].access_count = total_accesses;
        return (char*)mm->regions[idx].addr + (offset - region_offset);
    }

    /* Need to map a new region */
    if (mm->region_count < MAX_REGIONS) {
        idx = mm->region_count++;
    } else {
        /* Evict LRU region */
        idx = mm_find_lru(mm);
        if (mm->regions[idx].valid) {
            mock_munmap(mm->regions[idx].addr, mm->regions[idx].size);
            mm->unmap_calls++;
        }
    }

    /* Map new region */
    size_t map_size = REGION_SIZE;
    if (region_offset + map_size > mm->file_size) {
        map_size = mm->file_size - region_offset;
    }

    void *addr = mock_mmap(NULL, map_size, 0, 0, mm->fd, region_offset);
    mm->map_calls++;

    mm->regions[idx].file_offset = region_offset;
    mm->regions[idx].addr = addr;
    mm->regions[idx].size = map_size;
    mm->regions[idx].valid = 1;
    mm->regions[idx].access_count = total_accesses;

    return (char*)addr + (offset - region_offset);
}

void mm_release(struct mmap_manager *mm, uint64_t offset) {
    uint64_t region_offset = (offset / REGION_SIZE) * REGION_SIZE;
    int idx = mm_find_region(mm, region_offset);
    if (idx >= 0) {
        mock_munmap(mm->regions[idx].addr, mm->regions[idx].size);
        mm->regions[idx].valid = 0;
        mm->unmap_calls++;
    }
}

void mm_flush(struct mmap_manager *mm) {
    for (int i = 0; i < mm->region_count; i++) {
        if (mm->regions[i].valid) {
            mock_munmap(mm->regions[i].addr, mm->regions[i].size);
            mm->regions[i].valid = 0;
            mm->unmap_calls++;
        }
    }
    mm->region_count = 0;
}

float mm_hit_rate(struct mmap_manager *mm) {
    if (total_accesses == 0) {
        return 0.0f;
    }
    return (float)mm->hits / (float)total_accesses;
}
"""



def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=get_reference_answer())

if __name__ == "__main__":
    print(get_reference_answer())
