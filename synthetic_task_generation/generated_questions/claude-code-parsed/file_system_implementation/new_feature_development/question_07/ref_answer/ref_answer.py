#!/usr/bin/env python3
"""
Reference answer for: New Feature Development Question 7: Access Control Lists (ACL)

This file contains the reference implementation that passes all tests.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure


def get_reference_answer() -> str:
    """Return the reference answer as C code."""
    return """
void acl_init(struct file_acl *acl) {
    acl->count = 0;
    acl->default_perms = 0;
    for (int i = 0; i < MAX_ACL_ENTRIES; i++) {
        acl->entries[i].valid = false;
    }
}

int acl_add(struct file_acl *acl, ACLType type, uint32_t id, uint8_t perms) {
    /* Check if entry exists, update */
    for (int i = 0; i < MAX_ACL_ENTRIES; i++) {
        if (acl->entries[i].valid &&
            acl->entries[i].type == type &&
            acl->entries[i].id == id) {
            acl->entries[i].perms = perms;
            return 0;
        }
    }
    /* Find empty slot */
    for (int i = 0; i < MAX_ACL_ENTRIES; i++) {
        if (!acl->entries[i].valid) {
            acl->entries[i].type = type;
            acl->entries[i].id = id;
            acl->entries[i].perms = perms;
            acl->entries[i].valid = true;
            acl->count++;
            return 0;
        }
    }
    return -1;
}

int acl_remove(struct file_acl *acl, ACLType type, uint32_t id) {
    for (int i = 0; i < MAX_ACL_ENTRIES; i++) {
        if (acl->entries[i].valid &&
            acl->entries[i].type == type &&
            acl->entries[i].id == id) {
            acl->entries[i].valid = false;
            acl->count--;
            return 0;
        }
    }
    return -1;
}

bool acl_check(struct file_acl *acl, uint32_t uid, uint32_t gid, uint8_t requested) {
    /* Check user-specific ACL first */
    for (int i = 0; i < MAX_ACL_ENTRIES; i++) {
        if (acl->entries[i].valid &&
            acl->entries[i].type == ACL_USER &&
            acl->entries[i].id == uid) {
            return (acl->entries[i].perms & requested) == requested;
        }
    }
    /* Check group ACL */
    for (int i = 0; i < MAX_ACL_ENTRIES; i++) {
        if (acl->entries[i].valid &&
            acl->entries[i].type == ACL_GROUP &&
            acl->entries[i].id == gid) {
            return (acl->entries[i].perms & requested) == requested;
        }
    }
    /* Fall back to default */
    return (acl->default_perms & requested) == requested;
}

int acl_get_perms(struct file_acl *acl, ACLType type, uint32_t id) {
    for (int i = 0; i < MAX_ACL_ENTRIES; i++) {
        if (acl->entries[i].valid &&
            acl->entries[i].type == type &&
            acl->entries[i].id == id) {
            return acl->entries[i].perms;
        }
    }
    return -1;
}
"""


def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=get_reference_answer())

if __name__ == "__main__":
    print(get_reference_answer())
