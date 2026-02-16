#!/usr/bin/env python3
"""
Reference answer for: Revoke Record Manager
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_IMPLEMENTATION = '''
void revoke_init(RevokeManager *rm) {
    rm->revoke_count = 0;
}

void revoke_add(RevokeManager *rm, int block_id, int txn_id) {
    if (rm->revoke_count < MAX_REVOKES) {
        rm->revokes[rm->revoke_count].block_id = block_id;
        rm->revokes[rm->revoke_count].txn_id = txn_id;
        rm->revoke_count++;
    }
}

bool revoke_should_replay(RevokeManager *rm, int block_id, int from_txn_id) {
    for (int i = 0; i < rm->revoke_count; i++) {
        if (rm->revokes[i].block_id == block_id && rm->revokes[i].txn_id > from_txn_id) {
            return false;
        }
    }
    return true;
}

bool revoke_is_block_revoked(RevokeManager *rm, int block_id) {
    for (int i = 0; i < rm->revoke_count; i++) {
        if (rm->revokes[i].block_id == block_id) return true;
    }
    return false;
}

int revoke_clear_before(RevokeManager *rm, int txn_id) {
    int cleared = 0;
    int new_count = 0;
    for (int i = 0; i < rm->revoke_count; i++) {
        if (rm->revokes[i].txn_id >= txn_id) {
            rm->revokes[new_count++] = rm->revokes[i];
        } else {
            cleared++;
        }
    }
    rm->revoke_count = new_count;
    return cleared;
}
'''

def get_reference_answer() -> str:
    return REFERENCE_IMPLEMENTATION

def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=REFERENCE_IMPLEMENTATION)

if __name__ == "__main__":
    print(get_reference_answer())
