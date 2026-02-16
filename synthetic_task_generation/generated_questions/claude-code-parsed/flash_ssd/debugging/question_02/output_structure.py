from pydantic import BaseModel


class Response_structure(BaseModel):
    """Structure for debugging garbage collection issue where free block count never increases."""
    answer: str  # MCQ answer (A, B, C, or D) identifying the root cause
    code: str  # C code implementing ftl_init, gc_collect_block functions with proper GC write handling
