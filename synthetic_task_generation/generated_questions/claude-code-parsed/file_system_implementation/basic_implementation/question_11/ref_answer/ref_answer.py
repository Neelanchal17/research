#!/usr/bin/env python3
"""
Reference answer for: Basic Implementation Question 11: Path Resolution

This file contains the reference implementation that passes all tests.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure


def get_reference_answer() -> str:
    """Return the reference answer as C code."""
    return """
int path_parse(const char *path, struct path_info *info) {
    memset(info, 0, sizeof(struct path_info));

    if (path == NULL || *path == '\\0') return -1;

    info->is_absolute = (path[0] == '/');

    const char *p = path;
    if (*p == '/') p++;

    int depth = 0;
    while (*p && depth < MAX_DEPTH) {
        const char *start = p;

        while (*p && *p != '/') p++;

        int len = p - start;
        if (len > 0 && len < MAX_NAME_LEN) {
            strncpy(info->components[depth].name, start, len);
            info->components[depth].name[len] = '\\0';
            info->components[depth].inode = -1;
            depth++;
        }

        if (*p == '/') p++;
    }

    info->depth = depth;
    return depth;
}

int path_get_component(struct path_info *info, int index, char *name) {
    if (index < 0 || index >= info->depth) return -1;
    strcpy(name, info->components[index].name);
    return 0;
}

int path_depth(struct path_info *info) {
    return info->depth;
}

bool path_is_absolute(struct path_info *info) {
    return info->is_absolute;
}

const char* path_basename(const char *path) {
    const char *last_slash = strrchr(path, '/');
    if (last_slash == NULL) return path;
    return last_slash + 1;
}

const char* path_dirname(const char *path, char *buf, int buflen) {
    const char *last_slash = strrchr(path, '/');

    if (last_slash == NULL) {
        strncpy(buf, ".", buflen);
        return buf;
    }

    if (last_slash == path) {
        strncpy(buf, "/", buflen);
        return buf;
    }

    int len = last_slash - path;
    if (len >= buflen) len = buflen - 1;
    strncpy(buf, path, len);
    buf[len] = '\\0';
    return buf;
}
"""


def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=get_reference_answer())

if __name__ == "__main__":
    print(get_reference_answer())
