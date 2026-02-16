from pydantic import BaseModel


class Response_structure(BaseModel):
    """Structure for debugging erase count management issue with incorrect block tracking."""
    answer: str  # MCQ answer (A, B, C, or D) identifying the root cause
    code: str  # C code implementing get_most_worn_block, erase_block functions with proper erase count tracking
