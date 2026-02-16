from pydantic import BaseModel


class Response_structure(BaseModel):
    """Structure for debugging inode addressing issue with MCQ answer and corrected C code."""
    answer: str  # MCQ answer letter (A, B, C, or D) identifying the bug's root cause
    code: str  # Corrected C code implementing read_inode, inode_offset, inode_to_block functions
