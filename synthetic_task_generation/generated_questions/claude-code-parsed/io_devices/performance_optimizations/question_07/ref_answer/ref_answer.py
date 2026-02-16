#!/usr/bin/env python3
"""
Reference answer for: Performance Optimization Question 7: Zero-Copy I/O Implementation
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure


REFERENCE_IMPLEMENTATION = '''
void zc_init(struct zero_copy_io *zc, struct device *dev, size_t page_size) {
    zc->dev = dev;
    zc->page_size = page_size;
    zc->copy_count = 0;
    zc->remap_count = 0;
    zc->bytes_copied = 0;
    zc->bytes_remapped = 0;
}

int zc_read_to_user(struct zero_copy_io *zc, uint64_t offset, uint64_t user_addr, size_t size) {
    uint64_t dev_addr = (uint64_t)(zc->dev->buffer) + offset;

    /* Check alignment */
    bool offset_aligned = (offset % zc->page_size) == 0;
    bool user_aligned = (user_addr % zc->page_size) == 0;
    bool size_aligned = (size % zc->page_size) == 0;

    if (offset_aligned && user_aligned && size_aligned) {
        /* Use zero-copy via page remapping */
        size_t num_pages = size / zc->page_size;
        for (size_t i = 0; i < num_pages; i++) {
            sim_remap_page(dev_addr + i * zc->page_size,
                          user_addr + i * zc->page_size,
                          zc->page_size);
            zc->remap_count++;
            zc->bytes_remapped += zc->page_size;
        }
    } else {
        /* Fall back to copy */
        sim_memcpy(user_addr, dev_addr, size);
        zc->copy_count++;
        zc->bytes_copied += size;
    }
    return size;
}

int zc_write_from_user(struct zero_copy_io *zc, uint64_t user_addr, uint64_t offset, size_t size) {
    uint64_t dev_addr = (uint64_t)(zc->dev->buffer) + offset;

    bool offset_aligned = (offset % zc->page_size) == 0;
    bool user_aligned = (user_addr % zc->page_size) == 0;
    bool size_aligned = (size % zc->page_size) == 0;

    if (offset_aligned && user_aligned && size_aligned) {
        size_t num_pages = size / zc->page_size;
        for (size_t i = 0; i < num_pages; i++) {
            sim_remap_page(user_addr + i * zc->page_size,
                          dev_addr + i * zc->page_size,
                          zc->page_size);
            zc->remap_count++;
            zc->bytes_remapped += zc->page_size;
        }
    } else {
        sim_memcpy(dev_addr, user_addr, size);
        zc->copy_count++;
        zc->bytes_copied += size;
    }
    return size;
}

uint64_t zc_get_copy_count(struct zero_copy_io *zc) {
    return zc->copy_count;
}

uint64_t zc_get_remap_count(struct zero_copy_io *zc) {
    return zc->remap_count;
}

uint64_t zc_get_bytes_copied(struct zero_copy_io *zc) {
    return zc->bytes_copied;
}

uint64_t zc_get_bytes_remapped(struct zero_copy_io *zc) {
    return zc->bytes_remapped;
}
'''

def get_reference_answer() -> str:
    """Return the reference implementation."""
    return REFERENCE_IMPLEMENTATION



def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=get_reference_answer())

if __name__ == "__main__":
    print(get_reference_answer())
