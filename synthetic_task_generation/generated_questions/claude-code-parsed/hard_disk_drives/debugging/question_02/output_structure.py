from pydantic import BaseModel


class Response_structure(BaseModel):
    """Structure for debugging I/O time calculation with incorrect rotational latency."""
    answer: str  # MCQ answer (A, B, C, or D) identifying the bug root cause
    code: str  # C code implementing calculate_io_time with correct half-rotation latency
