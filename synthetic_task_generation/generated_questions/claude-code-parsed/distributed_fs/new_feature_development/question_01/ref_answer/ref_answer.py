#!/usr/bin/env python3
"""Reference answer for AFS-Style Callback Manager Implementation"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_CODE = '''
void callback_manager_init(callback_manager_t *mgr, double default_timeout) {
    mgr->default_timeout = default_timeout;
    mgr->callback_count = 0;
    for (int i = 0; i < MAX_CALLBACKS; i++) {
        mgr->callbacks[i].in_use = false;
    }
}

int register_callback(callback_manager_t *mgr, const char *client_id,
                      uint32_t inode_num, callback_t *cb_out) {
    /* Find an empty slot */
    int slot = -1;
    for (int i = 0; i < MAX_CALLBACKS; i++) {
        if (!mgr->callbacks[i].in_use) {
            slot = i;
            break;
        }
    }

    if (slot < 0) {
        return -1;  /* No available slot */
    }

    callback_t *cb = &mgr->callbacks[slot];
    strncpy(cb->client_id, client_id, MAX_CLIENT_ID - 1);
    cb->client_id[MAX_CLIENT_ID - 1] = '\\0';
    cb->inode_num = inode_num;
    cb->registered_at = get_current_time();
    cb->expires_at = cb->registered_at + mgr->default_timeout;
    cb->state = CB_STATE_VALID;
    cb->in_use = true;
    mgr->callback_count++;

    if (cb_out) {
        *cb_out = *cb;
    }

    return 0;
}

int break_callbacks(callback_manager_t *mgr, uint32_t inode_num,
                    const char *modifier_client_id, char broken_clients[][MAX_CLIENT_ID]) {
    int broken_count = 0;

    for (int i = 0; i < MAX_CALLBACKS; i++) {
        callback_t *cb = &mgr->callbacks[i];
        if (cb->in_use && cb->inode_num == inode_num &&
            cb->state == CB_STATE_VALID &&
            strcmp(cb->client_id, modifier_client_id) != 0) {
            cb->state = CB_STATE_BROKEN;
            strncpy(broken_clients[broken_count], cb->client_id, MAX_CLIENT_ID);
            broken_count++;
        }
    }

    return broken_count;
}

int renew_callback(callback_manager_t *mgr, const char *client_id, uint32_t inode_num) {
    for (int i = 0; i < MAX_CALLBACKS; i++) {
        callback_t *cb = &mgr->callbacks[i];
        if (cb->in_use && cb->inode_num == inode_num &&
            strcmp(cb->client_id, client_id) == 0 &&
            cb->state == CB_STATE_VALID) {
            cb->expires_at = get_current_time() + mgr->default_timeout;
            return 0;
        }
    }
    return -1;  /* Not found or not valid */
}

int cleanup_expired(callback_manager_t *mgr) {
    int cleaned = 0;
    double now = get_current_time();

    for (int i = 0; i < MAX_CALLBACKS; i++) {
        callback_t *cb = &mgr->callbacks[i];
        if (cb->in_use && cb->state == CB_STATE_VALID && now > cb->expires_at) {
            cb->in_use = false;
            mgr->callback_count--;
            cleaned++;
        }
    }

    return cleaned;
}

int get_callback_state(callback_manager_t *mgr, const char *client_id, uint32_t inode_num) {
    for (int i = 0; i < MAX_CALLBACKS; i++) {
        callback_t *cb = &mgr->callbacks[i];
        if (cb->in_use && cb->inode_num == inode_num &&
            strcmp(cb->client_id, client_id) == 0) {
            return cb->state;
        }
    }
    return -1;  /* Not found */
}

int get_clients_with_callback(callback_manager_t *mgr, uint32_t inode_num,
                               char client_ids[][MAX_CLIENT_ID]) {
    int count = 0;

    for (int i = 0; i < MAX_CALLBACKS; i++) {
        callback_t *cb = &mgr->callbacks[i];
        if (cb->in_use && cb->inode_num == inode_num && cb->state == CB_STATE_VALID) {
            strncpy(client_ids[count], cb->client_id, MAX_CLIENT_ID);
            count++;
        }
    }

    return count;
}

int remove_client_callbacks(callback_manager_t *mgr, const char *client_id) {
    int removed = 0;

    for (int i = 0; i < MAX_CALLBACKS; i++) {
        callback_t *cb = &mgr->callbacks[i];
        if (cb->in_use && strcmp(cb->client_id, client_id) == 0) {
            cb->in_use = false;
            mgr->callback_count--;
            removed++;
        }
    }

    return removed;
}
'''

def get_reference_answer():
    return REFERENCE_CODE


def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=REFERENCE_CODE)

if __name__ == "__main__":
    print(get_reference_answer())
