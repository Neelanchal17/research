from pydantic import BaseModel


class Response_structure(BaseModel):
    """Structure for debugging reserved block allocation issue with MCQ answer and corrected C code."""
    answer: str  # MCQ answer letter (A, B, C, or D) identifying the bug's root cause
    code: str  # Corrected C code implementing bitmap_init, bitmap_alloc functions
