#!/usr/bin/env python3
"""
Reference answer for: Rotational Delay Calculation Wrong (ext2)
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

MCQ_ANSWER = "B"

REFERENCE_CODE = '''
/* Parse a path into components */
void parse_path(const char *path, struct path_components *pc) {
    pc->count = 0;

    if (!path || !*path) return;

    const char *p = path;

    while (*p && pc->count < MAX_COMPONENTS) {
        /* Skip leading slashes */
        while (*p == '/') p++;

        if (!*p) break;  /* End of path */

        /* Find end of component */
        const char *start = p;
        while (*p && *p != '/') p++;

        /* Copy component */
        int len = p - start;
        if (len > 0 && len < 64) {
            strncpy(pc->components[pc->count], start, len);
            pc->components[pc->count][len] = '\\0';
            pc->count++;
        }
    }
}
'''

def get_reference_answer() -> dict:
    """Return the reference answer."""
    return {
        "answer": MCQ_ANSWER,
        "code": REFERENCE_CODE
    }

def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(answer=MCQ_ANSWER, code=REFERENCE_CODE)

if __name__ == "__main__":
    ans = get_reference_answer()
    print(f"MCQ Answer: {ans['answer']}")
    print(f"Reference Code:\n{ans['code']}")
