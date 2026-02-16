#!/usr/bin/env python3
"""
Reference answer for: Garbage Collection Livelock Bug
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

MCQ_ANSWER = "B"

REFERENCE_CODE = '''
// Fixed implementation using reserved pages for GC writes

int ftl_write_internal(struct ftl *ftl, uint64_t lba, void *data, bool is_gc_write) {
    if (is_gc_write) {
        // Use reserved pages for GC writes - don't trigger more GC
        ftl->reserved_pages--;
    } else {
        ftl->free_pages--;
    }
    return 0;
}

int ftl_write(struct ftl *ftl, uint64_t lba, void *data) {
    return ftl_write_internal(ftl, lba, data, false);
}

int gc_collect_block(struct ftl *ftl, int block) {
    ftl->gc_depth++;
    if (ftl->gc_depth > ftl->max_gc_depth) {
        ftl->max_gc_depth = ftl->gc_depth;
    }

    for (int page = 0; page < PAGES_PER_BLOCK; page++) {
        if (is_valid(ftl, block, page)) {
            void *data = nand_read(block, page);
            uint64_t lba = get_lba(ftl, block, page);
            // Use internal write with GC flag to avoid triggering more GC
            ftl_write_internal(ftl, lba, data, true);
        }
    }
    nand_erase(block);
    ftl->free_pages += PAGES_PER_BLOCK;

    ftl->gc_depth--;
    return 0;
}

void check_gc_needed(struct ftl *ftl) {
    if (ftl->gc_depth == 0 && ftl->free_pages < GC_THRESHOLD) {
        int victim = select_victim_block(ftl);
        gc_collect_block(ftl, victim);
    }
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
