#!/usr/bin/env python3
"""
Reference answer for: Basic Implementation Question 9: File Mode String Parsing

This file contains the reference implementation that passes all tests.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure


def get_reference_answer() -> str:
    """Return the reference answer as C code."""
    return """
/* Convert numeric mode to ls-style string (e.g., "drwxr-xr-x") */
void mode_to_string(uint32_t mode, char *str) {
    /* File type */
    if ((mode & 0170000) == S_IFDIR) {
        str[0] = 'd';
    } else if ((mode & 0170000) == S_IFLNK) {
        str[0] = 'l';
    } else {
        str[0] = '-';
    }

    /* Owner permissions */
    str[1] = (mode & 0400) ? 'r' : '-';
    str[2] = (mode & 0200) ? 'w' : '-';
    str[3] = (mode & 0100) ? 'x' : '-';

    /* Group permissions */
    str[4] = (mode & 0040) ? 'r' : '-';
    str[5] = (mode & 0020) ? 'w' : '-';
    str[6] = (mode & 0010) ? 'x' : '-';

    /* Other permissions */
    str[7] = (mode & 0004) ? 'r' : '-';
    str[8] = (mode & 0002) ? 'w' : '-';
    str[9] = (mode & 0001) ? 'x' : '-';

    str[10] = '\\0';
}

/* Convert ls-style string to numeric mode. Returns mode or -1 on error */
int string_to_mode(const char *str) {
    if (strlen(str) != 10) return -1;

    int mode = 0;

    /* File type */
    if (str[0] == 'd') {
        mode |= S_IFDIR;
    } else if (str[0] == 'l') {
        mode |= S_IFLNK;
    } else if (str[0] == '-') {
        mode |= S_IFREG;
    } else {
        return -1;
    }

    /* Owner permissions */
    if (str[1] == 'r') mode |= 0400;
    if (str[2] == 'w') mode |= 0200;
    if (str[3] == 'x') mode |= 0100;

    /* Group permissions */
    if (str[4] == 'r') mode |= 0040;
    if (str[5] == 'w') mode |= 0020;
    if (str[6] == 'x') mode |= 0010;

    /* Other permissions */
    if (str[7] == 'r') mode |= 0004;
    if (str[8] == 'w') mode |= 0002;
    if (str[9] == 'x') mode |= 0001;

    return mode;
}

/* Convert octal string (e.g., "755") to mode. Returns mode or -1 on error */
int octal_to_mode(const char *octal) {
    int mode = 0;
    for (int i = 0; octal[i] != '\\0'; i++) {
        if (octal[i] < '0' || octal[i] > '7') {
            return -1;
        }
        mode = mode * 8 + (octal[i] - '0');
    }
    return mode;
}

/* Convert mode to octal string */
void mode_to_octal(uint32_t mode, char *octal, size_t size) {
    int perms = mode & 0777;
    snprintf(octal, size, "%o", perms);
}

/* Apply chmod-style modification (e.g., "u+x", "go-w", "a=r") */
uint32_t apply_chmod(uint32_t current_mode, const char *changes) {
    uint32_t new_mode = current_mode;
    const char *p = changes;

    /* Parse who: u, g, o, a */
    uint32_t who_mask = 0;
    while (*p && *p != '+' && *p != '-' && *p != '=') {
        switch (*p) {
            case 'u': who_mask |= 0700; break;
            case 'g': who_mask |= 0070; break;
            case 'o': who_mask |= 0007; break;
            case 'a': who_mask |= 0777; break;
        }
        p++;
    }

    if (who_mask == 0) who_mask = 0777;  /* Default to all */

    /* Parse operator */
    char op = *p++;
    if (op == '\\0') return new_mode;

    /* Parse permissions */
    uint32_t perm_bits = 0;
    while (*p) {
        switch (*p) {
            case 'r': perm_bits |= 0444; break;
            case 'w': perm_bits |= 0222; break;
            case 'x': perm_bits |= 0111; break;
        }
        p++;
    }

    /* Apply the relevant bits */
    perm_bits &= who_mask;

    switch (op) {
        case '+':
            new_mode |= perm_bits;
            break;
        case '-':
            new_mode &= ~perm_bits;
            break;
        case '=':
            new_mode &= ~who_mask;
            new_mode |= perm_bits;
            break;
    }

    return new_mode;
}
"""


def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=get_reference_answer())

if __name__ == "__main__":
    print(get_reference_answer())
