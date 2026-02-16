from pydantic import BaseModel


class Response_structure(BaseModel):
    """Structure for debugging disk statistics division by zero error."""
    answer: str  # MCQ answer (A, B, C, or D) identifying the bug root cause
    code: str  # C code implementing record_read, get_avg_io_size, get_read_ratio with zero-check
