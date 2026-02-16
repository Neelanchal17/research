from pydantic import BaseModel


class Response_structure(BaseModel):
    """Structure for debugging block allocator off-by-one boundary error."""
    answer: str  # MCQ answer letter (A, B, C, or D) identifying the root cause
    code: str  # Corrected C code for alloc_block, free_block, is_block_allocated functions
