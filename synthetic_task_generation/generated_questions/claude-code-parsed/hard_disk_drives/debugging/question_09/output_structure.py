from pydantic import BaseModel


class Response_structure(BaseModel):
    """Structure for debugging C-SCAN wrap-around seek distance calculation."""
    answer: str  # MCQ answer (A, B, C, or D) identifying the bug root cause
    code: str  # C code implementing get_next with correct wrap-around distance including head to max_track
