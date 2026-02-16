#!/usr/bin/env python3
"""
Reference answer for: JBD2 struct block Reuse Race Condition
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

MCQ_ANSWER = "B"

REFERENCE_CODE = '''
void delete_and_create_file(struct fs *fs, const char *old_path, const char *new_path, void *new_data) {
    /* Delete old file */
    struct inode *old_inode = lookup(old_path);
    int freed_block = old_inode->data_block;

    /* Add revoke record to prevent stale journal replay */
    journal_add_revoke(fs->journal, freed_block);

    free_block(fs, freed_block);
    free_inode(fs, old_inode);

    /* Create new file, might reuse the freed block */
    struct inode *new_inode = alloc_inode(fs);
    new_inode->data_block = alloc_block(fs);

    /* Write new file data BEFORE commit (data journaling mode) */
    write_block(new_inode->data_block, new_data);

    /* Journal only contains metadata (not data for new file) */
    journal_write_metadata(fs->journal, new_inode);
    journal_commit(fs->journal);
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
