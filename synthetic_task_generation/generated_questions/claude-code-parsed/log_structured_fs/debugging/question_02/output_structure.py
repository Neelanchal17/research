from pydantic import BaseModel


class Response_structure(BaseModel):
    """Structure for debugging LFS segment summary missing block type bug."""
    answer: str  # MCQ answer (A, B, C, or D) identifying the root cause of the bug
    code: str  # C code implementing summary_init, summary_add_block, summary_is_inode_block functions
