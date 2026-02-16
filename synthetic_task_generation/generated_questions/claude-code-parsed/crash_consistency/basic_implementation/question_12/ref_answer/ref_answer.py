#!/usr/bin/env python3
"""
Reference answer for: Crash Injection Tester
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_IMPLEMENTATION = '''
void crash_injector_init(CrashInjector *ci, MockStorage *storage) {
    ci->storage = storage;
    ci->crash_op = OP_WRITE;
    ci->crash_count = -1;
    memset(ci->op_counters, 0, sizeof(ci->op_counters));
    ci->crashed = false;
    memset(ci->has_pending, 0, sizeof(ci->has_pending));
}

void crash_injector_set_crash_point(CrashInjector *ci, OpType op, int count) {
    ci->crash_op = op;
    ci->crash_count = count;
}

bool crash_injector_write(CrashInjector *ci, int block_id, const uint8_t *data) {
    if (ci->crashed || block_id < 0 || block_id >= MAX_BLOCKS) return false;
    ci->op_counters[OP_WRITE]++;
    if (ci->crash_op == OP_WRITE && ci->op_counters[OP_WRITE] >= ci->crash_count) {
        ci->crashed = true;
        return false;
    }
    memcpy(ci->pending[block_id], data, BLOCK_SIZE);
    ci->has_pending[block_id] = true;
    return true;
}

bool crash_injector_sync(CrashInjector *ci) {
    if (ci->crashed) return false;
    ci->op_counters[OP_SYNC]++;
    if (ci->crash_op == OP_SYNC && ci->op_counters[OP_SYNC] >= ci->crash_count) {
        ci->crashed = true;
        return false;
    }
    for (int i = 0; i < MAX_BLOCKS; i++) {
        if (ci->has_pending[i]) {
            memcpy(ci->storage->blocks[i], ci->pending[i], BLOCK_SIZE);
            ci->storage->valid[i] = true;
            ci->has_pending[i] = false;
        }
    }
    return true;
}

bool crash_injector_has_crashed(CrashInjector *ci) {
    return ci->crashed;
}

bool crash_injector_get_persisted(CrashInjector *ci, int block_id, uint8_t *out) {
    if (block_id < 0 || block_id >= MAX_BLOCKS) return false;
    if (!ci->storage->valid[block_id]) return false;
    memcpy(out, ci->storage->blocks[block_id], BLOCK_SIZE);
    return true;
}

void crash_injector_reset(CrashInjector *ci) {
    ci->crashed = false;
    memset(ci->op_counters, 0, sizeof(ci->op_counters));
    memset(ci->has_pending, 0, sizeof(ci->has_pending));
}
'''

def get_reference_answer() -> str:
    return REFERENCE_IMPLEMENTATION

def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=REFERENCE_IMPLEMENTATION)

if __name__ == "__main__":
    print(get_reference_answer())
