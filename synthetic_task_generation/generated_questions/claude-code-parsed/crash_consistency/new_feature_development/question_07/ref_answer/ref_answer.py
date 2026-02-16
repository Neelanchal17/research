#!/usr/bin/env python3
"""
Reference answer for: Atomic Block Group Writes
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_IMPLEMENTATION = '''
void abm_init(AtomicBlockMgr *abm) {
    memset(abm, 0, sizeof(AtomicBlockMgr));
}

int abm_begin_group(AtomicBlockMgr *abm) {
    if (abm->group_count >= MAX_GROUPS) return -1;
    int g = abm->group_count++;
    memset(&abm->groups[g], 0, sizeof(BlockGroup));
    return g;
}

bool abm_add_block(AtomicBlockMgr *abm, int group_id, int block_id, const uint8_t *data) {
    if (group_id < 0 || group_id >= abm->group_count) return false;
    BlockGroup *g = &abm->groups[group_id];
    if (g->block_count >= MAX_GROUP_SIZE) return false;
    int idx = g->block_count++;
    g->block_ids[idx] = block_id;
    memcpy(g->data[idx], data, BLOCK_SIZE);
    return true;
}

bool abm_commit_group(AtomicBlockMgr *abm, int group_id) {
    if (group_id < 0 || group_id >= abm->group_count) return false;
    abm->groups[group_id].committed = true;
    return true;
}

bool abm_apply_group(AtomicBlockMgr *abm, int group_id) {
    if (group_id < 0 || group_id >= abm->group_count) return false;
    BlockGroup *g = &abm->groups[group_id];
    if (!g->committed) return false;
    for (int i = 0; i < g->block_count; i++) {
        memcpy(abm->disk[g->block_ids[i]], g->data[i], BLOCK_SIZE);
    }
    g->applied = true;
    return true;
}

int abm_recover(AtomicBlockMgr *abm) {
    int recovered = 0;
    for (int i = 0; i < abm->group_count; i++) {
        if (abm->groups[i].committed && !abm->groups[i].applied) {
            abm_apply_group(abm, i);
            recovered++;
        }
    }
    return recovered;
}

bool abm_read_block(AtomicBlockMgr *abm, int block_id, uint8_t *out) {
    memcpy(out, abm->disk[block_id], BLOCK_SIZE);
    return true;
}
'''

def get_reference_answer() -> str:
    return REFERENCE_IMPLEMENTATION

def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=REFERENCE_IMPLEMENTATION)

if __name__ == "__main__":
    print(get_reference_answer())
