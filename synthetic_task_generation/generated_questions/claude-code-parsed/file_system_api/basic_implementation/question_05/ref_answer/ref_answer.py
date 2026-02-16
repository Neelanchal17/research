#!/usr/bin/env python3
"""
Reference answer for: Basic Implementation Question 5: Path Resolution

This file contains the reference implementation that passes all tests.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure


def get_reference_answer() -> str:
    """Return the reference answer as C code."""
    return """
/* Parse path into components.
 * Handles /foo/bar, foo/bar, ./foo, ../foo
 * Returns 0 on success, -1 on error.
 */
int path_parse(const char *path, parsed_path_t *result) {
    if (!path || !result) return -1;

    result->count = 0;
    result->is_absolute = (path[0] == '/');

    char temp[MAX_PATH];
    strncpy(temp, path, MAX_PATH - 1);
    temp[MAX_PATH - 1] = '\\0';

    char *token = strtok(temp, "/");
    while (token != NULL && result->count < MAX_PATH_COMPONENTS) {
        if (strlen(token) > 0) {
            strncpy(result->components[result->count], token, MAX_NAME_LEN);
            result->components[result->count][MAX_NAME_LEN] = '\\0';
            result->count++;
        }
        token = strtok(NULL, "/");
    }

    return 0;
}

/* Get parent directory path from full path.
 * /foo/bar/baz -> /foo/bar
 * Returns 0 on success, -1 on error.
 */
int path_dirname(const char *path, char *parent, size_t parent_size) {
    if (!path || !parent || parent_size == 0) return -1;

    size_t len = strlen(path);
    if (len == 0) {
        strncpy(parent, ".", parent_size - 1);
        parent[parent_size - 1] = '\\0';
        return 0;
    }

    /* Find last slash */
    const char *last_slash = strrchr(path, '/');
    if (last_slash == NULL) {
        strncpy(parent, ".", parent_size - 1);
        parent[parent_size - 1] = '\\0';
        return 0;
    }

    if (last_slash == path) {
        /* Root directory */
        strncpy(parent, "/", parent_size - 1);
        parent[parent_size - 1] = '\\0';
        return 0;
    }

    size_t dir_len = last_slash - path;
    if (dir_len >= parent_size) dir_len = parent_size - 1;

    strncpy(parent, path, dir_len);
    parent[dir_len] = '\\0';

    return 0;
}

/* Get base name from full path.
 * /foo/bar/baz -> baz
 * Returns 0 on success, -1 on error.
 */
int path_basename(const char *path, char *name, size_t name_size) {
    if (!path || !name || name_size == 0) return -1;

    size_t len = strlen(path);
    if (len == 0) {
        name[0] = '\\0';
        return 0;
    }

    const char *last_slash = strrchr(path, '/');
    const char *base = (last_slash == NULL) ? path : last_slash + 1;

    strncpy(name, base, name_size - 1);
    name[name_size - 1] = '\\0';

    return 0;
}

/* Join two paths.
 * /foo + bar -> /foo/bar
 * /foo/ + bar -> /foo/bar
 * Returns 0 on success, -1 on error.
 */
int path_join(const char *base, const char *name, char *result, size_t result_size) {
    if (!base || !name || !result || result_size == 0) return -1;

    size_t base_len = strlen(base);

    /* Remove trailing slash from base if present */
    while (base_len > 0 && base[base_len - 1] == '/') {
        base_len--;
    }

    if (base_len + 1 + strlen(name) >= result_size) {
        return -1;  /* Not enough space */
    }

    strncpy(result, base, base_len);
    result[base_len] = '/';
    strcpy(result + base_len + 1, name);

    return 0;
}

/* Normalize path (remove . and .., collapse //)
 * /foo/./bar/../baz -> /foo/baz
 * Returns 0 on success, -1 on error.
 */
int path_normalize(const char *path, char *normalized, size_t size) {
    if (!path || !normalized || size == 0) return -1;

    parsed_path_t parsed;
    if (path_parse(path, &parsed) != 0) return -1;

    char *stack[MAX_PATH_COMPONENTS];
    int stack_top = 0;

    for (int i = 0; i < parsed.count; i++) {
        if (strcmp(parsed.components[i], ".") == 0) {
            /* Skip current directory */
            continue;
        } else if (strcmp(parsed.components[i], "..") == 0) {
            /* Go up one level */
            if (stack_top > 0) {
                stack_top--;
            }
        } else {
            stack[stack_top++] = parsed.components[i];
        }
    }

    /* Build normalized path */
    normalized[0] = '\\0';
    size_t pos = 0;

    if (parsed.is_absolute) {
        if (pos < size - 1) {
            normalized[pos++] = '/';
            normalized[pos] = '\\0';
        }
    }

    for (int i = 0; i < stack_top; i++) {
        if (i > 0 || !parsed.is_absolute) {
            if (i > 0 && pos < size - 1) {
                normalized[pos++] = '/';
                normalized[pos] = '\\0';
            }
        }
        size_t comp_len = strlen(stack[i]);
        if (pos + comp_len < size) {
            strcpy(normalized + pos, stack[i]);
            pos += comp_len;
        }
    }

    if (pos == 0) {
        strncpy(normalized, parsed.is_absolute ? "/" : ".", size - 1);
        normalized[size - 1] = '\\0';
    }

    return 0;
}
"""


def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=get_reference_answer())

if __name__ == "__main__":
    print(get_reference_answer())
