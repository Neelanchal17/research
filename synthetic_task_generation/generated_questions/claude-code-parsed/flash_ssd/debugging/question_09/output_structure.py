from pydantic import BaseModel


class Response_structure(BaseModel):
    """Structure for debugging channel locking issue causing deadlock in multi-channel SSD."""
    answer: str  # MCQ answer (A, B, C, or D) identifying the root cause
    code: str  # C code implementing perform_gc function with proper lock ordering to avoid deadlock
