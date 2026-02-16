#!/usr/bin/env python3
"""
Reference answer for: Basic Implementation Question 10: Symbolic Link Resolution

This file contains the reference implementation that passes all tests.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure


def get_reference_answer() -> str:
    """Return the reference answer as C code."""
    return """
/* Initialize symlink table */
void symlink_init(symlink_table_t *table) {
    for (int i = 0; i < MAX_SYMLINKS; i++) {
        table->links[i].in_use = false;
        table->links[i].link_path[0] = '\\0';
        table->links[i].target_path[0] = '\\0';
    }
    table->count = 0;
}

/* Create symbolic link. Returns 0 on success, -1 if exists or full */
int symlink_create(symlink_table_t *table, const char *link, const char *target) {
    /* Check if already exists */
    for (int i = 0; i < MAX_SYMLINKS; i++) {
        if (table->links[i].in_use && strcmp(table->links[i].link_path, link) == 0) {
            return -1;  /* Already exists */
        }
    }

    /* Find empty slot */
    for (int i = 0; i < MAX_SYMLINKS; i++) {
        if (!table->links[i].in_use) {
            strncpy(table->links[i].link_path, link, MAX_PATH - 1);
            table->links[i].link_path[MAX_PATH - 1] = '\\0';
            strncpy(table->links[i].target_path, target, MAX_PATH - 1);
            table->links[i].target_path[MAX_PATH - 1] = '\\0';
            table->links[i].in_use = true;
            table->count++;
            return 0;
        }
    }
    return -1;  /* Table full */
}

/* Read symlink target. Returns target path or NULL if not a symlink */
const char* symlink_read(symlink_table_t *table, const char *link) {
    for (int i = 0; i < MAX_SYMLINKS; i++) {
        if (table->links[i].in_use && strcmp(table->links[i].link_path, link) == 0) {
            return table->links[i].target_path;
        }
    }
    return NULL;
}

/* Remove symlink. Returns 0 on success, -1 if not found */
int symlink_remove(symlink_table_t *table, const char *link) {
    for (int i = 0; i < MAX_SYMLINKS; i++) {
        if (table->links[i].in_use && strcmp(table->links[i].link_path, link) == 0) {
            table->links[i].in_use = false;
            table->count--;
            return 0;
        }
    }
    return -1;
}

/* Check if path is a symbolic link */
bool is_symlink(symlink_table_t *table, const char *path) {
    for (int i = 0; i < MAX_SYMLINKS; i++) {
        if (table->links[i].in_use && strcmp(table->links[i].link_path, path) == 0) {
            return true;
        }
    }
    return false;
}

/* Resolve path following all symlinks. Returns 0 on success,
 * -1 if loop detected or max depth exceeded.
 * resolved buffer receives final path.
 */
int symlink_resolve(symlink_table_t *table, const char *path,
                    char *resolved, size_t size) {
    char current[MAX_PATH];
    strncpy(current, path, MAX_PATH - 1);
    current[MAX_PATH - 1] = '\\0';

    int depth = 0;
    while (depth < MAX_SYMLINK_DEPTH) {
        const char *target = symlink_read(table, current);
        if (target == NULL) {
            /* Not a symlink, we're done */
            strncpy(resolved, current, size - 1);
            resolved[size - 1] = '\\0';
            return 0;
        }

        /* Follow the symlink */
        strncpy(current, target, MAX_PATH - 1);
        current[MAX_PATH - 1] = '\\0';
        depth++;
    }

    /* Max depth exceeded - likely a loop */
    return -1;
}
"""


def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=get_reference_answer())

if __name__ == "__main__":
    print(get_reference_answer())
