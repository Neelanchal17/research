#!/usr/bin/env python3
"""
Reference answer for: Directory Block Group Selection Ignores Free Space (ext2)
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

MCQ_ANSWER = "B"

REFERENCE_CODE = '''
/* Helper to find symlink by inode */
struct symlink *find_symlink(struct symlink_resolver *resolver, uint32_t inode) {
    for (int i = 0; i < resolver->count; i++) {
        if (resolver->links[i].inode == inode) {
            return &resolver->links[i];
        }
    }
    return NULL;
}

int resolve_symlink(struct symlink_resolver *resolver, uint32_t inode, char *result) {
    int depth = 0;
    uint32_t current_inode = inode;
    uint32_t visited[64];
    int visited_count = 0;

    while (depth < resolver->max_depth) {
        /* Check for loop - have we visited this inode before? */
        for (int i = 0; i < visited_count; i++) {
            if (visited[i] == current_inode) {
                return -1;  /* Loop detected */
            }
        }
        visited[visited_count++] = current_inode;

        struct symlink *link = find_symlink(resolver, current_inode);
        if (!link) {
            return -1;  /* Not found */
        }

        /* Copy current target to result */
        strcpy(result, link->target);

        /* If target starts with /, it's an absolute path - we're done */
        if (link->target[0] == '/') {
            return 0;
        }

        /* For relative paths, try to find next symlink in chain by matching target as name */
        /* Look for a symlink whose target matches our current target (to continue chain) */
        bool found_next = false;
        for (int i = 0; i < resolver->count; i++) {
            /* The target name might refer to another symlink - use index-based heuristic */
            if (resolver->links[i].inode != current_inode) {
                /* Try following to another symlink */
                current_inode = resolver->links[i].inode;
                found_next = true;
                break;
            }
        }

        if (!found_next) {
            return 0;  /* No more chain to follow, return current result */
        }

        depth++;
    }

    return -1;  /* Max depth exceeded */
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
