#!/usr/bin/env python3
"""Reference answer for NFSv4-Style Delegation Support Implementation"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_CODE = '''
void delegation_manager_init(delegation_manager_t *mgr, double recall_timeout, double grace_period) {
    mgr->recall_timeout = recall_timeout;
    mgr->grace_period_duration = grace_period;
    mgr->grace_period_start = 0.0;
    mgr->grace_period_active = false;
    mgr->delegation_count = 0;
    mgr->next_delegation_id = 1;
    mgr->pre_restart_count = 0;
    for (int i = 0; i < MAX_DELEGATIONS; i++) {
        mgr->delegations[i].in_use = false;
        mgr->pre_restart_records[i].in_use = false;
    }
}

/* Helper: get file delegations count for internal use */
static int get_file_delegations_internal(delegation_manager_t *mgr, uint32_t inode_num,
                                         delegation_t **results, int max_results) {
    int count = 0;
    for (int i = 0; i < MAX_DELEGATIONS && count < max_results; i++) {
        if (mgr->delegations[i].in_use && mgr->delegations[i].inode_num == inode_num) {
            results[count++] = &mgr->delegations[i];
        }
    }
    return count;
}

int request_delegation(delegation_manager_t *mgr, const char *client_id,
                       uint32_t inode_num, int access_mode, delegation_t *deleg_out) {
    delegation_t *existing[MAX_DELEGATIONS];
    int existing_count = get_file_delegations_internal(mgr, inode_num, existing, MAX_DELEGATIONS);

    int deleg_type;
    if (access_mode == ACCESS_WRITE || access_mode == ACCESS_READ_WRITE) {
        /* Write delegation: cannot grant if any existing delegations */
        if (existing_count > 0) {
            return -1;
        }
        deleg_type = DELEG_TYPE_WRITE;
    } else {
        /* Read delegation: check for existing write delegation by another client */
        for (int i = 0; i < existing_count; i++) {
            if (existing[i]->delegation_type == DELEG_TYPE_WRITE &&
                strcmp(existing[i]->client_id, client_id) != 0) {
                return -1;
            }
        }
        deleg_type = DELEG_TYPE_READ;
    }

    /* Find an empty slot */
    int slot = -1;
    for (int i = 0; i < MAX_DELEGATIONS; i++) {
        if (!mgr->delegations[i].in_use) {
            slot = i;
            break;
        }
    }

    if (slot < 0) {
        return -1;  /* No available slot */
    }

    delegation_t *deleg = &mgr->delegations[slot];
    generate_delegation_id(mgr, deleg->delegation_id);
    strncpy(deleg->client_id, client_id, MAX_CLIENT_ID - 1);
    deleg->client_id[MAX_CLIENT_ID - 1] = '\\0';
    deleg->inode_num = inode_num;
    deleg->delegation_type = deleg_type;
    deleg->granted_at = get_current_time();
    deleg->recalled = false;
    deleg->recall_reason = 0;
    deleg->in_use = true;
    mgr->delegation_count++;

    if (deleg_out) {
        *deleg_out = *deleg;
    }

    return 0;
}

int recall_delegation(delegation_manager_t *mgr, const char *delegation_id, int reason) {
    for (int i = 0; i < MAX_DELEGATIONS; i++) {
        if (mgr->delegations[i].in_use &&
            strcmp(mgr->delegations[i].delegation_id, delegation_id) == 0) {
            mgr->delegations[i].recalled = true;
            mgr->delegations[i].recall_reason = reason;
            return 0;
        }
    }
    return -1;
}

int return_delegation(delegation_manager_t *mgr, const char *delegation_id) {
    for (int i = 0; i < MAX_DELEGATIONS; i++) {
        if (mgr->delegations[i].in_use &&
            strcmp(mgr->delegations[i].delegation_id, delegation_id) == 0) {
            mgr->delegations[i].in_use = false;
            mgr->delegation_count--;
            return 0;
        }
    }
    return -1;
}

int check_access(delegation_manager_t *mgr, const char *client_id, uint32_t inode_num,
                 int access_mode, char *recall_delegation_id) {
    recall_delegation_id[0] = '\\0';

    delegation_t *existing[MAX_DELEGATIONS];
    int existing_count = get_file_delegations_internal(mgr, inode_num, existing, MAX_DELEGATIONS);

    if (existing_count == 0) {
        return 0;  /* Access allowed, no delegations */
    }

    if (access_mode == ACCESS_READ) {
        /* Check for write delegation by another client */
        for (int i = 0; i < existing_count; i++) {
            if (existing[i]->delegation_type == DELEG_TYPE_WRITE &&
                strcmp(existing[i]->client_id, client_id) != 0) {
                strncpy(recall_delegation_id, existing[i]->delegation_id, MAX_DELEGATION_ID);
                return -1;
            }
        }
        return 0;
    } else {
        /* Write access needs all delegations from other clients to be recalled */
        for (int i = 0; i < existing_count; i++) {
            if (strcmp(existing[i]->client_id, client_id) != 0) {
                strncpy(recall_delegation_id, existing[i]->delegation_id, MAX_DELEGATION_ID);
                return -1;
            }
        }
        return 0;
    }
}

int get_delegation(delegation_manager_t *mgr, const char *delegation_id, delegation_t *deleg_out) {
    for (int i = 0; i < MAX_DELEGATIONS; i++) {
        if (mgr->delegations[i].in_use &&
            strcmp(mgr->delegations[i].delegation_id, delegation_id) == 0) {
            if (deleg_out) {
                *deleg_out = mgr->delegations[i];
            }
            return 0;
        }
    }
    return -1;
}

int get_client_delegations(delegation_manager_t *mgr, const char *client_id,
                           delegation_t delegations[], int max_delegations) {
    int count = 0;
    for (int i = 0; i < MAX_DELEGATIONS && count < max_delegations; i++) {
        if (mgr->delegations[i].in_use &&
            strcmp(mgr->delegations[i].client_id, client_id) == 0) {
            delegations[count++] = mgr->delegations[i];
        }
    }
    return count;
}

int get_file_delegations(delegation_manager_t *mgr, uint32_t inode_num,
                         delegation_t delegations[], int max_delegations) {
    int count = 0;
    for (int i = 0; i < MAX_DELEGATIONS && count < max_delegations; i++) {
        if (mgr->delegations[i].in_use && mgr->delegations[i].inode_num == inode_num) {
            delegations[count++] = mgr->delegations[i];
        }
    }
    return count;
}

int is_recall_complete(delegation_manager_t *mgr, const char *delegation_id) {
    for (int i = 0; i < MAX_DELEGATIONS; i++) {
        if (mgr->delegations[i].in_use &&
            strcmp(mgr->delegations[i].delegation_id, delegation_id) == 0) {
            return 0;  /* Delegation still exists, recall not complete */
        }
    }
    return 1;  /* Delegation not found, recall is complete */
}

void start_grace_period(delegation_manager_t *mgr) {
    /* Save current delegations for reclaim */
    mgr->pre_restart_count = 0;
    for (int i = 0; i < MAX_DELEGATIONS; i++) {
        if (mgr->delegations[i].in_use) {
            pre_restart_record_t *rec = &mgr->pre_restart_records[mgr->pre_restart_count];
            strncpy(rec->client_id, mgr->delegations[i].client_id, MAX_CLIENT_ID);
            rec->inode_num = mgr->delegations[i].inode_num;
            rec->delegation_type = mgr->delegations[i].delegation_type;
            rec->in_use = true;
            mgr->pre_restart_count++;
        }
    }

    mgr->grace_period_start = get_current_time();
    mgr->grace_period_active = true;
}

int is_grace_period_active(delegation_manager_t *mgr) {
    if (!mgr->grace_period_active) {
        return 0;
    }
    double now = get_current_time();
    if (now >= mgr->grace_period_start + mgr->grace_period_duration) {
        mgr->grace_period_active = false;
        return 0;
    }
    return 1;
}

int reclaim_delegation(delegation_manager_t *mgr, const char *client_id,
                       uint32_t inode_num, int delegation_type, delegation_t *deleg_out) {
    if (!is_grace_period_active(mgr)) {
        return -1;
    }

    /* Find matching pre-restart record */
    for (int i = 0; i < mgr->pre_restart_count; i++) {
        pre_restart_record_t *rec = &mgr->pre_restart_records[i];
        if (rec->in_use &&
            strcmp(rec->client_id, client_id) == 0 &&
            rec->inode_num == inode_num &&
            rec->delegation_type == delegation_type) {

            /* Find an empty slot for the new delegation */
            int slot = -1;
            for (int j = 0; j < MAX_DELEGATIONS; j++) {
                if (!mgr->delegations[j].in_use) {
                    slot = j;
                    break;
                }
            }

            if (slot < 0) {
                return -1;
            }

            delegation_t *deleg = &mgr->delegations[slot];
            generate_delegation_id(mgr, deleg->delegation_id);
            strncpy(deleg->client_id, client_id, MAX_CLIENT_ID - 1);
            deleg->client_id[MAX_CLIENT_ID - 1] = '\\0';
            deleg->inode_num = inode_num;
            deleg->delegation_type = delegation_type;
            deleg->granted_at = get_current_time();
            deleg->recalled = false;
            deleg->recall_reason = 0;
            deleg->in_use = true;
            mgr->delegation_count++;

            if (deleg_out) {
                *deleg_out = *deleg;
            }

            return 0;
        }
    }

    return -1;
}
'''

def get_reference_answer():
    return REFERENCE_CODE


def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=REFERENCE_CODE)

if __name__ == "__main__":
    print(get_reference_answer())
