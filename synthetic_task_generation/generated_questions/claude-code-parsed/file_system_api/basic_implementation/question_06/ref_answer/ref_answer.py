#!/usr/bin/env python3
"""
Reference answer for: Basic Implementation Question 6: File Permission Checking

This file contains the reference implementation that passes all tests.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure


def get_reference_answer() -> str:
    """Return the reference answer as C code."""
    return """
/* Extract owner permissions from mode */
int get_owner_perms(uint32_t mode) {
    return (mode >> 6) & 0x7;
}

/* Extract group permissions from mode */
int get_group_perms(uint32_t mode) {
    return (mode >> 3) & 0x7;
}

/* Extract other permissions from mode */
int get_other_perms(uint32_t mode) {
    return mode & 0x7;
}

/* Check if user is owner of file */
bool is_owner(const file_perms_t *file, const user_creds_t *user) {
    return file->uid == user->uid;
}

/* Check if user is in file's group */
bool is_in_group(const file_perms_t *file, const user_creds_t *user) {
    /* Check primary group */
    if (file->gid == user->gid) {
        return true;
    }
    /* Check supplementary groups */
    for (int i = 0; i < user->ngroups; i++) {
        if (file->gid == user->groups[i]) {
            return true;
        }
    }
    return false;
}

/* Check if user has requested access to file.
 * Returns 0 if access granted, -1 if denied.
 */
int check_access(const file_perms_t *file, const user_creds_t *user, int access_mode) {
    int perms;

    /* Determine which permission set to use */
    if (is_owner(file, user)) {
        perms = get_owner_perms(file->mode);
    } else if (is_in_group(file, user)) {
        perms = get_group_perms(file->mode);
    } else {
        perms = get_other_perms(file->mode);
    }

    /* Check if all requested permissions are granted */
    if ((access_mode & R_OK) && !(perms & PERM_READ)) {
        return -1;
    }
    if ((access_mode & W_OK) && !(perms & PERM_WRITE)) {
        return -1;
    }
    if ((access_mode & X_OK) && !(perms & PERM_EXEC)) {
        return -1;
    }

    return 0;
}
"""


def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=get_reference_answer())

if __name__ == "__main__":
    print(get_reference_answer())
