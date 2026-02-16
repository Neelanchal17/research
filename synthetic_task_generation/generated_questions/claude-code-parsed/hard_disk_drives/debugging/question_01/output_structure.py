from pydantic import BaseModel


class Response_structure(BaseModel):
    """Structure for debugging SSTF scheduler starvation issue."""
    answer: str  # MCQ answer (A, B, C, or D) identifying the bug root cause
    code: str  # C code implementing get_next_request with aging to prevent starvation
