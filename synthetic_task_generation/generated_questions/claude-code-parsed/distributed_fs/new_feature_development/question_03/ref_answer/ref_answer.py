#!/usr/bin/env python3
"""Reference answer for Lease-Based Locking Implementation"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_CODE = '''
/* Helper function to check if a lock can be acquired */
static int can_acquire(lease_manager_t *mgr, uint32_t inode_num, int mode) {
    for (int i = 0; i < MAX_LEASES; i++) {
        lease_t *lease = &mgr->leases[i];
        if (lease->in_use && lease->inode_num == inode_num &&
            lease->state == LEASE_STATE_ACTIVE) {
            if (mode == LOCK_MODE_EXCLUSIVE) {
                return 0;  /* Exclusive needs no other locks */
            }
            if (lease->mode == LOCK_MODE_EXCLUSIVE) {
                return 0;  /* Cannot share with exclusive */
            }
        }
    }
    return 1;
}

/* Helper function to find or create a queue for a file */
static file_queue_t* get_or_create_queue(lease_manager_t *mgr, uint32_t inode_num) {
    /* First try to find existing queue */
    for (int i = 0; i < MAX_LEASES; i++) {
        if (mgr->queues[i].in_use && mgr->queues[i].inode_num == inode_num) {
            return &mgr->queues[i];
        }
    }
    /* Create new queue */
    for (int i = 0; i < MAX_LEASES; i++) {
        if (!mgr->queues[i].in_use) {
            mgr->queues[i].in_use = true;
            mgr->queues[i].inode_num = inode_num;
            mgr->queues[i].request_count = 0;
            for (int j = 0; j < MAX_QUEUED; j++) {
                mgr->queues[i].requests[j].in_use = false;
            }
            return &mgr->queues[i];
        }
    }
    return NULL;
}

/* Helper function to process queued requests for a file */
static void process_queued(lease_manager_t *mgr, uint32_t inode_num);

/* Helper function to remove a lease */
static void remove_lease(lease_manager_t *mgr, int slot) {
    if (slot < 0 || slot >= MAX_LEASES || !mgr->leases[slot].in_use) {
        return;
    }
    mgr->leases[slot].in_use = false;
    mgr->lease_count--;
}

void lease_manager_init(lease_manager_t *mgr, double default_ttl, double grace_period) {
    mgr->default_ttl = default_ttl;
    mgr->grace_period = grace_period;
    mgr->lease_count = 0;
    mgr->next_lease_id = 1;
    for (int i = 0; i < MAX_LEASES; i++) {
        mgr->leases[i].in_use = false;
        mgr->queues[i].in_use = false;
    }
}

int acquire_lease(lease_manager_t *mgr, const char *client_id, uint32_t inode_num,
                  int mode, double ttl, bool wait, lease_t *lease_out) {
    /* Process expirations first */
    char dummy[MAX_LEASES][MAX_LEASE_ID];
    process_expirations(mgr, dummy);

    if (!can_acquire(mgr, inode_num, mode)) {
        if (wait) {
            file_queue_t *queue = get_or_create_queue(mgr, inode_num);
            if (queue && queue->request_count < MAX_QUEUED) {
                for (int i = 0; i < MAX_QUEUED; i++) {
                    if (!queue->requests[i].in_use) {
                        strncpy(queue->requests[i].client_id, client_id, MAX_CLIENT_ID - 1);
                        queue->requests[i].client_id[MAX_CLIENT_ID - 1] = '\\0';
                        queue->requests[i].mode = mode;
                        queue->requests[i].in_use = true;
                        queue->request_count++;
                        break;
                    }
                }
            }
        }
        return -1;
    }

    /* Find an empty slot */
    int slot = -1;
    for (int i = 0; i < MAX_LEASES; i++) {
        if (!mgr->leases[i].in_use) {
            slot = i;
            break;
        }
    }

    if (slot < 0) {
        return -1;  /* No available slot */
    }

    double now = get_current_time();
    double lease_ttl = (ttl < 0) ? mgr->default_ttl : ttl;

    lease_t *lease = &mgr->leases[slot];
    snprintf(lease->lease_id, MAX_LEASE_ID, "lease_%d", mgr->next_lease_id++);
    strncpy(lease->client_id, client_id, MAX_CLIENT_ID - 1);
    lease->client_id[MAX_CLIENT_ID - 1] = '\\0';
    lease->inode_num = inode_num;
    lease->mode = mode;
    lease->acquired_at = now;
    lease->expires_at = now + lease_ttl;
    lease->state = LEASE_STATE_ACTIVE;
    lease->in_use = true;
    mgr->lease_count++;

    if (lease_out) {
        *lease_out = *lease;
    }

    return 0;
}

int renew_lease(lease_manager_t *mgr, const char *lease_id, double ttl) {
    for (int i = 0; i < MAX_LEASES; i++) {
        lease_t *lease = &mgr->leases[i];
        if (lease->in_use && strcmp(lease->lease_id, lease_id) == 0) {
            if (lease->state != LEASE_STATE_ACTIVE &&
                lease->state != LEASE_STATE_GRACE_PERIOD) {
                return -1;
            }
            double now = get_current_time();
            double lease_ttl = (ttl < 0) ? mgr->default_ttl : ttl;
            lease->expires_at = now + lease_ttl;
            lease->state = LEASE_STATE_ACTIVE;
            return 0;
        }
    }
    return -1;  /* Not found */
}

int release_lease(lease_manager_t *mgr, const char *lease_id) {
    for (int i = 0; i < MAX_LEASES; i++) {
        lease_t *lease = &mgr->leases[i];
        if (lease->in_use && strcmp(lease->lease_id, lease_id) == 0) {
            uint32_t inode_num = lease->inode_num;
            lease->state = LEASE_STATE_RELEASED;
            remove_lease(mgr, i);
            process_queued(mgr, inode_num);
            return 0;
        }
    }
    return -1;  /* Not found */
}

int get_lease(lease_manager_t *mgr, const char *lease_id, lease_t *lease_out) {
    for (int i = 0; i < MAX_LEASES; i++) {
        lease_t *lease = &mgr->leases[i];
        if (lease->in_use && strcmp(lease->lease_id, lease_id) == 0) {
            if (lease_out) {
                *lease_out = *lease;
            }
            return 0;
        }
    }
    return -1;  /* Not found */
}

int get_leases_for_file(lease_manager_t *mgr, uint32_t inode_num, lease_t leases[]) {
    int count = 0;
    for (int i = 0; i < MAX_LEASES; i++) {
        lease_t *lease = &mgr->leases[i];
        if (lease->in_use && lease->inode_num == inode_num &&
            lease->state == LEASE_STATE_ACTIVE) {
            leases[count++] = *lease;
        }
    }
    return count;
}

int get_client_leases(lease_manager_t *mgr, const char *client_id, lease_t leases[]) {
    int count = 0;
    for (int i = 0; i < MAX_LEASES; i++) {
        lease_t *lease = &mgr->leases[i];
        if (lease->in_use && strcmp(lease->client_id, client_id) == 0 &&
            lease->state == LEASE_STATE_ACTIVE) {
            leases[count++] = *lease;
        }
    }
    return count;
}

int process_expirations(lease_manager_t *mgr, char expired_ids[][MAX_LEASE_ID]) {
    double now = get_current_time();
    int expired_count = 0;
    uint32_t affected_inodes[MAX_LEASES];
    int affected_count = 0;

    for (int i = 0; i < MAX_LEASES; i++) {
        lease_t *lease = &mgr->leases[i];
        if (!lease->in_use) continue;

        if (lease->state == LEASE_STATE_ACTIVE && now > lease->expires_at) {
            lease->state = LEASE_STATE_GRACE_PERIOD;
        }

        if (lease->state == LEASE_STATE_GRACE_PERIOD) {
            if (now > lease->expires_at + mgr->grace_period) {
                strncpy(expired_ids[expired_count], lease->lease_id, MAX_LEASE_ID);
                expired_count++;
                /* Track affected inode */
                bool found = false;
                for (int j = 0; j < affected_count; j++) {
                    if (affected_inodes[j] == lease->inode_num) {
                        found = true;
                        break;
                    }
                }
                if (!found && affected_count < MAX_LEASES) {
                    affected_inodes[affected_count++] = lease->inode_num;
                }
                remove_lease(mgr, i);
            }
        }
    }

    /* Process queued requests for affected files */
    for (int i = 0; i < affected_count; i++) {
        process_queued(mgr, affected_inodes[i]);
    }

    return expired_count;
}

int get_queued_requests(lease_manager_t *mgr, uint32_t inode_num,
                        char client_ids[][MAX_CLIENT_ID], int modes[]) {
    for (int i = 0; i < MAX_LEASES; i++) {
        if (mgr->queues[i].in_use && mgr->queues[i].inode_num == inode_num) {
            int count = 0;
            for (int j = 0; j < MAX_QUEUED; j++) {
                if (mgr->queues[i].requests[j].in_use) {
                    strncpy(client_ids[count], mgr->queues[i].requests[j].client_id, MAX_CLIENT_ID);
                    modes[count] = mgr->queues[i].requests[j].mode;
                    count++;
                }
            }
            return count;
        }
    }
    return 0;
}

int is_lock_held(lease_manager_t *mgr, uint32_t inode_num, int mode) {
    /* Returns 1 if acquiring this mode would be blocked, 0 otherwise */
    return !can_acquire(mgr, inode_num, mode);
}

/* Process queued requests for a file - implementation */
static void process_queued(lease_manager_t *mgr, uint32_t inode_num) {
    for (int i = 0; i < MAX_LEASES; i++) {
        if (mgr->queues[i].in_use && mgr->queues[i].inode_num == inode_num) {
            file_queue_t *queue = &mgr->queues[i];

            for (int j = 0; j < MAX_QUEUED; j++) {
                if (queue->requests[j].in_use) {
                    if (can_acquire(mgr, inode_num, queue->requests[j].mode)) {
                        /* Acquire the lease for this queued request */
                        acquire_lease(mgr, queue->requests[j].client_id, inode_num,
                                     queue->requests[j].mode, -1, false, NULL);
                        queue->requests[j].in_use = false;
                        queue->request_count--;
                    }
                }
            }

            /* Clean up empty queue */
            if (queue->request_count <= 0) {
                queue->in_use = false;
            }
            return;
        }
    }
}
'''

def get_reference_answer():
    return REFERENCE_CODE


def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=REFERENCE_CODE)

if __name__ == "__main__":
    print(get_reference_answer())
