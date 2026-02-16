#!/usr/bin/env python3
"""
Reference answer for: Logic Error in Attribute Cache Expiration
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

MCQ_ANSWER = "B"

REFERENCE_CODE = '''
void init_cache(attr_cache_t *cache) {
    // FIX: Initialize timeout to minimum, not zero
    cache->timeout = ACREGMIN;  // was: cache->timeout = 0;
    cache->cache_time = 0;
    cache->mtime = 0;
    cache->size = 0;
    cache->mode = 0;
}

void update_cache(attr_cache_t *cache, uint64_t mtime, uint64_t size,
                  uint32_t mode, bool changed) {
    time_t now = time(NULL);

    if (changed) {
        cache->timeout = ACREGMIN;
    } else {
        // FIX: Ensure we start from at least ACREGMIN
        if (cache->timeout < ACREGMIN) {
            cache->timeout = ACREGMIN;
        } else {
            cache->timeout = cache->timeout * 2;
            if (cache->timeout > ACREGMAX) {
                cache->timeout = ACREGMAX;
            }
        }
    }

    cache->mtime = mtime;
    cache->size = size;
    cache->mode = mode;
    cache->cache_time = now;
}

bool is_cache_valid(attr_cache_t *cache) {
    time_t now = time(NULL);
    time_t age = now - cache->cache_time;

    return age < cache->timeout;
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
