from pydantic import BaseModel


class Response_structure(BaseModel):
    """Structure for debugging request queue lock ordering deadlock."""
    answer: str  # MCQ answer (A, B, C, or D) identifying the bug root cause
    code: str  # C code implementing submit_request and get_next_request with consistent lock ordering
