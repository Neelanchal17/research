#!/usr/bin/env python3
"""
Reference answer for: Memory Leak in Cache Entry Management
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

MCQ_ANSWER = "B"

REFERENCE_CODE = '''
cache_entry_t *create_cache_entry(const char *filename, int num_chunks) {
    cache_entry_t *entry = malloc(sizeof(cache_entry_t));
    entry->filename = strdup(filename);
    entry->num_chunks = num_chunks;
    entry->chunks = malloc(sizeof(cache_data_t) * num_chunks);
    for (int i = 0; i < num_chunks; i++) {
        entry->chunks[i].data = NULL;
        entry->chunks[i].size = 0;
    }
    entry->version = 0;
    return entry;
}

void add_chunk_data(cache_entry_t *entry, int chunk_idx,
                    const char *data, size_t size) {
    if (chunk_idx >= entry->num_chunks) return;
    entry->chunks[chunk_idx].data = malloc(size);
    memcpy(entry->chunks[chunk_idx].data, data, size);
    entry->chunks[chunk_idx].size = size;
}

void evict_cache_entry(cache_t *cache, int index) {
    if (index >= cache->count) return;

    cache_entry_t *entry = cache->entries[index];

    // FIX: Free the filename (allocated by strdup)
    free(entry->filename);

    // FIX: Free each chunk's data
    for (int i = 0; i < entry->num_chunks; i++) {
        if (entry->chunks[i].data != NULL) {
            free(entry->chunks[i].data);
        }
    }

    // Free the chunks array
    free(entry->chunks);

    // Free the entry
    free(entry);

    // Clear the entry pointer and shift remaining entries
    cache->entries[index] = NULL;
    for (int i = index; i < cache->count - 1; i++) {
        cache->entries[i] = cache->entries[i + 1];
    }
    cache->count--;
}
'''

def get_reference_answer() -> dict:
    """Return the reference answer."""
    return {
        "answer": MCQ_ANSWER,
        "code": REFERENCE_CODE
    }

def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(answer=MCQ_ANSWER, code=REFERENCE_CODE)

if __name__ == "__main__":
    ans = get_reference_answer()
    print(f"MCQ Answer: {ans['answer']}")
    print(f"Reference Code:\n{ans['code']}")
