#!/usr/bin/env python3
"""
Reference answer for: EXT4 Ordered Mode Data/Metadata Write Order Bug
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

MCQ_ANSWER = "B"

REFERENCE_CODE = '''
void append_to_file(struct fs *fs, struct inode *inode, void *data) {
    int new_block = alloc_block(fs);
    inode->size += BLOCK_SIZE;
    inode->blocks[inode->num_blocks++] = new_block;

    /* In ordered mode, data must be written BEFORE metadata commit */
    write_block(new_block, data);
    flush_data();

    /* Write metadata to journal */
    journal_write_metadata(fs->journal, inode);
    journal_write_metadata(fs->journal, fs->block_bitmap);
    journal_commit(fs->journal);
    checkpoint_metadata(fs);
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
