from pydantic import BaseModel


class Response_structure(BaseModel):
    """Structure for debugging preallocation pool lookup requiring exact start match."""
    answer: str  # MCQ answer letter (A, B, C, or D) identifying the root cause
    code: str  # Corrected C code for prealloc_reserve, prealloc_get_block, prealloc_release functions
