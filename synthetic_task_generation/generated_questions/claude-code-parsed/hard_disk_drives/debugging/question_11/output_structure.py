from pydantic import BaseModel


class Response_structure(BaseModel):
    """Structure for debugging Zone Bit Recording off-by-one track count error."""
    answer: str  # MCQ answer (A, B, C, or D) identifying the bug root cause
    code: str  # C code implementing get_total_sectors and get_sector_offset with correct track count (end - start + 1)
