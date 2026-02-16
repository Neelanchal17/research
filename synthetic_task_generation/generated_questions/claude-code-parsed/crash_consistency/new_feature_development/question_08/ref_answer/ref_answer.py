#!/usr/bin/env python3
"""
Reference answer for: Revoke Record Manager
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_IMPLEMENTATION = '''
void rm_init(RevokeManager *rm) {
    memset(rm, 0, sizeof(RevokeManager));
    rm->next_lsn = 1;
}

uint64_t rm_log_write(RevokeManager *rm, uint64_t block_id, const uint8_t *data) {
    if (rm->log_count >= MAX_LOG_ENTRIES) return 0;
    LogEntry *e = &rm->log[rm->log_count++];
    e->lsn = rm->next_lsn++;
    e->block_id = block_id;
    memcpy(e->data, data, 256);
    e->is_revoke = false;
    return e->lsn;
}

uint64_t rm_add_revoke(RevokeManager *rm, uint64_t block_id) {
    if (rm->revoke_count >= MAX_REVOKES) return 0;
    uint64_t lsn = rm->next_lsn++;
    rm->revokes[rm->revoke_count].block_id = block_id;
    rm->revokes[rm->revoke_count].revoke_lsn = lsn;
    rm->revoke_count++;
    return lsn;
}

bool rm_is_revoked(RevokeManager *rm, uint64_t block_id, uint64_t write_lsn) {
    for (int i = 0; i < rm->revoke_count; i++) {
        if (rm->revokes[i].block_id == block_id && write_lsn < rm->revokes[i].revoke_lsn)
            return true;
    }
    return false;
}

int rm_replay_safe(RevokeManager *rm, void (*callback)(uint64_t, const uint8_t*)) {
    int replayed = 0;
    for (int i = 0; i < rm->log_count; i++) {
        if (!rm->log[i].is_revoke && !rm_is_revoked(rm, rm->log[i].block_id, rm->log[i].lsn)) {
            callback(rm->log[i].block_id, rm->log[i].data);
            replayed++;
        }
    }
    return replayed;
}

void rm_clear_revokes(RevokeManager *rm) {
    rm->revoke_count = 0;
}
'''

def get_reference_answer() -> str:
    return REFERENCE_IMPLEMENTATION

def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=REFERENCE_IMPLEMENTATION)

if __name__ == "__main__":
    print(get_reference_answer())
