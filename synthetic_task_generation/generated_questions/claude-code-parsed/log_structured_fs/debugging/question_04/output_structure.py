from pydantic import BaseModel


class Response_structure(BaseModel):
    """Structure for debugging LFS garbage collector incorrect liveness check bug."""
    answer: str  # MCQ answer (A, B, C, or D) identifying the root cause of the bug
    code: str  # C code implementing is_block_live function
