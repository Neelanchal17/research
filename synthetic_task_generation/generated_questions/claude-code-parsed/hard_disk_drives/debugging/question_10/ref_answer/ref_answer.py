#!/usr/bin/env python3
"""
Reference answer for: Disk Cache Write-Back Bug
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

MCQ_ANSWER = "B"

REFERENCE_CODE = '''
int evict_entry(struct disk_cache *c, int idx) {
    if (c->entries[idx].valid && c->entries[idx].dirty) {
        int ret = c->write_disk(c->entries[idx].track, c->entries[idx].data);
        if (ret != 0) return -1;
    }
    c->entries[idx].valid = 0;
    c->entries[idx].dirty = 0;
    return 0;
}

int flush_cache(struct disk_cache *c) {
    int errors = 0;
    for (int i = 0; i < CACHE_SIZE; i++) {
        if (c->entries[i].valid && c->entries[i].dirty) {
            int ret = c->write_disk(c->entries[i].track, c->entries[i].data);
            if (ret == 0) {
                c->entries[i].dirty = 0;
            } else {
                errors++;
            }
        }
    }
    return errors;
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
