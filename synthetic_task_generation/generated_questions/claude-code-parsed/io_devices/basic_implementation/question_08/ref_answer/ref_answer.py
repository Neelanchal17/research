#!/usr/bin/env python3
"""
Reference answer for: Basic Implementation Question 8: Device Buffer Pool
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_IMPLEMENTATION = '''
void pool_init(struct buffer_pool *pool, int num_buffers, size_t buffer_size) {
    pool->num_buffers = num_buffers;
    pool->buffer_size = buffer_size;
    pool->buffers = (uint8_t **)malloc(num_buffers * sizeof(uint8_t *));
    pool->allocated = (bool *)malloc(num_buffers * sizeof(bool));
    pool->free_list = (int *)malloc(num_buffers * sizeof(int));
    pool->free_top = num_buffers - 1;

    for (int i = 0; i < num_buffers; i++) {
        pool->buffers[i] = (uint8_t *)malloc(buffer_size);
        pool->allocated[i] = false;
        /* Store in reverse order so allocations return 0, 1, 2... */
        pool->free_list[num_buffers - 1 - i] = i;
    }
}

void pool_destroy(struct buffer_pool *pool) {
    for (int i = 0; i < pool->num_buffers; i++) {
        free(pool->buffers[i]);
    }
    free(pool->buffers);
    free(pool->allocated);
    free(pool->free_list);
}

int pool_allocate(struct buffer_pool *pool) {
    if (pool->free_top < 0) {
        return -1;  /* No free buffers */
    }
    int buffer_id = pool->free_list[pool->free_top--];
    pool->allocated[buffer_id] = true;
    return buffer_id;
}

bool pool_release(struct buffer_pool *pool, int buffer_id) {
    if (buffer_id < 0 || buffer_id >= pool->num_buffers) {
        return false;
    }
    if (!pool->allocated[buffer_id]) {
        return false;
    }
    pool->allocated[buffer_id] = false;
    pool->free_list[++pool->free_top] = buffer_id;
    return true;
}

uint8_t *pool_get_buffer(struct buffer_pool *pool, int buffer_id) {
    if (buffer_id < 0 || buffer_id >= pool->num_buffers) {
        return NULL;
    }
    return pool->buffers[buffer_id];
}

int pool_available_count(struct buffer_pool *pool) {
    return pool->free_top + 1;
}

bool pool_is_allocated(struct buffer_pool *pool, int buffer_id) {
    if (buffer_id < 0 || buffer_id >= pool->num_buffers) {
        return false;
    }
    return pool->allocated[buffer_id];
}
'''

def get_reference_answer() -> str:
    """Return the reference implementation."""
    return REFERENCE_IMPLEMENTATION

def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=REFERENCE_IMPLEMENTATION)

if __name__ == "__main__":
    print(get_reference_answer())
