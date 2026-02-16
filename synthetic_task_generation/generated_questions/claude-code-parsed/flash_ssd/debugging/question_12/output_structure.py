from pydantic import BaseModel


class Response_structure(BaseModel):
    """Structure for debugging invalid page tracking issue with missing reset after erase."""
    answer: str  # MCQ answer (A, B, C, or D) identifying the root cause
    code: str  # C code implementing get_invalid_count, invalidate_page, select_gc_victim, erase_block functions with proper invalid count reset
