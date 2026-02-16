from pydantic import BaseModel


class Response_structure(BaseModel):
    """Structure for debugging write amplification tracking issue."""
    answer: str  # MCQ answer (A, B, C, or D) identifying the root cause
    code: str  # C code implementing record_host_write, record_gc_write, get_write_amplification functions with proper flash write tracking
