from pydantic import BaseModel


class Response_structure(BaseModel):
    """Structure for debugging SCAN algorithm direction reversal issue."""
    answer: str  # MCQ answer (A, B, C, or D) identifying the bug root cause
    code: str  # C code implementing get_next with proper boundary movement before direction change
