#!/usr/bin/env python3
"""
Reference answer for: Cache Coherence Bug - Stale Data Returned
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

MCQ_ANSWER = "B"

REFERENCE_CODE = '''
int read_cached_data(nfs_cache_entry_t *entry, char *buf, size_t count, int fh) {
    // Check if we have cached data
    if (!entry->data_valid) {
        return -1;  // Need to fetch from server
    }

    // Check if attribute cache is valid
    if (is_attr_cache_valid(entry)) {
        // Attributes are fresh, use cached data
        size_t to_copy = count < entry->data.size ? count : entry->data.size;
        memcpy(buf, entry->data.data, to_copy);
        return to_copy;
    }

    // Attribute cache expired, need to revalidate
    uint64_t server_mtime = get_server_mtime(fh);

    // Update cached attributes
    entry->attrs.mtime = server_mtime;
    entry->attrs.cache_time = time(NULL);

    // FIX: Check if mtime changed - if so, data is stale!
    if (server_mtime != entry->data.data_mtime) {
        entry->data_valid = false;
        return -1;  // Need to refetch data from server
    }

    // mtime unchanged, safe to use cached data
    size_t to_copy = count < entry->data.size ? count : entry->data.size;
    memcpy(buf, entry->data.data, to_copy);
    return to_copy;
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
