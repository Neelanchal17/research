#!/usr/bin/env python3
"""Reference answer for Quota Management Per-Client Implementation"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_CODE = '''
/* Helper function to find or create a quota entry for a client */
static int find_quota_entry(quota_manager_t *mgr, const char *client_id) {
    for (int i = 0; i < MAX_CLIENTS; i++) {
        if (mgr->quotas[i].in_use && strcmp(mgr->quotas[i].client_id, client_id) == 0) {
            return i;
        }
    }
    return -1;
}

/* Helper function to find or create a usage entry for a client */
static int find_usage_entry(quota_manager_t *mgr, const char *client_id) {
    for (int i = 0; i < MAX_CLIENTS; i++) {
        if (mgr->usage[i].in_use && strcmp(mgr->usage[i].client_id, client_id) == 0) {
            return i;
        }
    }
    return -1;
}

/* Helper function to find an empty quota slot */
static int find_empty_quota_slot(quota_manager_t *mgr) {
    for (int i = 0; i < MAX_CLIENTS; i++) {
        if (!mgr->quotas[i].in_use) {
            return i;
        }
    }
    return -1;
}

/* Helper function to find an empty usage slot */
static int find_empty_usage_slot(quota_manager_t *mgr) {
    for (int i = 0; i < MAX_CLIENTS; i++) {
        if (!mgr->usage[i].in_use) {
            return i;
        }
    }
    return -1;
}

void quota_manager_init(quota_manager_t *mgr) {
    mgr->client_count = 0;
    for (int i = 0; i < MAX_CLIENTS; i++) {
        mgr->quotas[i].in_use = false;
        mgr->quotas[i].space_quota.is_set = false;
        mgr->quotas[i].inode_quota.is_set = false;
        mgr->usage[i].in_use = false;
        mgr->usage[i].space_used = 0;
        mgr->usage[i].inodes_used = 0;
        mgr->usage[i].soft_limit_exceeded_at = 0.0;
    }
}

int set_quota(quota_manager_t *mgr, const char *client_id, quota_type_t quota_type,
              int64_t soft_limit, int64_t hard_limit, double grace_period) {
    int idx = find_quota_entry(mgr, client_id);

    if (idx < 0) {
        idx = find_empty_quota_slot(mgr);
        if (idx < 0) {
            return -1;  /* No space available */
        }
        strncpy(mgr->quotas[idx].client_id, client_id, MAX_CLIENT_ID - 1);
        mgr->quotas[idx].client_id[MAX_CLIENT_ID - 1] = '\\0';
        mgr->quotas[idx].in_use = true;
        mgr->client_count++;
    }

    quota_limit_t *limit;
    if (quota_type == QUOTA_TYPE_SPACE) {
        limit = &mgr->quotas[idx].space_quota;
    } else {
        limit = &mgr->quotas[idx].inode_quota;
    }

    limit->soft_limit = soft_limit;
    limit->hard_limit = hard_limit;
    limit->grace_period = grace_period;
    limit->is_set = true;

    /* Initialize usage entry if it doesn't exist */
    int usage_idx = find_usage_entry(mgr, client_id);
    if (usage_idx < 0) {
        usage_idx = find_empty_usage_slot(mgr);
        if (usage_idx >= 0) {
            strncpy(mgr->usage[usage_idx].client_id, client_id, MAX_CLIENT_ID - 1);
            mgr->usage[usage_idx].client_id[MAX_CLIENT_ID - 1] = '\\0';
            mgr->usage[usage_idx].space_used = 0;
            mgr->usage[usage_idx].inodes_used = 0;
            mgr->usage[usage_idx].soft_limit_exceeded_at = 0.0;
            mgr->usage[usage_idx].in_use = true;
        }
    }

    return 0;
}

int get_quota(quota_manager_t *mgr, const char *client_id, quota_type_t quota_type,
              quota_limit_t *limit_out) {
    int idx = find_quota_entry(mgr, client_id);
    if (idx < 0) {
        return -1;
    }

    quota_limit_t *limit;
    if (quota_type == QUOTA_TYPE_SPACE) {
        limit = &mgr->quotas[idx].space_quota;
    } else {
        limit = &mgr->quotas[idx].inode_quota;
    }

    if (!limit->is_set) {
        return -1;
    }

    if (limit_out) {
        *limit_out = *limit;
    }

    return 0;
}

int get_usage(quota_manager_t *mgr, const char *client_id, quota_usage_t *usage_out) {
    int idx = find_usage_entry(mgr, client_id);
    if (idx < 0) {
        return -1;
    }

    if (usage_out) {
        *usage_out = mgr->usage[idx];
    }

    return 0;
}

int check_quota(quota_manager_t *mgr, const char *client_id,
                int64_t space_delta, int inodes_delta, char *message) {
    int usage_idx = find_usage_entry(mgr, client_id);
    if (usage_idx < 0) {
        strcpy(message, "No usage tracking");
        return 1;  /* Allowed */
    }

    quota_usage_t *usage = &mgr->usage[usage_idx];
    int64_t new_space = usage->space_used + space_delta;
    int new_inodes = usage->inodes_used + inodes_delta;

    int quota_idx = find_quota_entry(mgr, client_id);
    int soft_exceeded = 0;

    if (quota_idx >= 0) {
        quota_limit_t *space_quota = &mgr->quotas[quota_idx].space_quota;
        if (space_quota->is_set) {
            if (new_space > space_quota->hard_limit) {
                strcpy(message, "Space hard limit exceeded");
                return 0;  /* Denied */
            }
            if (new_space > space_quota->soft_limit) {
                soft_exceeded = 1;
            }
        }

        quota_limit_t *inode_quota = &mgr->quotas[quota_idx].inode_quota;
        if (inode_quota->is_set) {
            if (new_inodes > inode_quota->hard_limit) {
                strcpy(message, "Inode hard limit exceeded");
                return 0;  /* Denied */
            }
            if (new_inodes > inode_quota->soft_limit) {
                soft_exceeded = 1;
            }
        }
    }

    if (soft_exceeded) {
        strcpy(message, "soft limit exceeded");
    } else {
        strcpy(message, "OK");
    }

    return 1;  /* Allowed */
}

int allocate(quota_manager_t *mgr, const char *client_id, int64_t space, int inodes) {
    char message[MAX_MESSAGE];
    if (check_quota(mgr, client_id, space, inodes, message) == 0) {
        return -1;  /* Denied */
    }

    int usage_idx = find_usage_entry(mgr, client_id);
    if (usage_idx < 0) {
        usage_idx = find_empty_usage_slot(mgr);
        if (usage_idx < 0) {
            return -1;
        }
        strncpy(mgr->usage[usage_idx].client_id, client_id, MAX_CLIENT_ID - 1);
        mgr->usage[usage_idx].client_id[MAX_CLIENT_ID - 1] = '\\0';
        mgr->usage[usage_idx].space_used = 0;
        mgr->usage[usage_idx].inodes_used = 0;
        mgr->usage[usage_idx].soft_limit_exceeded_at = 0.0;
        mgr->usage[usage_idx].in_use = true;
    }

    quota_usage_t *usage = &mgr->usage[usage_idx];
    usage->space_used += space;
    usage->inodes_used += inodes;

    /* Check if we just exceeded soft limit */
    int quota_idx = find_quota_entry(mgr, client_id);
    int over_soft = 0;

    if (quota_idx >= 0) {
        quota_limit_t *space_quota = &mgr->quotas[quota_idx].space_quota;
        if (space_quota->is_set && usage->space_used > space_quota->soft_limit) {
            over_soft = 1;
        }

        quota_limit_t *inode_quota = &mgr->quotas[quota_idx].inode_quota;
        if (inode_quota->is_set && usage->inodes_used > inode_quota->soft_limit) {
            over_soft = 1;
        }
    }

    if (over_soft && usage->soft_limit_exceeded_at == 0.0) {
        usage->soft_limit_exceeded_at = get_current_time();
    }

    return 0;
}

int release(quota_manager_t *mgr, const char *client_id, int64_t space, int inodes) {
    int usage_idx = find_usage_entry(mgr, client_id);
    if (usage_idx < 0) {
        return -1;
    }

    quota_usage_t *usage = &mgr->usage[usage_idx];
    usage->space_used -= space;
    if (usage->space_used < 0) usage->space_used = 0;
    usage->inodes_used -= inodes;
    if (usage->inodes_used < 0) usage->inodes_used = 0;

    /* Check if we're back under soft limits */
    int over_soft = 0;
    int quota_idx = find_quota_entry(mgr, client_id);

    if (quota_idx >= 0) {
        quota_limit_t *space_quota = &mgr->quotas[quota_idx].space_quota;
        if (space_quota->is_set && usage->space_used > space_quota->soft_limit) {
            over_soft = 1;
        }

        quota_limit_t *inode_quota = &mgr->quotas[quota_idx].inode_quota;
        if (inode_quota->is_set && usage->inodes_used > inode_quota->soft_limit) {
            over_soft = 1;
        }
    }

    if (!over_soft) {
        usage->soft_limit_exceeded_at = 0.0;
    }

    return 0;
}

void is_over_quota(quota_manager_t *mgr, const char *client_id,
                   int *over_space, int *over_inodes) {
    *over_space = 0;
    *over_inodes = 0;

    int usage_idx = find_usage_entry(mgr, client_id);
    if (usage_idx < 0) {
        return;
    }

    quota_usage_t *usage = &mgr->usage[usage_idx];
    int quota_idx = find_quota_entry(mgr, client_id);

    if (quota_idx >= 0) {
        quota_limit_t *space_quota = &mgr->quotas[quota_idx].space_quota;
        if (space_quota->is_set && usage->space_used > space_quota->soft_limit) {
            *over_space = 1;
        }

        quota_limit_t *inode_quota = &mgr->quotas[quota_idx].inode_quota;
        if (inode_quota->is_set && usage->inodes_used > inode_quota->soft_limit) {
            *over_inodes = 1;
        }
    }
}

void get_remaining_quota(quota_manager_t *mgr, const char *client_id,
                         int64_t *space_remaining, int64_t *inodes_remaining) {
    *space_remaining = 0;
    *inodes_remaining = 0;

    int usage_idx = find_usage_entry(mgr, client_id);
    if (usage_idx < 0) {
        return;
    }

    quota_usage_t *usage = &mgr->usage[usage_idx];
    int quota_idx = find_quota_entry(mgr, client_id);

    if (quota_idx >= 0) {
        quota_limit_t *space_quota = &mgr->quotas[quota_idx].space_quota;
        if (space_quota->is_set) {
            *space_remaining = space_quota->hard_limit - usage->space_used;
        }

        quota_limit_t *inode_quota = &mgr->quotas[quota_idx].inode_quota;
        if (inode_quota->is_set) {
            *inodes_remaining = inode_quota->hard_limit - usage->inodes_used;
        }
    }
}

int is_grace_period_expired(quota_manager_t *mgr, const char *client_id) {
    int usage_idx = find_usage_entry(mgr, client_id);
    if (usage_idx < 0) {
        return 0;
    }

    quota_usage_t *usage = &mgr->usage[usage_idx];
    if (usage->soft_limit_exceeded_at == 0.0) {
        return 0;
    }

    double grace_period = DEFAULT_GRACE_PERIOD;
    int quota_idx = find_quota_entry(mgr, client_id);

    if (quota_idx >= 0) {
        quota_limit_t *space_quota = &mgr->quotas[quota_idx].space_quota;
        if (space_quota->is_set) {
            grace_period = space_quota->grace_period;
        }
    }

    return get_current_time() > usage->soft_limit_exceeded_at + grace_period ? 1 : 0;
}

int get_all_clients_over_quota(quota_manager_t *mgr, char client_ids[][MAX_CLIENT_ID]) {
    int count = 0;

    for (int i = 0; i < MAX_CLIENTS; i++) {
        if (mgr->usage[i].in_use) {
            int over_space, over_inodes;
            is_over_quota(mgr, mgr->usage[i].client_id, &over_space, &over_inodes);
            if (over_space || over_inodes) {
                strncpy(client_ids[count], mgr->usage[i].client_id, MAX_CLIENT_ID);
                count++;
            }
        }
    }

    return count;
}
'''

def get_reference_answer():
    return REFERENCE_CODE


def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=REFERENCE_CODE)

if __name__ == "__main__":
    print(get_reference_answer())
