from pydantic import BaseModel


class Response_structure(BaseModel):
    """Structure for debugging seek distance calculation with missing absolute value."""
    answer: str  # MCQ answer (A, B, C, or D) identifying the bug root cause
    code: str  # C code implementing seek_to with absolute distance calculation
