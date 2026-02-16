#!/usr/bin/env python3
"""
Reference answer for: New Feature Development Question 4: File Lease Support

This file contains the reference implementation that passes all tests.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

def get_reference_answer() -> str:
    """Return the reference answer as C code."""
    return """
```c
#include <string.h>

/* Initialize lease system */
void lease_init(lease_system_t *ls) {
    memset(ls, 0, sizeof(lease_system_t));
}

static lease_entry_t* find_lease(lease_system_t *ls, int inode, int pid) {
    for (int i = 0; i < ls->count; i++) {
        if (ls->leases[i].inode == inode && ls->leases[i].holder_pid == pid) {
            return &ls->leases[i];
        }
    }
    return NULL;
}

static lease_entry_t* find_any_lease(lease_system_t *ls, int inode) {
    for (int i = 0; i < ls->count; i++) {
        if (ls->leases[i].inode == inode) {
            return &ls->leases[i];
        }
    }
    return NULL;
}

/* Request lease on file */
int lease_request(lease_system_t *ls, int inode, int pid, int lease_type) {
    /* Check for conflicts */
    for (int i = 0; i < ls->count; i++) {
        if (ls->leases[i].inode == inode && ls->leases[i].holder_pid != pid) {
            /* Conflict check */
            if (lease_type == LEASE_WRITE) {
                return -1;  /* Write conflicts with any existing */
            }
            if (ls->leases[i].lease_type == LEASE_WRITE) {
                return -1;  /* Read conflicts with existing write */
            }
        }
    }

    /* Check if already have lease on this inode */
    lease_entry_t *existing = find_lease(ls, inode, pid);
    if (existing) {
        existing->lease_type = lease_type;
        return 0;
    }

    /* Add new lease */
    if (ls->count >= MAX_LEASES) return -1;
    ls->leases[ls->count].inode = inode;
    ls->leases[ls->count].holder_pid = pid;
    ls->leases[ls->count].lease_type = lease_type;
    ls->leases[ls->count].breaking = false;
    ls->leases[ls->count].break_to = LEASE_NONE;
    ls->count++;
    return 0;
}

/* Release lease on file */
int lease_release(lease_system_t *ls, int inode, int pid) {
    for (int i = 0; i < ls->count; i++) {
        if (ls->leases[i].inode == inode && ls->leases[i].holder_pid == pid) {
            /* Remove by swapping with last */
            ls->leases[i] = ls->leases[ls->count - 1];
            ls->count--;
            return 0;
        }
    }
    return -1;
}

/* Check if access would conflict with existing lease */
int lease_check_conflict(lease_system_t *ls, int inode, int access_type) {
    for (int i = 0; i < ls->count; i++) {
        if (ls->leases[i].inode == inode) {
            if (access_type == LEASE_WRITE) {
                return ls->leases[i].holder_pid;
            }
            if (ls->leases[i].lease_type == LEASE_WRITE) {
                return ls->leases[i].holder_pid;
            }
        }
    }
    return 0;
}

/* Initiate lease break for conflicting access */
int lease_break(lease_system_t *ls, int inode, int break_to) {
    lease_entry_t *lease = find_any_lease(ls, inode);
    if (!lease) return -1;

    lease->breaking = true;
    lease->break_to = break_to;
    return 0;
}

/* Complete lease break */
int lease_break_complete(lease_system_t *ls, int inode, int pid) {
    lease_entry_t *lease = find_lease(ls, inode, pid);
    if (!lease || !lease->breaking) return -1;

    if (lease->break_to == LEASE_NONE) {
        return lease_release(ls, inode, pid);
    } else {
        lease->lease_type = lease->break_to;
        lease->breaking = false;
        return 0;
    }
}

/* Get current lease type on file */
int lease_get_type(lease_system_t *ls, int inode, int pid) {
    lease_entry_t *lease = find_lease(ls, inode, pid);
    return lease ? lease->lease_type : LEASE_NONE;
}
```
"""



def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=get_reference_answer())

if __name__ == "__main__":
    print(get_reference_answer())
