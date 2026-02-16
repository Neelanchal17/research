#!/usr/bin/env python3
"""
Reference answer for: New Feature Development Question 3: Threaded Garbage Collection
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_IMPLEMENTATION = '''
void gc_init(GCContext *gc) {
    gc->state = GC_IDLE;
    gc->target_segment = -1;
    gc->live_blocks_remaining = 0;
    gc->blocks_copied = 0;
    gc->segments_cleaned = 0;
    gc->foreground_waiting = false;
}

bool gc_start(GCContext *gc, int segment, int live_blocks) {
    if (gc->state != GC_IDLE) {
        return false;
    }

    gc->target_segment = segment;
    gc->live_blocks_remaining = live_blocks;
    gc->blocks_copied = 0;
    gc->state = GC_SELECTING;

    return true;
}

bool gc_step(GCContext *gc) {
    if (gc->state == GC_IDLE) {
        return false;
    }

    if (gc->foreground_waiting) {
        return true;  /* Paused, more work to do when resumed */
    }

    switch (gc->state) {
        case GC_SELECTING:
            gc->state = GC_COPYING_LIVE;
            return true;

        case GC_COPYING_LIVE:
            if (gc->live_blocks_remaining > 0) {
                gc->live_blocks_remaining--;
                gc->blocks_copied++;
                if (gc->live_blocks_remaining == 0) {
                    gc->state = GC_UPDATING_IMAP;
                }
                return true;
            }
            gc->state = GC_UPDATING_IMAP;
            return true;

        case GC_UPDATING_IMAP:
            gc->state = GC_FREEING;
            return true;

        case GC_FREEING:
            gc->segments_cleaned++;
            gc->state = GC_IDLE;
            gc->target_segment = -1;
            return false;

        default:
            return false;
    }
}

bool gc_is_active(GCContext *gc) {
    return gc->state != GC_IDLE;
}

GCState gc_get_state(GCContext *gc) {
    return gc->state;
}

void gc_yield(GCContext *gc) {
    gc->foreground_waiting = true;
}

void gc_resume(GCContext *gc) {
    gc->foreground_waiting = false;
}

int gc_get_cleaned(GCContext *gc) {
    return gc->segments_cleaned;
}
'''

def get_reference_answer() -> str:
    return REFERENCE_IMPLEMENTATION

def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=REFERENCE_IMPLEMENTATION)

if __name__ == "__main__":
    print(get_reference_answer())
