#!/usr/bin/env python3
"""
Reference answer for: New Feature Development Question 6: Disk Quota Management

This file contains the reference implementation that passes all tests.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

def get_reference_answer() -> str:
    """Return the reference answer as C code."""
    return """
/* Find quota entry by type and id */
static quota_entry_t* quota_find(quota_system_t *qs, int type, int id) {
    for (int i = 0; i < qs->count; i++) {
        if (qs->quotas[i].in_use && qs->quotas[i].type == type && qs->quotas[i].id == id) {
            return &qs->quotas[i];
        }
    }
    return NULL;
}

/* Initialize quota system */
void quota_init(quota_system_t *qs, time_t grace_period) {
    memset(qs, 0, sizeof(quota_system_t));
    qs->grace_period = grace_period;
    qs->count = 0;
}

/* Set quota limits. Returns 0 on success. */
int quota_set_limits(quota_system_t *qs, int type, int id,
                     uint64_t block_soft, uint64_t block_hard,
                     uint64_t inode_soft, uint64_t inode_hard) {
    quota_entry_t *entry = quota_find(qs, type, id);

    if (!entry) {
        if (qs->count >= MAX_QUOTAS) {
            return -1;
        }
        entry = &qs->quotas[qs->count++];
        entry->type = type;
        entry->id = id;
        entry->blocks_used = 0;
        entry->inodes_used = 0;
        entry->block_grace = 0;
        entry->inode_grace = 0;
        entry->in_use = true;
    }

    entry->block_soft = block_soft;
    entry->block_hard = block_hard;
    entry->inode_soft = inode_soft;
    entry->inode_hard = inode_hard;

    return 0;
}

/* Check if allocation allowed */
int quota_check_alloc(quota_system_t *qs, int uid, int gid,
                      uint64_t blocks, uint64_t inodes) {
    /* Check user quota */
    quota_entry_t *user_quota = quota_find(qs, QUOTA_USER, uid);
    if (user_quota) {
        if (user_quota->blocks_used + blocks > user_quota->block_hard) {
            return -1;
        }
        if (user_quota->inodes_used + inodes > user_quota->inode_hard) {
            return -1;
        }
    }

    /* Check group quota */
    quota_entry_t *group_quota = quota_find(qs, QUOTA_GROUP, gid);
    if (group_quota) {
        if (group_quota->blocks_used + blocks > group_quota->block_hard) {
            return -1;
        }
        if (group_quota->inodes_used + inodes > group_quota->inode_hard) {
            return -1;
        }
    }

    return 0;
}

/* Record allocation (after successful write) */
void quota_record_alloc(quota_system_t *qs, int uid, int gid,
                        uint64_t blocks, uint64_t inodes) {
    quota_entry_t *user_quota = quota_find(qs, QUOTA_USER, uid);
    if (user_quota) {
        user_quota->blocks_used += blocks;
        user_quota->inodes_used += inodes;

        /* Set grace period if crossing soft limit */
        if (user_quota->blocks_used > user_quota->block_soft && user_quota->block_grace == 0) {
            user_quota->block_grace = time(NULL) + qs->grace_period;
        }
        if (user_quota->inodes_used > user_quota->inode_soft && user_quota->inode_grace == 0) {
            user_quota->inode_grace = time(NULL) + qs->grace_period;
        }
    }

    quota_entry_t *group_quota = quota_find(qs, QUOTA_GROUP, gid);
    if (group_quota) {
        group_quota->blocks_used += blocks;
        group_quota->inodes_used += inodes;

        if (group_quota->blocks_used > group_quota->block_soft && group_quota->block_grace == 0) {
            group_quota->block_grace = time(NULL) + qs->grace_period;
        }
        if (group_quota->inodes_used > group_quota->inode_soft && group_quota->inode_grace == 0) {
            group_quota->inode_grace = time(NULL) + qs->grace_period;
        }
    }
}

/* Record deallocation (after delete) */
void quota_record_free(quota_system_t *qs, int uid, int gid,
                       uint64_t blocks, uint64_t inodes) {
    quota_entry_t *user_quota = quota_find(qs, QUOTA_USER, uid);
    if (user_quota) {
        if (user_quota->blocks_used >= blocks) {
            user_quota->blocks_used -= blocks;
        } else {
            user_quota->blocks_used = 0;
        }
        if (user_quota->inodes_used >= inodes) {
            user_quota->inodes_used -= inodes;
        } else {
            user_quota->inodes_used = 0;
        }

        /* Clear grace period if back below soft limit */
        if (user_quota->blocks_used <= user_quota->block_soft) {
            user_quota->block_grace = 0;
        }
        if (user_quota->inodes_used <= user_quota->inode_soft) {
            user_quota->inode_grace = 0;
        }
    }

    quota_entry_t *group_quota = quota_find(qs, QUOTA_GROUP, gid);
    if (group_quota) {
        if (group_quota->blocks_used >= blocks) {
            group_quota->blocks_used -= blocks;
        } else {
            group_quota->blocks_used = 0;
        }
        if (group_quota->inodes_used >= inodes) {
            group_quota->inodes_used -= inodes;
        } else {
            group_quota->inodes_used = 0;
        }

        if (group_quota->blocks_used <= group_quota->block_soft) {
            group_quota->block_grace = 0;
        }
        if (group_quota->inodes_used <= group_quota->inode_soft) {
            group_quota->inode_grace = 0;
        }
    }
}

/* Check if over soft limit */
bool quota_over_soft(quota_system_t *qs, int type, int id) {
    quota_entry_t *entry = quota_find(qs, type, id);
    if (!entry) {
        return false;
    }

    return (entry->blocks_used > entry->block_soft) ||
           (entry->inodes_used > entry->inode_soft);
}

/* Get current usage */
void quota_get_usage(quota_system_t *qs, int type, int id,
                     uint64_t *blocks, uint64_t *inodes) {
    quota_entry_t *entry = quota_find(qs, type, id);
    if (entry) {
        *blocks = entry->blocks_used;
        *inodes = entry->inodes_used;
    } else {
        *blocks = 0;
        *inodes = 0;
    }
}
"""



def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=get_reference_answer())

if __name__ == "__main__":
    print(get_reference_answer())
