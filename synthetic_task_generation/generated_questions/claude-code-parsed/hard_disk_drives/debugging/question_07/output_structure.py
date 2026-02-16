from pydantic import BaseModel


class Response_structure(BaseModel):
    """Structure for debugging track skew calculation with truncation instead of ceiling."""
    answer: str  # MCQ answer (A, B, C, or D) identifying the bug root cause
    code: str  # C code implementing calculate_track_skew with proper ceiling function
