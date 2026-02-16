#!/usr/bin/env python3
"""
Reference answer for: Performance Optimization Question 3: DMA Buffer Alignment Optimization
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure


REFERENCE_IMPLEMENTATION = '''
void dma_alloc_init(struct dma_allocator *a, uint8_t *pool, size_t pool_size, size_t page_size) {
    a->pool = pool;
    a->pool_size = pool_size;
    a->page_size = page_size;
    a->allocated_bytes = 0;
    a->wasted_bytes = 0;
    a->allocation_count = 0;

    /* Initialize free list with entire pool */
    a->free_list = (struct free_block *)pool;
    a->free_list->size = pool_size;
    a->free_list->next = NULL;
}

void *dma_alloc(struct dma_allocator *a, size_t size, size_t align) {
    struct free_block **prev = &a->free_list;
    struct free_block *curr = a->free_list;

    while (curr) {
        uintptr_t addr = (uintptr_t)curr;
        uintptr_t aligned_addr = (addr + align - 1) & ~(align - 1);
        size_t padding = aligned_addr - addr;
        size_t total_needed = padding + size;
        size_t original_size = curr->size;

        if (original_size >= total_needed) {
            /* Found suitable block */
            void *result;

            if (padding > 0 && padding >= sizeof(struct free_block)) {
                /* Split off padding as new free block */
                struct free_block *pad_block = curr;
                struct free_block *next_block = curr->next;

                pad_block->size = padding;
                result = (void *)aligned_addr;

                /* Remaining size after allocation */
                size_t remaining_size = original_size - padding - size;

                if (remaining_size >= sizeof(struct free_block)) {
                    struct free_block *remain = (struct free_block *)((uint8_t *)result + size);
                    remain->size = remaining_size;
                    remain->next = next_block;
                    pad_block->next = remain;
                } else {
                    pad_block->next = next_block;
                    /* Add unused space to wasted */
                    a->wasted_bytes += remaining_size;
                }
            } else {
                /* No padding block needed */
                result = (void *)aligned_addr;
                size_t remaining_size = original_size - total_needed;

                if (remaining_size >= sizeof(struct free_block)) {
                    struct free_block *remain = (struct free_block *)((uint8_t *)result + size);
                    remain->size = remaining_size;
                    remain->next = curr->next;
                    *prev = remain;
                } else {
                    *prev = curr->next;
                    a->wasted_bytes += remaining_size;
                }
                a->wasted_bytes += padding;
            }

            a->allocated_bytes += size;
            a->allocation_count++;
            return result;
        }
        prev = &curr->next;
        curr = curr->next;
    }
    return NULL;
}

void dma_free(struct dma_allocator *a, void *ptr, size_t size) {
    if (!ptr) return;

    struct free_block *block = (struct free_block *)ptr;
    block->size = size;
    block->next = a->free_list;
    a->free_list = block;

    a->allocated_bytes -= size;
    if (a->allocation_count > 0) a->allocation_count--;
}

double dma_get_fragmentation(struct dma_allocator *a) {
    if (a->pool_size == 0) return 0.0;
    size_t free_bytes = 0;
    struct free_block *curr = a->free_list;
    while (curr) {
        free_bytes += curr->size;
        curr = curr->next;
    }
    size_t used = a->pool_size - free_bytes;
    if (used == 0) return 0.0;
    return (double)a->wasted_bytes / (used + a->wasted_bytes);
}

double dma_get_utilization(struct dma_allocator *a) {
    if (a->pool_size == 0) return 0.0;
    return (double)a->allocated_bytes / a->pool_size;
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
