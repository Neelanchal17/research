#!/usr/bin/env python3
"""
Reference answer for: New Feature Development Question 5: Access Control Lists

This file contains the reference implementation that passes all tests.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

def get_reference_answer() -> str:
    """Return the reference answer as C code."""
    return """
/* Find ACL entry by tag and qualifier */
static acl_entry_t* acl_find_entry(acl_t *acl, int tag, int qualifier) {
    for (int i = 0; i < acl->count; i++) {
        if (acl->entries[i].tag == tag && acl->entries[i].qualifier == qualifier) {
            return &acl->entries[i];
        }
    }
    return NULL;
}

/* Initialize ACL from base mode (owner/group/other) */
void acl_init_from_mode(acl_t *acl, int mode, int owner_uid, int owner_gid) {
    acl->count = 0;

    /* Owner permissions (bits 8-6) */
    acl->entries[acl->count].tag = ACL_USER_OBJ;
    acl->entries[acl->count].qualifier = owner_uid;
    acl->entries[acl->count].permissions = (mode >> 6) & 7;
    acl->count++;

    /* Group permissions (bits 5-3) */
    acl->entries[acl->count].tag = ACL_GROUP_OBJ;
    acl->entries[acl->count].qualifier = owner_gid;
    acl->entries[acl->count].permissions = (mode >> 3) & 7;
    acl->count++;

    /* Other permissions (bits 2-0) */
    acl->entries[acl->count].tag = ACL_OTHER;
    acl->entries[acl->count].qualifier = 0;
    acl->entries[acl->count].permissions = mode & 7;
    acl->count++;

    /* Mask defaults to full permissions (rwx) */
    acl->entries[acl->count].tag = ACL_MASK;
    acl->entries[acl->count].qualifier = 0;
    acl->entries[acl->count].permissions = ACL_READ | ACL_WRITE | ACL_EXEC;
    acl->count++;
}

/* Add or update ACL entry */
int acl_set_entry(acl_t *acl, int tag, int qualifier, int permissions) {
    acl_entry_t *entry = acl_find_entry(acl, tag, qualifier);
    if (entry) {
        entry->permissions = permissions;
        return 0;
    }

    if (acl->count >= MAX_ACL_ENTRIES) {
        return -1;
    }

    acl->entries[acl->count].tag = tag;
    acl->entries[acl->count].qualifier = qualifier;
    acl->entries[acl->count].permissions = permissions;
    acl->count++;
    return 0;
}

/* Remove ACL entry */
int acl_remove_entry(acl_t *acl, int tag, int qualifier) {
    for (int i = 0; i < acl->count; i++) {
        if (acl->entries[i].tag == tag && acl->entries[i].qualifier == qualifier) {
            /* Shift remaining entries */
            for (int j = i; j < acl->count - 1; j++) {
                acl->entries[j] = acl->entries[j + 1];
            }
            acl->count--;
            return 0;
        }
    }
    return -1;
}

/* Calculate effective permissions after applying mask */
int acl_get_effective(acl_t *acl, int tag, int qualifier) {
    acl_entry_t *entry = acl_find_entry(acl, tag, qualifier);
    if (!entry) {
        return 0;
    }

    /* Owner and Other are not affected by mask */
    if (tag == ACL_USER_OBJ || tag == ACL_OTHER) {
        return entry->permissions;
    }

    /* Apply mask for named users, named groups, and group obj */
    acl_entry_t *mask = acl_find_entry(acl, ACL_MASK, 0);
    if (mask) {
        return entry->permissions & mask->permissions;
    }
    return entry->permissions;
}

/* Check if user has requested access */
int acl_check_access(acl_t *acl, int owner_uid, int owner_gid,
                     int user_uid, int user_gid,
                     int *groups, int ngroups,
                     int access_mode) {
    int effective_perms;

    /* Check if user is owner */
    if (user_uid == owner_uid) {
        effective_perms = acl_get_effective(acl, ACL_USER_OBJ, owner_uid);
        if ((effective_perms & access_mode) == access_mode) {
            return 0;
        }
        return -1;
    }

    /* Check for named user entry */
    acl_entry_t *named_user = acl_find_entry(acl, ACL_USER, user_uid);
    if (named_user) {
        effective_perms = acl_get_effective(acl, ACL_USER, user_uid);
        if ((effective_perms & access_mode) == access_mode) {
            return 0;
        }
        return -1;
    }

    /* Check named groups and owning group */
    int group_match = 0;
    int max_perms = 0;

    /* Check owning group */
    if (user_gid == owner_gid) {
        group_match = 1;
        int perms = acl_get_effective(acl, ACL_GROUP_OBJ, owner_gid);
        if (perms > max_perms) max_perms = perms;
    }

    /* Check supplementary groups for owning group */
    for (int i = 0; i < ngroups; i++) {
        if (groups[i] == owner_gid) {
            group_match = 1;
            int perms = acl_get_effective(acl, ACL_GROUP_OBJ, owner_gid);
            if (perms > max_perms) max_perms = perms;
        }
    }

    /* Check named groups */
    for (int i = 0; i < acl->count; i++) {
        if (acl->entries[i].tag == ACL_GROUP) {
            int gid = acl->entries[i].qualifier;
            /* Check primary gid */
            if (user_gid == gid) {
                group_match = 1;
                int perms = acl_get_effective(acl, ACL_GROUP, gid);
                if (perms > max_perms) max_perms = perms;
            }
            /* Check supplementary groups */
            for (int j = 0; j < ngroups; j++) {
                if (groups[j] == gid) {
                    group_match = 1;
                    int perms = acl_get_effective(acl, ACL_GROUP, gid);
                    if (perms > max_perms) max_perms = perms;
                }
            }
        }
    }

    if (group_match) {
        if ((max_perms & access_mode) == access_mode) {
            return 0;
        }
        return -1;
    }

    /* Fall through to other */
    effective_perms = acl_get_effective(acl, ACL_OTHER, 0);
    if ((effective_perms & access_mode) == access_mode) {
        return 0;
    }
    return -1;
}

/* Convert ACL to mode bits (for compatibility) */
int acl_to_mode(acl_t *acl) {
    int mode = 0;

    for (int i = 0; i < acl->count; i++) {
        switch (acl->entries[i].tag) {
            case ACL_USER_OBJ:
                mode |= (acl->entries[i].permissions & 7) << 6;
                break;
            case ACL_GROUP_OBJ:
                mode |= (acl->entries[i].permissions & 7) << 3;
                break;
            case ACL_OTHER:
                mode |= acl->entries[i].permissions & 7;
                break;
        }
    }

    return mode;
}
"""



def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=get_reference_answer())

if __name__ == "__main__":
    print(get_reference_answer())
